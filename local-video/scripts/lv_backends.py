#!/usr/bin/env python3
"""Video backends for local_video.py. Python 3 standard library only; every engine runs as an external program.

Each backend says how it is found (an environment variable, then PATH), what it needs in free memory, how doctor
checks it, and builds the exact argument list for one clip from a still, a prompt, a size, seconds and a seed.

  ltx-mlx    dgrauet/ltx-2-mlx CLI (ltx-2-mlx generate / a2v)            LTX_MLX_BIN, LTX_MLX_MODEL
  h3         MiniMax H3 FL2VA GGUF through ComfyUI                         COMFY_URL
  h3-mlx     Argus-AiTeam/minimax-h3-mac (scripts/generate.py, MLX)        H3_MLX_BIN or H3_MLX_DIR
  h3-metal   antirez/h3.c (./h3, Metal)                                    H3_METAL_BIN, H3_METAL_MODEL
  parallax   DepthFlow (Depth Anything V2 depth, ray-marched parallax)    DEPTHFLOW_PYTHON
  kenburns   ffmpeg zoompan                                                FFMPEG_BIN
  seedvr2    SeedVR2 upscale through ComfyUI                               COMFY_URL
  musetalk   dahai80/musetalk-mlx (musetalk-mlx-offline), lip dub          MUSETALK_BIN, MUSETALK_MLX_DIR
  mmaudio    hkchengrex/MMAudio (demo.py), sound for a silent clip        MMAUDIO_DIR, MMAUDIO_PYTHON

Memory needs are estimates until the owner runs `local_video.py bench` on the 48 GB M5 Max. Each can be overridden
with <NAME>_NEED_GB (for example LTX_MLX_NEED_GB) or --need-gb.
"""
import copy
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import comfy
import lv_media

HERE = os.path.dirname(os.path.abspath(__file__))
WORKFLOWS = os.path.join(os.path.dirname(HERE), "workflows")
DEPTHFLOW_DRIVER = os.path.join(HERE, "depthflow_move.py")
FPS = 24
MPS_ATTN_CAP = 2 ** 31  # attention score matrices above this many elements corrupt silently on MPS

MOVES = {  # zoom, x, y expressions for zoompan; F is the frame count, on the output frame number
    "push_in": ("1+0.16*on/F", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"),
    "pull_out": ("1.16-0.16*on/F", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"),
    "pan_left": ("1.15", "(iw-iw/zoom)*(1-on/F)", "ih/2-ih/zoom/2"),
    "pan_right": ("1.15", "(iw-iw/zoom)*on/F", "ih/2-ih/zoom/2"),
    "tilt_up": ("1.15", "iw/2-iw/zoom/2", "(ih-ih/zoom)*(1-on/F)"),
    "tilt_down": ("1.15", "iw/2-iw/zoom/2", "(ih-ih/zoom)*on/F"),
    "drift": ("1.08+0.06*on/F", "(iw-iw/zoom)*on/F*0.5", "ih/2-ih/zoom/2"),
}


class BackendError(Exception):
    code = 1


class NotFound(BackendError):
    code = 4


class Refused(BackendError):
    code = 3


class BadRequest(BackendError):
    code = 2


def which_exec(value):
    if not value:
        return None
    if os.sep in value:
        return value if os.path.isfile(value) and os.access(value, os.X_OK) else None
    return shutil.which(value)


def env_float(name, default):
    try:
        return float(os.environ[name])
    except (KeyError, ValueError):
        return default


def shebang_python(script):
    """The interpreter named on the first line of an installed console script (pipx, uv tool, venv)."""
    try:
        with open(script, "rb") as f:
            first = f.readline(400).decode("utf-8", "replace").strip()
    except OSError:
        return None
    if not first.startswith("#!"):
        return None
    parts = first[2:].split()
    if not parts:
        return None
    if os.path.basename(parts[0]) == "env" and len(parts) > 1:
        return which_exec(parts[1])
    return which_exec(parts[0])


# ---------------------------------------------------------------- frame and size maths

def ltx_frames(seconds):
    """LTX frame grid is 8k+1: the smallest count that covers the seconds at 24 fps."""
    return 8 * max(1, math.ceil(seconds * FPS / 8.0)) + 1


def h3_frames(seconds):
    """H3 frame grid is 17k+5, rounded up, as ComfyUI's MiniMax H3 nodes and h3.c do."""
    n = max(5, int(round(seconds * FPS)))
    return n + (5 - n % 17) % 17


def h3_latent_t(frames):
    return 2 if frames <= 5 else ((frames - 5) // 17) * 5 + 2


def h3_tokens(width, height, frames):
    """Video tokens in the H3 DiT: latent T x (H/16 x W/16) latent cells in 2x2 patches."""
    return h3_latent_t(frames) * (height // 32) * (width // 32)


def ltx_tokens(width, height, frames):
    return ((frames - 1) // 8 + 1) * (height // 32) * (width // 32)


def attention_check(width, height, frames, family="h3"):
    """Refuse a ComfyUI-on-MPS job whose attention matrix (tokens squared) passes the 2^31 element limit."""
    tokens = h3_tokens(width, height, frames) if family == "h3" else ltx_tokens(width, height, frames)
    cap = env_float("KAITO_MPS_ATTN_CAP", MPS_ATTN_CAP)
    elements = tokens * tokens
    if elements > cap:
        raise Refused(f"{width}x{height} for {frames} frames makes {tokens} video tokens, an attention matrix of "
                      f"{elements / 2 ** 30:.2f}G elements; above {cap / 2 ** 30:.0f}G it corrupts silently on Apple GPUs. "
                      "Lower --size or --seconds.")
    return {"tokens": tokens, "elements": elements}


def default_size(backend, aspect="9:16"):
    """Working canvas per backend for the project's aspect (width, height)."""
    portrait = {"h3": (480, 864), "h3-mlx": (480, 864), "h3-metal": (480, 864), "ltx-mlx": (512, 896),
                "parallax": (1080, 1920), "kenburns": (1080, 1920)}.get(backend, (480, 864))
    if aspect == "16:9":
        return portrait[1], portrait[0]
    if aspect == "1:1":
        side = int(round(math.sqrt(portrait[0] * portrait[1]) / 32.0)) * 32
        return side, side
    return portrait


def parse_size(text):
    m = re.fullmatch(r"(\d{2,5})x(\d{2,5})", str(text or ""))
    if not m:
        raise BadRequest("--size looks like 480x864")
    return int(m.group(1)), int(m.group(2))


# ---------------------------------------------------------------- backends

class Backend:
    name = ""
    label = ""
    env = ()
    heavy = True
    need_gb = 0.0
    kind = "video"  # video, still-motion, upscale, lipsync, sound
    supports_last = False
    supports_lipsync = False
    makes_audio = False
    deterministic = False
    default_steps = None
    verified = ""

    def need(self, override=None):
        if override is not None:
            return float(override)
        return env_float(self.name.upper().replace("-", "_") + "_NEED_GB", self.need_gb)

    def find(self):
        """{found, how, path, note}"""
        raise NotImplementedError

    def doctor(self):
        f = self.find()
        return {"name": self.name, "label": self.label, "kind": self.kind, "found": bool(f.get("found")),
                "how": f.get("how"), "path": f.get("path"), "note": f.get("note"), "need_gb": self.need(),
                "heavy": self.heavy, "first_last": self.supports_last, "lipsync": self.supports_lipsync,
                "audio": self.makes_audio, "verified": self.verified}

    def command(self, req, out):
        raise NotImplementedError

    def workdir(self):
        """The folder the engine must run in, or None for the caller's folder."""
        return None

    def model_label(self, req):
        return self.label


class LtxMlx(Backend):
    name = "ltx-mlx"
    label = "LTX-2 (MLX, ltx-2-mlx)"
    env = ("LTX_MLX_BIN", "LTX_MLX_MODEL", "LTX_MLX_MODE", "LTX_MLX_LOW_RAM")
    need_gb = 30.0  # q8 pack is about 26 GB; upstream asks 32 GB+ for int8 without --low-ram
    supports_last = True
    supports_lipsync = True
    makes_audio = True
    verified = "ltx_pipelines_mlx/cli.py at dgrauet/ltx-2-mlx fb838fb (2026-12-03)"
    MODES = ("distilled", "two-stage", "two-stages-hq", "one-stage")

    def low_ram(self):
        return os.environ.get("LTX_MLX_LOW_RAM", "0") == "1"

    def need(self, override=None):
        if override is not None:
            return float(override)
        return env_float("LTX_MLX_NEED_GB", 14.0 if self.low_ram() else self.need_gb)

    def find(self):
        p = which_exec(os.environ.get("LTX_MLX_BIN") or "ltx-2-mlx")
        how = "LTX_MLX_BIN" if os.environ.get("LTX_MLX_BIN") else "PATH (ltx-2-mlx)"
        return {"found": bool(p), "how": how, "path": p,
                "note": f"model {self.model()}, mode {self.mode()}" + (", --low-ram" if self.low_ram() else "")}

    def model(self):
        return os.environ.get("LTX_MLX_MODEL") or "dgrauet/ltx-2.3-mlx-q8"

    def mode(self, req=None):
        m = (req or {}).get("mode") or os.environ.get("LTX_MLX_MODE") or "distilled"
        if m not in self.MODES:
            raise BadRequest(f"LTX mode is one of {', '.join(self.MODES)}")
        return m

    def model_label(self, req):
        return f"ltx-2-mlx {self.model()} {self.mode(req)}"

    def check(self, req):
        w, h = req["size"]
        if w % 64 or h % 64:
            raise BadRequest(f"ltx-mlx needs width and height in multiples of 64 (two stages at half size), got {w}x{h}")

    def command(self, req, out):
        self.check(req)
        exe = self.find()["path"] or "ltx-2-mlx"
        w, h = req["size"]
        frames = ltx_frames(req["seconds"])
        mode = self.mode(req)
        if req.get("audio"):  # audio to video, for lip sync
            cmd = [exe, "a2v", "--prompt", req["prompt"], "--output", out, "--model", self.model(),
                   "--seed", str(req["seed"]), "--height", str(h), "--width", str(w), "--frames", str(frames),
                   "--frame-rate", str(FPS), "--audio", req["audio"], "--image", req["still"], "0", "1.0"]
            if mode == "distilled":
                cmd.append("--distilled")
        else:
            cmd = [exe, "generate", "--prompt", req["prompt"], "--output", out, "--model", self.model(),
                   "--seed", str(req["seed"]), "--height", str(h), "--width", str(w), "--frames", str(frames),
                   "--frame-rate", str(FPS), "--" + mode, "--image", req["still"], "0", "1.0"]
            if req.get("last"):
                cmd += ["--image", req["last"], "last", "1.0", "guide"]
            if not req.get("keep_audio"):
                cmd.append("--no-audio")
        if self.low_ram():
            cmd.append("--low-ram")
        return cmd, {"frames": frames}


class H3Comfy(Backend):
    name = "h3"
    label = "MiniMax H3 FL2VA GGUF (ComfyUI)"
    env = ("COMFY_URL",)
    need_gb = 26.0
    supports_last = True
    makes_audio = True
    default_steps = 8
    verified = "comfy_extras/nodes_minimax_h3.py at Comfy-Org/ComfyUI (MiniMaxH3ImageToVideo first_frame, last_frame)"

    def need(self, override=None):
        if override is not None:
            return float(override)
        env = os.environ.get("COMFY_NEED_GB") or os.environ.get("H3_NEED_GB")
        return float(env) if env else self.need_gb

    def find(self):
        try:
            base = comfy.find_server()
        except comfy.ComfyError as e:
            return {"found": False, "how": "COMFY_URL or ports 8188, 8189, 8288", "path": None, "note": str(e)}
        return {"found": bool(base), "how": "COMFY_URL" if os.environ.get("COMFY_URL") else "ports 8188, 8189, 8288",
                "path": base, "note": "ComfyUI answers" if base else "no ComfyUI answers"}

    def doctor(self):
        d = super().doctor()
        if d["found"]:
            c = comfy.Comfy(d["path"])
            try:
                meta, graph = h3_template(None)
                comfy.resolve_models(c, meta, comfy.coerce(meta, {}), comfy.fill(graph, {**comfy.coerce(meta, {}), "image": "x", "prompt": "x"}))
                d["note"] = "ComfyUI answers and the H3 files and nodes are there"
                m = c.memory()
                d["comfy_free_gb"] = round(m["free_gb"], 1)
            except comfy.ComfyError as e:
                d["found"] = False
                d["note"] = str(e)
            except OSError as e:
                d["found"] = False
                d["note"] = f"ComfyUI did not answer: {e}"
        return d


class H3Mlx(Backend):
    name = "h3-mlx"
    label = "MiniMax H3 (MLX, minimax-h3-mac)"
    env = ("H3_MLX_BIN", "H3_MLX_DIR", "MINIMAX_H3_CHECKPOINT", "MINIMAX_H3_TRANSFORMER", "MINIMAX_H3_TEXT_ENCODER",
           "MINIMAX_H3_TURBO_LORA")
    # Argus 3fcc9f8 refuses --low-memory with --image ("low-memory mode currently supports text-to-video only",
    # pipeline.py), and every take starts from a still. The resident path keeps the 62 GB BF16 text encoder
    # loaded, so a 48 GB Mac cannot run it: a real run on the 48 GB M5 Max failed on 2026-12-12. Estimate.
    need_gb = 80.0
    supports_last = True
    makes_audio = True
    default_steps = 8
    verified = "minimax_h3_mlx/generate_cli.py at Argus-AiTeam/minimax-h3-mac 3fcc9f8 (2026-08-12)"

    def base_cmd(self):
        b = which_exec(os.environ.get("H3_MLX_BIN"))
        if b:
            return [b], "H3_MLX_BIN"
        d = os.environ.get("H3_MLX_DIR")
        if d:
            py = os.path.join(d, ".venv", "bin", "python")
            script = os.path.join(d, "scripts", "generate.py")
            if os.path.isfile(script):
                return [py if os.access(py, os.X_OK) else (shutil.which("python3") or "python3"), script], "H3_MLX_DIR"
        return None, "H3_MLX_BIN or H3_MLX_DIR"

    def find(self):
        cmd, how = self.base_cmd()
        note = []
        if cmd and not (os.environ.get("MINIMAX_H3_CHECKPOINT")):
            note.append("MINIMAX_H3_CHECKPOINT is not set (the FL2VA folder with the VAEs and text encoder)")
        if cmd and not os.environ.get("MINIMAX_H3_TURBO_LORA"):
            note.append("MINIMAX_H3_TURBO_LORA is not set: without a Turbo LoRA 8 steps look unfinished")
        return {"found": bool(cmd), "how": how, "path": " ".join(cmd) if cmd else None, "note": "; ".join(note) or None}

    def command(self, req, out):
        base, _ = self.base_cmd()
        if not base:
            raise NotFound("h3-mlx is not installed: set H3_MLX_DIR to the minimax-h3-mac checkout or H3_MLX_BIN")
        w, h = req["size"]
        if w % 32 or h % 32:
            raise BadRequest(f"h3-mlx needs width and height in multiples of 32, got {w}x{h}")
        steps = req.get("steps") or self.default_steps
        secs = min(15.0, max(5.0, req["seconds"]))  # upstream accepts 5 to 15 seconds
        cmd = list(base) + ["--output", out, "--resolution", f"{w}x{h}", "--duration", f"{secs:g}",
                            "--steps", str(steps + 1),  # upstream counts sigma grid points: NFE + 1
                            "--seed", str(req["seed"]), "--no-low-memory", "--stream-blocks", "--require-muxed-mp4",
                            "--memory-limit-gb", f"{env_float('H3_MLX_MEMORY_LIMIT_GB', 24.0):g}",
                            "--image", req["still"], "--anchor", "first"]
        if req.get("last"):
            cmd += ["--image", req["last"], "--anchor", "last"]
        if req.get("lora"):
            cmd += ["--turbo-lora", req["lora"]]
        if req.get("lora_strength") is not None:
            cmd += ["--turbo-lora-scale", f"{req['lora_strength']:g}"]
        cmd += ["--", req["prompt"]]
        return cmd, {"frames": h3_frames(secs), "seconds": secs}


class H3Metal(Backend):
    name = "h3-metal"
    label = "MiniMax H3 (Metal, h3.c)"
    env = ("H3_METAL_BIN", "H3_METAL_MODEL", "H3_METAL_SSD")
    need_gb = 14.0  # with --ssd-streaming: 10.5 GB peak measured on the 48 GB M5 Max (480x864, 5 s, 20 steps); about 40 GB fully resident
    supports_last = True
    makes_audio = True
    default_steps = 20
    verified = "main.c (getopt table) at antirez/h3.c 8974cc0 (2026-08-11)"

    def ssd(self):
        return os.environ.get("H3_METAL_SSD", "1") != "0"

    def workdir(self):
        # h3 compiles h3_shaders.metal from the current folder and has no flag for its path,
        # so it runs inside its own checkout (found on the 48 GB M5 Max, 2026-12-12).
        b = which_exec(os.environ.get("H3_METAL_BIN"))
        return os.path.dirname(os.path.realpath(b)) if b else None

    def need(self, override=None):
        if override is not None:
            return float(override)
        return env_float("H3_METAL_NEED_GB", self.need_gb if self.ssd() else 44.0)

    def find(self):
        b = which_exec(os.environ.get("H3_METAL_BIN"))
        model = os.environ.get("H3_METAL_MODEL")
        note = None
        if b and not (model and os.path.isdir(model)):
            note = "H3_METAL_MODEL must name the MiniMax-H3 snapshot folder"
            return {"found": False, "how": "H3_METAL_BIN, H3_METAL_MODEL", "path": b, "note": note}
        return {"found": bool(b), "how": "H3_METAL_BIN, H3_METAL_MODEL", "path": b,
                "note": ("--ssd-streaming on" if self.ssd() else "fully resident") if b else None}

    def doctor(self):
        d = super().doctor()
        if d["found"]:
            try:  # --info checks the model layout and the Metal device without mapping the weights
                r = subprocess.run([d["path"], "--info", "-d", os.environ["H3_METAL_MODEL"]], capture_output=True, text=True, timeout=60)
                if r.returncode != 0:
                    d["found"] = False
                    d["note"] = "h3 --info failed: " + (r.stderr or r.stdout).strip()[-300:]
            except (OSError, subprocess.SubprocessError) as e:
                d["found"] = False
                d["note"] = f"h3 --info failed: {e}"
        return d

    def command(self, req, out):
        f = self.find()
        if not f["found"]:
            raise NotFound("h3-metal is not installed: set H3_METAL_BIN to the h3 binary and H3_METAL_MODEL to the MiniMax-H3 folder")
        w, h = req["size"]
        if w % 32 or h % 32:
            raise BadRequest(f"h3-metal needs width and height in multiples of 32, got {w}x{h}")
        steps = req.get("steps") or self.default_steps
        ab = os.path.abspath  # the engine runs in its own folder, so every path is absolute
        cmd = [f["path"], "-d", ab(os.environ["H3_METAL_MODEL"]), "-p", req["prompt"], "-o", out if out == "<out>" else ab(out),
               "--width", str(w), "--height", str(h), "--seconds", f"{req['seconds']:g}", "--steps", str(steps),
               "--seed", str(req["seed"]), "--first-frame", ab(req["still"])]
        if req.get("last"):
            cmd += ["--last-frame", ab(req["last"])]
        if self.ssd():
            cmd.append("--ssd-streaming")
        return cmd, {"frames": h3_frames(req["seconds"])}


class Parallax(Backend):
    name = "parallax"
    label = "DepthFlow parallax (Depth Anything V2)"
    env = ("DEPTHFLOW_PYTHON",)
    need_gb = 3.0  # bench on the 48 GB M5 Max: 2.1 GB peak on the first run (depth model load), 0.5 GB warm
    kind = "still-motion"
    deterministic = True
    verified = "depthflow/scene.py and shaderflow/scene.py main() at BrokenSource/DepthFlow 4d002b4 (2026-11-13)"

    def python(self):
        p = which_exec(os.environ.get("DEPTHFLOW_PYTHON"))
        if p:
            return p, "DEPTHFLOW_PYTHON"
        if os.environ.get("DEPTHFLOW_PYTHON") is not None:
            return None, "DEPTHFLOW_PYTHON"
        script = shutil.which("depthflow")
        if script:
            return shebang_python(script), "the depthflow script on PATH"
        return None, "DEPTHFLOW_PYTHON or depthflow on PATH"

    def find(self):
        p, how = self.python()
        return {"found": bool(p), "how": how, "path": p, "note": None if p else "Ken Burns is used instead"}

    def command(self, req, out):
        py, _ = self.python()
        if not py:
            raise NotFound("DepthFlow is not installed")
        w, h = req["size"]
        cmd = [py, DEPTHFLOW_DRIVER, "--move", req.get("move") or "push_in", "--intensity", f"{req.get('intensity', 1.0):g}",
               "--", "input", "--image", req["still"],
               "main", "--output", out, "--width", str(w), "--height", str(h), "--fps", str(FPS),
               "--time", f"{req['seconds']:.3f}", "--ssaa", "1.5"]
        return cmd, {"frames": int(round(req["seconds"] * FPS))}


class KenBurns(Backend):
    name = "kenburns"
    label = "ffmpeg zoompan"
    env = ("FFMPEG_BIN",)
    heavy = False
    need_gb = 0.5
    kind = "still-motion"
    deterministic = True
    verified = "ffmpeg zoompan filter"

    def find(self):
        p = lv_media.tool("ffmpeg")
        return {"found": bool(p), "how": "FFMPEG_BIN or ffmpeg on PATH", "path": p, "note": None}

    def command(self, req, out):
        cmd, frames = kenburns_cmd(req["still"], req.get("move") or "push_in", req["seconds"], req["size"], FPS, out)
        return cmd, {"frames": frames}


class SeedVR2(Backend):
    name = "seedvr2"
    label = "SeedVR2 upscale (ComfyUI)"
    env = ("COMFY_URL",)
    need_gb = 24.0
    kind = "upscale"
    verified = "comfy_extras/nodes_seedvr.py at Comfy-Org/ComfyUI; model names from Comfy-Org/workflow_templates"

    def find(self):
        return H3Comfy.find(self)

    def doctor(self):
        d = Backend.doctor(self)
        if d["found"]:
            try:
                meta, graph = comfy.load_template(os.path.join(WORKFLOWS, "seedvr2_3b_upscale.json"))
                p = comfy.coerce(meta, {})
                comfy.resolve_models(comfy.Comfy(d["path"]), meta, p, comfy.fill(graph, {**p, "video": "x"}))
                d["note"] = "ComfyUI answers and SeedVR2 3B (the default) is there"
            except comfy.ComfyError as e:
                d["found"] = False
                d["note"] = str(e)
            except OSError as e:
                d["found"] = False
                d["note"] = f"ComfyUI did not answer: {e}"
        return d


class MuseTalk(Backend):
    name = "musetalk"
    label = "MuseTalk 1.5 (MLX, musetalk-mlx)"
    env = ("MUSETALK_BIN", "MUSETALK_MLX_DIR", "MUSETALK_WEIGHTS")
    need_gb = 6.0  # upstream targets 4 GB of unified memory
    kind = "lipsync"
    supports_lipsync = True
    verified = "musetalk_mlx/tools/offline_infer.py at dahai80/musetalk-mlx (2026-11-26)"

    def find(self):
        p = which_exec(os.environ.get("MUSETALK_BIN") or "musetalk-mlx-offline")
        weights = os.environ.get("MUSETALK_MLX_DIR") or os.environ.get("MUSETALK_WEIGHTS")
        if p and not weights:
            return {"found": False, "how": "MUSETALK_BIN", "path": p, "note": "set MUSETALK_MLX_DIR (converted MLX weights) or MUSETALK_WEIGHTS"}
        return {"found": bool(p), "how": "MUSETALK_BIN or musetalk-mlx-offline on PATH", "path": p, "note": None}

    def command(self, req, out):
        f = self.find()
        if not f["found"]:
            raise NotFound("MuseTalk is not installed: set MUSETALK_BIN and MUSETALK_MLX_DIR")
        cmd = [f["path"]]
        if os.environ.get("MUSETALK_MLX_DIR"):
            cmd += ["--mlx-dir", os.environ["MUSETALK_MLX_DIR"]]
        else:
            cmd += ["--weights", os.environ["MUSETALK_WEIGHTS"]]
        cmd += ["--audio", req["audio"], "--video", req["video"], "--out", out, "--fps", str(FPS)]
        return cmd, {"frames": int(round(req["seconds"] * FPS))}


class MMAudio(Backend):
    name = "mmaudio"
    label = "MMAudio (sound for a silent clip)"
    env = ("MMAUDIO_DIR", "MMAUDIO_PYTHON")
    need_gb = 20.0  # real run on the 48 GB M5 Max: 18.7 GB peak for 5 s (large_44k_v2 default, MPS)
    kind = "sound"
    verified = "demo.py at hkchengrex/MMAudio"

    def find(self):
        d = os.environ.get("MMAUDIO_DIR")
        if not d or not os.path.isfile(os.path.join(d, "demo.py")):
            return {"found": False, "how": "MMAUDIO_DIR", "path": None, "note": "MMAUDIO_DIR must name the MMAudio checkout"}
        py = which_exec(os.environ.get("MMAUDIO_PYTHON")) or which_exec(os.path.join(d, ".venv", "bin", "python"))
        return {"found": bool(py), "how": "MMAUDIO_DIR, MMAUDIO_PYTHON", "path": py, "note": None if py else "no Python for MMAudio (MMAUDIO_PYTHON)"}

    def command(self, req, out_dir):
        f = self.find()
        if not f["found"]:
            raise NotFound("MMAudio is not installed: set MMAUDIO_DIR and MMAUDIO_PYTHON")
        cmd = [f["path"], os.path.join(os.environ["MMAUDIO_DIR"], "demo.py"), f"--duration={req['seconds']:.3f}",
               f"--video={req['video']}", "--prompt", req["prompt"], "--output", out_dir, "--seed", str(req["seed"]),
               "--skip_video_composite"]
        return cmd, {}


BACKENDS = {b.name: b for b in (LtxMlx(), H3Comfy(), H3Mlx(), H3Metal(), Parallax(), KenBurns(), SeedVR2(), MuseTalk(), MMAudio())}
VIDEO = ("h3-metal", "h3-mlx", "h3", "ltx-mlx")
GENERATORS = ("ltx-mlx", "h3", "h3-mlx", "h3-metal", "parallax", "kenburns")


def get(name):
    if name not in BACKENDS:
        raise BadRequest(f"unknown backend '{name}'. Backends: {', '.join(BACKENDS)}")
    return BACKENDS[name]


def choose(shot_type, wanted=None, last=False, draft=False):
    """The backend for a shot. Returns (backend, fallback_note or None)."""
    if wanted and wanted != "auto":
        b = get(wanted)
        if b.name not in GENERATORS:
            raise BadRequest(f"{wanted} does not make clips")
        if shot_type in ("parallax", "kenburns") and b.name not in ("parallax", "kenburns"):
            raise BadRequest(f"a {shot_type} shot is made by parallax or kenburns, not {wanted}")
        if shot_type == "generated_video" and b.name in ("parallax", "kenburns"):
            raise BadRequest(f"a generated_video shot needs a video model, not {wanted}")
        if b.name == "parallax" and not b.find()["found"]:
            return get("kenburns"), "DepthFlow is not installed, so Ken Burns made this shot"
        return b, None
    if shot_type == "kenburns":
        return get("kenburns"), None
    if shot_type == "parallax":
        if get("parallax").find()["found"]:
            return get("parallax"), None
        return get("kenburns"), "DepthFlow is not installed, so Ken Burns made this shot"
    env_order = [x.strip() for x in os.environ.get("KAITO_VIDEO_ORDER", "").split(",") if x.strip()]
    if draft:
        order = ["ltx-mlx"]
    elif env_order:
        order = env_order
    elif last:
        order = ["ltx-mlx", "h3-metal", "h3-mlx", "h3"]
    else:
        order = list(VIDEO)
    total = lv_media.memory().get("total_gb")
    for name in order:
        b = get(name)
        # Auto never picks an engine that cannot fit this Mac at all (h3-mlx on 48 GB); naming it still can.
        if b.find()["found"] and not (total and b.need() > total):
            return b, None
    raise NotFound("no video backend is installed (" + ", ".join(order) + "). Run doctor to see what each needs.")


def kenburns_cmd(img, move, secs, size, fps, dst):
    w, h = size
    frames = max(2, int(round(secs * fps)))
    z, x, y = (re.sub(r"\bF\b", str(frames), e) for e in MOVES[move])
    big = f"{w * 2}:{h * 2}"
    vf = (f"scale={big}:force_original_aspect_ratio=increase,crop={big},"
          f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={fps},format=yuv420p")
    return [lv_media.tool("ffmpeg") or "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", img, "-vf", vf, "-frames:v", str(frames),
            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-movflags", "+faststart", "-an", dst], frames


# ---------------------------------------------------------------- ComfyUI templates

def h3_template(lora=None, last=False):
    """The H3 image-to-video template, in memory: the chosen LoRA is checked like any model file, and a last frame
    goes to MiniMaxH3ImageToVideo's last_frame input (the node resizes and crops it)."""
    meta, graph = comfy.load_template(os.path.join(WORKFLOWS, "h3_i2v.json"))
    meta, graph = copy.deepcopy(meta), copy.deepcopy(graph)
    for m in meta.get("models", []):
        if m.get("node") == "LoraLoaderModelOnly":
            m["file"] = "{{lora}}"
    if lora:
        meta["defaults"]["lora"] = lora
    if last:
        graph["last"] = {"class_type": "LoadImage", "inputs": {"image": "{{last_image}}"}}
        graph["cond"]["inputs"]["last_frame"] = ["last", 0]
    return meta, graph


def comfy_generate(template, params, uploads, out_tmp, opts):
    """Lock, check, run one ComfyUI job and move its video to out_tmp. Returns {seconds, params, comfy}."""
    meta, graph = comfy.load_template(template)
    p = comfy.coerce(meta, {k: v for k, v in params.items() if v is not None})
    need = opts.get("need_gb")
    need = float(need) if need is not None else comfy.need_gb_for(meta, None)
    dummy = {k: "x" for k in list(uploads) + ["image", "video", "last_image"]}

    def preflight(c):
        comfy.resolve_models(c, meta, p, comfy.fill(graph, {**p, **dummy}))

    t0 = time.time()
    with comfy.heavy_session(opts.get("url"), opts.get("start", False), need, opts.get("lock_timeout", 3600),
                             opts.get("settle", 3.0), preflight) as c:
        for key, path in uploads.items():
            p[key] = c.upload(path)
        with tempfile.TemporaryDirectory(prefix=".comfy-", dir=os.path.dirname(out_tmp)) as td:
            res = comfy.run_template(c, {"meta": meta, "graph": graph}, p, td, opts.get("timeout", 3600))
            outs = [f for f in res["files"] if f["kind"] == "video"] or res["files"]
            os.replace(outs[0]["path"], out_tmp)
        base = c.base
    shown = {k: v for k, v in p.items() if k not in uploads}
    return {"seconds": round(time.time() - t0, 1), "params": shown, "comfy": base, "license": meta.get("license")}


# ---------------------------------------------------------------- heavy runs outside ComfyUI

def free_comfy_first():
    """Unload ComfyUI models before an MLX or Metal engine loads, when a ComfyUI is up and idle."""
    if os.environ.get("KAITO_FREE_COMFY", "1") == "0":
        return
    try:
        base = comfy.find_server()
    except comfy.ComfyError:
        return
    if base:
        c = comfy.Comfy(base)
        if not c.busy():
            c.free(0)


def run_heavy(backend, cmd, need_gb, lock_timeout=3600, timeout=None, env=None):
    """Hold the heavy-model lock, refuse when free memory is below the need, keep the Mac awake, run the engine."""
    if not backend.heavy:
        return lv_media.run_engine(cmd, env=lv_media.engine_env(env), timeout=timeout, cwd=backend.workdir())
    with comfy.heavy_lock(lock_timeout):
        free_comfy_first()
        m = lv_media.memory()
        if need_gb and m.get("free_gb") is not None and m["free_gb"] < need_gb:
            raise Refused(f"not enough free memory: {m['free_gb']:.1f} GB free of {m['total_gb']:.1f} GB, "
                          f"{backend.name} needs {need_gb:.1f} GB. Not starting, so the Mac does not swap. "
                          "Close other apps and retry, or lower the need with --need-gb if you know better.")
        print(f"memory ok: {m.get('free_gb')} GB free, {need_gb:.1f} GB needed ({backend.name})", file=sys.stderr, flush=True)
        caf = lv_media.caffeinate()
        try:
            return lv_media.run_engine(cmd, env=lv_media.engine_env(env), timeout=timeout, cwd=backend.workdir())
        finally:
            if caf:
                caf.terminate()
