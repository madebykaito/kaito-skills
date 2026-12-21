#!/usr/bin/env python3
"""keyframes: stills for Reel shots and posts with local mflux models.

Python 3 standard library only. The engines are external programs in MFLUX_BIN_DIR:
  mflux-generate-z-image-turbo     people, realism (Z-Image Turbo)
  mflux-generate-flux3, -flux3-edit hero stills and multi-reference stills (FLUX 3 Image Klein)
  mflux-generate-qwen-2.1          layout and text-heavy stills (Qwen-Image-2.1)
  mflux-generate-krea2             editorial ad looks (Krea 2 Turbo)
  mflux-generate-flux2(-edit)      the original same-face path (FLUX.2 klein)
  mflux-upscale-seedvr2            upscale a finished still
  mflux-train                      LoRA for a character
  mflux-capabilities               flag and version check for doctor
  ffmpeg (FFMPEG_BIN or PATH)      scale, crop, contact sheet, grain and tone curve
  a python with dlib (LIKENESS_PYTHON) likeness score, optional

CLI names and flags were read from mflux-community/mflux at tag v.0.25.0 (pyproject.toml scripts,
src/mflux/cli/parser/parsers.py and each command's build_parser) on 2026-12-21.

Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 4 engine or tool not found.
"""
import argparse
import contextlib
import copy
import datetime
import hashlib
import json
import math
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import zipfile

MFLUX_PIN = "0.25.0"
LOCK_DEFAULT = "/tmp/kaito-heavy.lock"
LOCK_TIMEOUT_DEFAULT = 3600.0
STYLE_CAP = 900

# Generation sizes per aspect, multiples of 16. 864x1536 times 1.25 is exactly 1080x1920.
BASE_SIZES = {"9:16": [864, 1536], "1:1": [1024, 1024], "4:5": [896, 1120], "16:9": [1344, 768]}
# Qwen-Image's published aspect sizes (model card of Qwen-Image 1); 4:5 is rounded to 16.
QWEN_SIZES = {"9:16": [928, 1664], "1:1": [1328, 1328], "4:5": [1056, 1328], "16:9": [1664, 928]}

# The model table. Every value can be changed in $KAITO_HOME/keyframes/models.json without a code change.
# quantize is for takes, final_quantize for `finish --rerender`. memory_gb is the peak at `quantize`:
# "measured" values are mflux's "Peak MLX memory" from takes on the 48 GB M5 Max (or the mflux READMEs where
# noted); "estimate" values still need that benchmark.
# Licences: the two checked weights keep the gate; the rest are recorded as unchecked (owner's decision).
TABLE = {
    "z-image-turbo": {
        "name": "Z-Image Turbo",
        "bin": "mflux-generate-z-image-turbo",
        "edit_bin": None,
        "repo": "Tongyi-MAI/Z-Image-Turbo",
        "mflux_model": "z-image-turbo",
        "steps": 9,
        "guidance": None,
        "quantize": 8,
        "final_quantize": None,
        "sizes": BASE_SIZES,
        "prompt_style": "z-image",
        "negative": False,
        "max_refs": 0,
        "precision": True,
        "compute_precision": None,
        "lora": True,
        "train": True,
        "memory_gb": [30, "measured, M5 Max 48 GB, -q 8, 864x1536, 2 seeds"],
        "kinds": ["still"],
        "license": "apache-2.0",
        "commercial": True,
        "card": "https://huggingface.co/Tongyi-MAI/Z-Image-Turbo",
    },
    "flux3-image-klein": {
        "name": "FLUX 3 Image Klein",
        "bin": "mflux-generate-flux3",
        "edit_bin": "mflux-generate-flux3-edit",
        "repo": "black-forest-labs/flux-3-image-klein",
        "mflux_model": "flux3-image-klein",
        "steps": 16,
        "guidance": None,
        "quantize": 8,
        "final_quantize": None,
        "sizes": BASE_SIZES,
        "prompt_style": "flux3",
        "negative": False,
        "max_refs": 10,
        "precision": True,
        "compute_precision": None,
        "lora": True,
        "train": False,
        "memory_gb": [23, "measured, M4 Pro, -q 8, 1024x1024"],
        "kinds": ["still", "same-face", "edit"],
        "license": "unchecked",
        "commercial": None,
        "card": "https://huggingface.co/black-forest-labs/flux-3-image-klein",
    },
    "qwen-image-2.1": {
        "name": "Qwen-Image-2.1",
        "bin": "mflux-generate-qwen-2.1",
        "edit_bin": None,
        "repo": "Qwen/Qwen-Image-2.1",
        "mflux_model": "qwen-image-2.1",
        "steps": 40,
        "guidance": None,
        "quantize": 8,
        "final_quantize": 8,
        "sizes": QWEN_SIZES,
        "prompt_style": "qwen",
        "negative": False,
        "max_refs": 0,
        "precision": True,
        "compute_precision": None,
        "lora": True,
        "train": False,
        "memory_gb": [30, "measured, M5 Max 48 GB, -q 8, 928x1664, 2 seeds"],
        "kinds": ["still"],
        "license": "unchecked",
        "commercial": None,
        "card": "https://huggingface.co/Qwen/Qwen-Image-2.1",
    },
    "krea-2": {
        "name": "Krea 2 Turbo",
        "bin": "mflux-generate-krea2",
        "edit_bin": None,
        "repo": "krea/Krea-2-Turbo",
        "mflux_model": "krea-2",
        "steps": 8,
        "guidance": None,
        "quantize": 8,
        "final_quantize": 8,
        "sizes": BASE_SIZES,
        "prompt_style": "krea",
        "negative": False,
        "max_refs": 0,
        "precision": False,
        "compute_precision": None,
        "lora": True,
        "train": False,
        "memory_gb": [20, "estimate"],
        "kinds": ["still"],
        "license": "unchecked",
        "commercial": None,
        "card": "https://huggingface.co/krea/Krea-2-Turbo",
    },
    "flux2-klein-4b": {
        "name": "FLUX.2 klein 4B",
        "bin": "mflux-generate-flux2",
        "edit_bin": "mflux-generate-flux2-edit",
        "repo": "black-forest-labs/FLUX.2-klein-4B",
        "mflux_model": "flux2-klein-4b",
        "steps": 4,
        "guidance": None,
        "quantize": 8,
        "final_quantize": None,
        "sizes": BASE_SIZES,
        "prompt_style": "flux2",
        "negative": False,
        "max_refs": 10,
        "precision": True,
        "compute_precision": None,
        "lora": True,
        "train": True,
        "memory_gb": [13, "measured, M5 Max 48 GB, -q 8, 864x1536, 2 seeds"],
        "kinds": ["still", "same-face", "edit"],
        "license": "apache-2.0",
        "commercial": True,
        "card": "https://huggingface.co/black-forest-labs/FLUX.2-klein-4B",
    },
    "flux2-klein-9b": {
        "name": "FLUX.2 klein 9B",
        "bin": "mflux-generate-flux2",
        "edit_bin": "mflux-generate-flux2-edit",
        "repo": "black-forest-labs/FLUX.2-klein-9B",
        "mflux_model": "flux2-klein-9b",
        "steps": 4,
        "guidance": None,
        "quantize": 8,
        "final_quantize": 8,
        "sizes": BASE_SIZES,
        "prompt_style": "flux2",
        "negative": False,
        "max_refs": 10,
        "precision": True,
        "compute_precision": None,
        "lora": True,
        "train": True,
        "memory_gb": [20, "estimate"],
        "kinds": ["same-face", "edit"],
        "license": "flux-non-commercial-license",
        "commercial": False,
        "card": "https://huggingface.co/black-forest-labs/FLUX.2-klein-9B",
    },
}
# Routes use the two models kept on the owner's Mac (owner's decision, 2026-12-12): Z-Image Turbo for people
# and editorial looks, FLUX.2 klein 4B for everything that needs references or a clean hero or layout. The
# FLUX 3, Qwen-Image-2.1 and Krea 2 rows stay in the table for an override file, but nothing routes to them.
JOBS = {
    "people": "z-image-turbo",
    "hero": "flux2-klein-4b",
    "layout": "flux2-klein-4b",
    "editorial": "z-image-turbo",
    "edit": "flux2-klein-4b",
    "same-face": "flux2-klein-4b",
    "product": "flux2-klein-4b",
}
UPSCALE = {"bin": "mflux-upscale-seedvr2", "model": "seedvr2-3b", "repo": "numz/SeedVR2_comfyUI", "quantize": None, "softness": 0.0}
DEFAULT_MODEL = {"still": "z-image-turbo", "same-face": "flux2-klein-4b", "edit": "flux2-klein-4b"}
ENTRY_KEYS = set(TABLE["z-image-turbo"])
REQUIRED_NEW_KEYS = {"bin", "repo", "mflux_model", "sizes", "prompt_style"}

# Old size names for the single-image commands: (generate width, height, final width, height).
SIZES = {
    "reel": (864, 1536, 1080, 1920),
    "square": (1024, 1024, 1080, 1080),
    "portrait": (896, 1120, 1080, 1350),
    "landscape": (1344, 768, 1920, 1080),
}

STILL_TYPES = {"generated_image", "generated_video", "parallax", "kenburns"}
SHOT_JOBS = {"people", "hero", "layout", "editorial", "product"}  # values of visual.job in shots.json

# Words that give the AI look or say nothing. look.json `banned` adds to them.
BANNED_BUILTIN = [
    "flawless", "perfect", "perfectly", "stunning", "magazine quality", "magazine cover", "creamy bokeh",
    "masterpiece", "best quality", "highly detailed", "ultra detailed", "ultra realistic", "ultra-realistic",
    "hyperrealistic", "hyper-realistic", "8k", "4k", "award winning", "award-winning", "beautiful", "gorgeous",
    "immaculate", "pristine", "airbrushed", "porcelain skin", "smooth skin", "glowing skin", "sparkling eyes",
    "trending on artstation", "breathtaking", "cinematic masterpiece",
]
POSE_RE = re.compile(r"\b(pos(e|es|ed|ing)|looking at the camera|looks at the camera|smil(e|es|ing) at the camera|stares? into the camera)\b", re.I)
PLACE_RE = re.compile(r"\b(at|in|on|inside|beside|by|near|under|over|across|against|behind)\b", re.I)
VERBS = (
    "holds|hold|pours|pour|lifts|lift|drops|drop|reads|read|writes|write|walks|walk|drinks|drink|sips|sip|carries|"
    "carry|opens|open|closes|close|stirs|stir|cuts|cut|types|type|leans|lean|reaches|reach|sits|sit|stands|stand|"
    "turns|turn|picks|pick|places|place|puts|put|wipes|wipe|ties|tie|checks|check|unfurl|unfurls|rises|rise|steams|steam"
)
ACTION_RE = re.compile(r"\b(\w+ing|" + VERBS + r")\b", re.I)
PERSON_RE = re.compile(r"\b(woman|women|man|men|person|people|girl|boy|child|kid|she|he|her|his|hands?|face|worker|mother|father)\b", re.I)

SHOT_TEXT = {
    "extreme_close_up": "Extreme close-up", "close_up": "Close-up", "medium": "Medium shot",
    "wide": "Wide shot", "detail": "Detail shot", "top_down": "Top-down shot",
}
ASPECT_TEXT = {"9:16": "a vertical 9:16 frame", "1:1": "a square frame", "4:5": "a vertical 4:5 frame", "16:9": "a horizontal 16:9 frame"}
POSITION_TEXT = {
    "left_third": "the subject on the left third of the frame",
    "right_third": "the subject on the right third of the frame",
    "center": "the subject in the center of the frame",
    "lower_third": "the subject in the lower third of the frame",
    "upper_third": "the subject in the upper third of the frame",
}
ZONE_TEXT = {
    "top": "the top third of the frame left as plain, empty background",
    "middle": "a plain, empty band across the middle of the frame",
    "bottom": "the bottom third of the frame left as plain, empty surface",
}
SKIN_LONG = "Natural, unretouched skin with visible pores, faint freckles and fine peach fuzz."
SKIN_SHORT = "Real skin texture with visible pores."

# Per-model prompt order and length. See references/prompting.md.
STYLES = {
    "z-image": {"order": ["framing", "subject", "skin", "place", "clutter", "light", "camera", "style"], "words": [60, 250], "refs": False},
    "flux3": {"order": ["framing", "subject", "skin", "place", "clutter", "light", "style_line", "refs"], "words": [40, 140], "refs": True},
    "flux2": {"order": ["subject", "skin", "camera", "style", "place", "clutter", "light", "framing", "refs"], "words": [30, 80], "refs": True},
    "krea": {"order": ["subject", "skin_short", "place", "light", "style", "framing"], "words": [20, 70], "refs": False},
    "qwen": {"order": ["framing", "subject", "skin", "place", "clutter", "light", "camera", "style"], "words": [60, 250], "refs": False},
}


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def log(msg):
    print(msg, flush=True)


def note(msg):
    print(msg, file=sys.stderr, flush=True)


def kv(key, value):
    if isinstance(value, bool):
        value = "yes" if value else "no"
    elif value is None:
        value = ""
    print(f"{key}={value}", flush=True)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def kaito_home():
    return os.environ.get("KAITO_HOME") or os.path.join(os.path.expanduser("~"), ".kaito")


def bin_dir():
    return os.path.expanduser(os.environ.get("MFLUX_BIN_DIR") or "~/.local/bin")


def engine_path(name):
    return os.path.join(bin_dir(), name)


def find_engine(name):
    path = engine_path(name)
    if os.path.isfile(path) and os.access(path, os.X_OK):
        return path
    raise Fail(
        f"engine not found: {path}\n"
        f"Install mflux (uv tool install mflux=={MFLUX_PIN}) or set MFLUX_BIN_DIR to the folder that holds {name}.",
        4,
    )


def find_ffmpeg():
    cand = os.environ.get("FFMPEG_BIN")
    if cand:
        cand = os.path.expanduser(cand)
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
        raise Fail(f"ffmpeg not found: FFMPEG_BIN={cand}", 4)
    return shutil.which("ffmpeg")


def need_ffmpeg(why):
    f = find_ffmpeg()
    if not f:
        raise Fail(f"ffmpeg not found: {why}. Install ffmpeg (brew install ffmpeg) or set FFMPEG_BIN.", 4)
    return f


# ---------- model table ----------

def override_path():
    return os.path.join(kaito_home(), "keyframes", "models.json")


def load_table():
    """The model table with the overrides in $KAITO_HOME/keyframes/models.json applied."""
    table = copy.deepcopy(TABLE)
    jobs = dict(JOBS)
    up = dict(UPSCALE)
    path = override_path()
    if not os.path.isfile(path):
        return table, jobs, up, None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read {path}: {e}", 1)
    if not isinstance(data, dict):
        raise Fail(f"{path}: expected an object with models, jobs or upscale", 1)
    unknown = set(data) - {"models", "jobs", "upscale", "note", "version"}
    if unknown:
        raise Fail(f"{path}: unknown keys {sorted(unknown)}", 1)
    for key, entry in (data.get("models") or {}).items():
        if not isinstance(entry, dict):
            raise Fail(f"{path}: models.{key} must be an object", 1)
        bad = set(entry) - ENTRY_KEYS
        if bad:
            raise Fail(f"{path}: models.{key} has unknown fields {sorted(bad)}", 1)
        if key in table:
            table[key].update(entry)
        else:
            missing = REQUIRED_NEW_KEYS - set(entry)
            if missing:
                raise Fail(f"{path}: new model {key} needs {sorted(missing)}", 1)
            base = {k: None for k in ENTRY_KEYS}
            base.update({"name": key, "steps": None, "negative": False, "max_refs": 0, "precision": False, "lora": False,
                         "train": False, "kinds": ["still"], "license": "unchecked", "commercial": None, "card": None,
                         "memory_gb": [None, "unknown"]})
            base.update(entry)
            table[key] = base
        e = table[key]
        if e["prompt_style"] not in STYLES:
            raise Fail(f"{path}: models.{key}.prompt_style must be one of {sorted(STYLES)}", 1)
        for q in ("quantize", "final_quantize"):
            if e[q] not in (None, 3, 4, 5, 6, 8):
                raise Fail(f"{path}: models.{key}.{q} must be null, 3, 4, 5, 6 or 8", 1)
        if not isinstance(e["sizes"], dict) or not all(_size_ok(v) for v in e["sizes"].values()):
            raise Fail(f"{path}: models.{key}.sizes must map aspects to [width, height] multiples of 16", 1)
    for job, key in (data.get("jobs") or {}).items():
        if key not in table:
            raise Fail(f"{path}: jobs.{job} names unknown model {key}", 1)
        jobs[job] = key
    upd = data.get("upscale") or {}
    bad = set(upd) - set(UPSCALE)
    if bad:
        raise Fail(f"{path}: upscale has unknown fields {sorted(bad)}", 1)
    up.update(upd)
    return table, jobs, up, path


def _size_ok(v):
    return isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) and x >= 256 and x % 16 == 0 for x in v)


def gen_size(entry, aspect, project_size):
    sizes = entry["sizes"]
    if aspect in sizes:
        return tuple(sizes[aspect])
    # Unknown aspect: keep the area of the model's 9:16 size, at the project's ratio.
    w0, h0 = sizes.get("9:16") or next(iter(sizes.values()))
    pw, ph = project_size
    area = w0 * h0
    w = math.sqrt(area * pw / ph)
    h = w * ph / pw
    return max(256, int(w / 16 + 0.5) * 16), max(256, int(h / 16 + 0.5) * 16)


def build_cmd(entry, engine, prompt, width, height, seeds, output, refs=(), steps=None, guidance=None,
              quantize=None, precision=None, low_ram=False, vae_tiling=False, loras=(), negative=None,
              include_model=True):
    """One mflux command line. Order matches the original still and same-face commands."""
    cmd = [engine]
    if include_model:
        cmd += ["--model", entry["mflux_model"]]
    if refs:
        cmd += ["--image-paths", *refs]
    cmd += [f"--prompt={prompt}", "--width", str(width), "--height", str(height), "--seed", *[str(s) for s in seeds]]
    if steps:
        cmd += ["--steps", str(steps)]
    if guidance is not None:
        cmd += ["--guidance", str(guidance)]
    if negative and entry.get("negative"):
        cmd += [f"--negative-prompt={negative}"]
    if quantize:
        cmd += ["--quantize", str(quantize)]
    if precision and entry.get("precision"):
        cmd += ["--compute-precision", precision]
    if low_ram:
        cmd += ["--low-ram"]
    if vae_tiling:
        cmd += ["--vae-tiling"]
    for path, scale in loras:
        cmd += ["--lora", path, str(scale)]
    cmd += ["--output", output]
    return cmd


# ---------- heavy lock and engine runs ----------

def lock_path():
    return os.environ.get("KAITO_HEAVY_LOCK") or LOCK_DEFAULT


def lock_timeout(value=None):
    if value is not None:
        return float(value)
    env = os.environ.get("KAITO_LOCK_TIMEOUT")
    if env:
        try:
            return float(env)
        except ValueError:
            raise Fail(f"bad KAITO_LOCK_TIMEOUT '{env}': use seconds", 2)
    return LOCK_TIMEOUT_DEFAULT


@contextlib.contextmanager
def heavy_lock(timeout):
    """One heavy model at a time. Gives up after `timeout` seconds and never removes a lock it does not hold."""
    path = lock_path()
    deadline = time.monotonic() + timeout
    told = False
    while True:
        try:
            os.mkdir(path)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise Fail(
                    f"heavy lock busy for {timeout:g}s: {path}\n"
                    "Another model run holds it. Wait for it, or if no model is running, remove it with: rm -r " + path,
                    3,
                )
            if not told:
                note(f"waiting for the heavy lock {path} (up to {timeout:g}s)")
                told = True
            time.sleep(0.2)
        except OSError as e:
            raise Fail(f"cannot make the heavy lock {path}: {e}", 1)
    pidfile = os.path.join(path, "pid")  # lets another skill reclaim the lock if this process dies
    with contextlib.suppress(OSError), open(pidfile, "w") as f:
        f.write(str(os.getpid()))
    previous = signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)
        with contextlib.suppress(OSError):
            os.remove(pidfile)
        try:
            os.rmdir(path)
        except OSError:
            pass


def run(cmd, timeout=None, cwd=None):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Fail(f"{os.path.basename(cmd[0])} timed out", 1)
    except OSError as e:
        raise Fail(f"could not start {cmd[0]}: {e}", 4)
    if r.returncode != 0:
        tail = "\n".join(r.stdout.strip().splitlines()[-12:])
        raise Fail(f"{os.path.basename(cmd[0])} failed with exit {r.returncode}\n{tail}", 1)
    return r.stdout


def run_heavy(cmd, timeout, wait):
    t0 = time.time()
    with heavy_lock(wait):
        t0 = time.time()
        out = run(cmd, timeout=timeout)
    return out, time.time() - t0


def peak_gb(output):
    m = re.findall(r"Peak MLX memory:\s*([\d.]+)\s*GB", output or "")
    return float(m[-1]) if m else None


# ---------- files ----------

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, data):
    """ensure_ascii=False, two-space indent, final newline, temp file in the same folder then rename."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def write_json_new(path, data):
    if os.path.exists(path):
        raise Fail(f"exists: {path} (outputs are never overwritten)", 1)
    write_json(path, data)


def place_new(src, dst):
    """Move src to dst. Fails if dst exists: outputs are never overwritten."""
    try:
        os.link(src, dst)
    except FileExistsError:
        raise Fail(f"exists: {dst} (outputs are never overwritten)", 1)
    except OSError:
        if os.path.exists(dst):
            raise Fail(f"exists: {dst} (outputs are never overwritten)", 1)
        shutil.copyfile(src, dst)
    with contextlib.suppress(OSError):
        os.unlink(src)


def read_json(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise Fail(f"{what} not found: {path}", 1)
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read {what} {path}: {e}", 1)


# ---------- prompt builder ----------

def banned_list(look):
    extra = [w for w in (look or {}).get("banned") or [] if isinstance(w, str) and w.strip()]
    seen, out = set(), []
    for w in BANNED_BUILTIN + extra:
        k = w.strip().lower()
        if k not in seen:
            seen.add(k)
            out.append(w.strip())
    return sorted(out, key=len, reverse=True)


def strip_banned(text, banned):
    found = []
    for w in banned:
        rx = re.compile(r"(?<!\w)" + re.escape(w) + r"(?!\w)", re.I)
        if rx.search(text):
            found.append(w.lower())
            text = rx.sub("", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    text = re.sub(r",\s*([,.;:])", r"\1", text)
    text = re.sub(r"(^|[.;:]\s*),\s*", r"\1", text)
    text = re.sub(r"\b(a|an|the)\s+(?=[,.;:])", "", text, flags=re.I)
    return text.strip(), found


def sentence(text):
    t = (text or "").strip()
    if not t:
        return ""
    t = t[0].upper() + t[1:]
    return t if t[-1] in ".!?" else t + "."


def look_light(look):
    light = (look or {}).get("light") or {}
    q = (light.get("quality") or "").strip()
    d = (light.get("direction") or "").strip()
    if q and d:
        return f"{q}, coming from the {d}"
    return q or (f"light from the {d}" if d else "")


def build_prompt(fields, entry, look=None, strict=False):
    """Writes one prompt in the model's order and length, strips banned words and lints it."""
    style_id = entry["prompt_style"]
    style = STYLES[style_id]
    f = fields
    warnings = []
    person = f.get("person")
    if person is None:
        person = bool(PERSON_RE.search(f.get("subject", "") + " " + f.get("action", "")))
    skin = f.get("skin")
    if skin is None:
        skin = person
    parts = {}
    frame = []
    if f.get("shot_size") in SHOT_TEXT:
        frame.append(SHOT_TEXT[f["shot_size"]] + (f" in {ASPECT_TEXT[f['aspect']]}" if f.get("aspect") in ASPECT_TEXT else ""))
    elif f.get("aspect") in ASPECT_TEXT:
        frame.append(ASPECT_TEXT[f["aspect"]][2:].capitalize() if ASPECT_TEXT[f["aspect"]].startswith("a ") else ASPECT_TEXT[f["aspect"]])
    if f.get("position") in POSITION_TEXT:
        frame.append(POSITION_TEXT[f["position"]])
    elif f.get("position"):
        frame.append(f["position"])
    if f.get("text_zone") in ZONE_TEXT:
        frame.append(ZONE_TEXT[f["text_zone"]])
    elif f.get("text_zone"):
        frame.append(f["text_zone"])
    parts["framing"] = sentence(", ".join(frame))
    subj = (f.get("subject") or "").strip().rstrip(".")
    act = (f.get("action") or "").strip().rstrip(".")
    parts["subject"] = sentence(", ".join(x for x in (subj, act) if x))
    parts["skin"] = SKIN_LONG if skin else ""
    parts["skin_short"] = SKIN_SHORT if skin else ""
    parts["place"] = sentence(f.get("place"))
    parts["clutter"] = sentence(f"everyday clutter nearby: {f['clutter']}") if f.get("clutter") else ""
    parts["light"] = sentence(f.get("light"))
    cam = (f.get("camera") or "").strip().rstrip(".")
    if cam and not re.match(r"(?i)(shot|photographed|filmed|taken)\b", cam):
        cam = "shot on " + cam
    parts["camera"] = sentence(cam)
    parts["style"] = sentence((f.get("style") or "")[:STYLE_CAP])
    parts["style_line"] = " ".join(x for x in (parts["camera"], parts["style"]) if x)
    refs = f.get("refs") or []
    if refs and style["refs"] and entry.get("max_refs"):
        parts["refs"] = " ".join(sentence(f"image {i} is {role}") for i, (_p, role) in enumerate(refs, 1))
    else:
        parts["refs"] = ""
        if refs:
            warnings.append(f"refs-ignored: {entry['name']} takes no reference images, so the face or product will not match")
    text = " ".join(parts[k] for k in style["order"] if parts.get(k))
    text, stripped = strip_banned(text, banned_list(look))
    if stripped and strict:
        raise Fail("refused: banned words in the prompt: " + ", ".join(stripped), 3)
    blob = " ".join(x for x in (subj, act) if x)
    if not f.get("place") and not PLACE_RE.search(blob):
        warnings.append("no-place: say where this happens")
    if not f.get("light"):
        warnings.append("no-light: give the light a direction and a quality")
    if not act and not ACTION_RE.search(subj):
        warnings.append("no-action: give the subject something to do, not a pose")
    if POSE_RE.search(blob):
        warnings.append("staged-pose: replace the pose with a task and a reason for the expression")
    if f.get("negative"):
        if entry.get("negative"):
            pass
        else:
            warnings.append(f"negative-ignored: {entry['name']} does nothing with a negative prompt")
    words = len(text.split())
    lo, hi = style["words"]
    if words < lo:
        warnings.append(f"short: {words} words, {style_id} prompts work best at {lo} to {hi}")
    elif words > hi:
        warnings.append(f"long: {words} words, {style_id} prompts work best at {lo} to {hi}")
    for w in stripped:
        warnings.append(f"stripped: {w}")
    return {"prompt": text, "words": words, "style": style_id, "warnings": warnings, "stripped": stripped,
            "negative": f.get("negative") if entry.get("negative") else None}


# ---------- project ----------

def project_dir(p):
    d = os.path.abspath(os.path.expanduser(p))
    if not os.path.isfile(os.path.join(d, "shots.json")):
        raise Fail(f"not a project folder (no shots.json): {d}", 1)
    return d


def load_project(d):
    shots = read_json(os.path.join(d, "shots.json"), "shots.json")
    look = read_json(os.path.join(d, "look.json"), "look.json") if os.path.isfile(os.path.join(d, "look.json")) else {}
    brief = read_json(os.path.join(d, "brief.json"), "brief.json") if os.path.isfile(os.path.join(d, "brief.json")) else {}
    if not isinstance(shots.get("shots"), list):
        raise Fail("shots.json has no shots list", 1)
    return shots, look, brief


def find_shot(shots, sid):
    for s in shots["shots"]:
        if s.get("id") == sid:
            return s
    raise Fail(f"no shot {sid} in shots.json", 2)


def rel(d, path):
    return os.path.relpath(path, d).replace(os.sep, "/")


def safe_rel(d, relpath, what):
    if not isinstance(relpath, str) or not relpath or os.path.isabs(relpath) or ".." in relpath.replace("\\", "/").split("/"):
        raise Fail(f"bad {what} path '{relpath}': paths in project files are relative to the project", 1)
    return os.path.join(d, relpath)


def shot_refs(d, shot):
    """Reference images with a role each: characters, then product, then other references."""
    v = shot.get("visual") or {}
    out, seen = [], set()

    def add(relpath, role):
        if relpath in seen:
            return
        seen.add(relpath)
        out.append((relpath, role))

    for c in v.get("characters") or []:
        add(f"sheets/{c}.png", f"the same person ({c}): keep the face, hair, skin tone and build")
    if v.get("product"):
        p = v["product"]
        add(f"sheets/{p}.png", f"the product ({p}): keep its shape, label, printed text and colours")
    for r in v.get("references") or []:
        add(r, "a look reference: match its light and colour, not its content")
    return out


def shot_fields(shot, look, aspect, refs):
    v = shot.get("visual") or {}
    subject = (v.get("first_frame") or v.get("description") or "").strip()
    clutter = ""
    truth = ((look.get("market") or {}).get("local_truth") or []) if look else []
    if v.get("shot_size") in ("medium", "wide") and truth:
        low = subject.lower()
        items = [t for t in truth if isinstance(t, str) and t.split()[-1].lower() not in low]
        clutter = ", ".join(items[:2])
    return {
        "subject": subject,
        "action": "",
        "place": "",
        "light": look_light(look),
        "camera": ((look.get("camera") or {}).get("line") or "") if look else "",
        "style": (look.get("style_text") or "") if look else "",
        "position": v.get("subject_position"),
        "text_zone": v.get("text_zone"),
        "shot_size": v.get("shot_size"),
        "aspect": aspect,
        "clutter": clutter,
        "person": True if v.get("characters") else None,
        "skin": None,
        "refs": refs,
        "negative": v.get("negative_prompt"),
    }


def pick_job(shot, refs, job, jobs):
    if job:
        if job not in jobs:
            raise Fail(f"unknown --job '{job}': use one of {', '.join(sorted(jobs))}", 2)
        return job
    v = shot.get("visual") or {}
    hint = v.get("job") if v.get("job") in SHOT_JOBS and v.get("job") in jobs else None  # visual.job, a routing hint
    if refs:
        if v.get("characters"):
            return "same-face"  # a face reference needs the edit model, whatever the hint
        if v.get("product") or hint == "product":
            return "product"
        return hint or "edit"  # look references only: a model that takes none drops them
    if hint:
        return hint
    if v.get("characters") or PERSON_RE.search(v.get("first_frame") or ""):
        return "people"
    return "hero"


def plan_shot(d, shots, look, shot, a, table, jobs):
    """Everything needed to make or preview the still of one shot."""
    aspect = shots.get("aspect") or "9:16"
    size = tuple(shots.get("size") or [1080, 1920])
    refs = shot_refs(d, shot)
    missing = [r for r, _ in refs if not os.path.isfile(safe_rel(d, r, "reference"))]
    if missing:
        if not getattr(a, "allow_missing_refs", False):
            raise Fail(
                f"{shot['id']}: missing reference {', '.join(missing)}. Make the sheet first, or pass --allow-missing-refs "
                "to go on without it (the face or product will not match).",
                1,
            )
        refs = [(r, role) for r, role in refs if r not in missing]
    job = pick_job(shot, refs, getattr(a, "job", None), jobs)
    key = getattr(a, "model", None) or jobs[job]
    if key not in table:
        raise Fail(f"unknown --model '{key}': use one of {', '.join(sorted(table))}", 2)
    entry = table[key]
    warnings = [f"missing-ref: {m}" for m in missing]
    use_refs = refs
    if refs and not entry.get("max_refs"):
        use_refs = []
    elif refs and len(refs) > entry["max_refs"]:
        raise Fail(f"{shot['id']}: {len(refs)} references, {entry['name']} takes at most {entry['max_refs']}", 2)
    fields = shot_fields(shot, look, aspect, refs)
    built = build_prompt(fields, entry, look, strict=getattr(a, "strict", False))
    built["warnings"] = warnings + built["warnings"]
    gw, gh = gen_size(entry, aspect, size)
    return {"job": job, "key": key, "entry": entry, "refs": use_refs, "built": built, "gen": (gw, gh),
            "size": size, "aspect": aspect}


def update_shot(d, sid, fn):
    """Re-reads shots.json, changes one shot through fn, writes it back. Other keys stay as they were."""
    path = os.path.join(d, "shots.json")
    data = read_json(path, "shots.json")
    shot = find_shot(data, sid)
    fn(shot)
    write_json(path, data)


def take_numbers(folder, n):
    used = []
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            m = re.fullmatch(r"still-(\d+)\.(png|json)", name)
            if m:
                used.append(int(m.group(1)))
    start = max(used, default=0) + 1
    return list(range(start, start + n))


def lora_args(a):
    out = []
    for group in getattr(a, "lora", None) or []:
        if len(group) not in (1, 2):
            raise Fail("--lora takes a PATH and an optional SCALE", 2)
        path = os.path.abspath(os.path.expanduser(group[0]))
        if not os.path.isfile(path):
            raise Fail(f"LoRA not found: {path}", 1)
        try:
            scale = float(group[1]) if len(group) == 2 else 1.0
        except ValueError:
            raise Fail(f"bad LoRA scale '{group[1]}'", 2)
        out.append((path, scale))
    return out


def contact_sheet(d, folder, sid, size, ffmpeg):
    """Tiles every still take of a shot, in take order, into contact-<last take>.png."""
    takes = sorted(
        (int(m.group(1)), name) for name in os.listdir(folder) if (m := re.fullmatch(r"still-(\d+)\.png", name))
    )
    if not takes:
        return None
    out = os.path.join(folder, f"contact-{takes[-1][0]}.png")
    if os.path.exists(out):
        return out
    n = len(takes)
    cols = min(n, 4)
    rows = math.ceil(n / cols)
    cw = 270
    ch = int(round(cw * size[1] / size[0] / 2)) * 2
    graph = []
    cmd = [ffmpeg, "-loglevel", "error"]
    for i, (_n, name) in enumerate(takes):
        cmd += ["-i", os.path.join(folder, name)]
        graph.append(f"[{i}:v]scale={cw}:{ch}:force_original_aspect_ratio=decrease,pad={cw}:{ch}:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}]")
    graph.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,tile={cols}x{rows}:padding=6:color=white[out]")
    stage = tempfile.mkdtemp(prefix="keyframes-contact-")
    try:
        tmp = os.path.join(stage, "contact.png")
        run(cmd + ["-filter_complex", ";".join(graph), "-map", "[out]", "-frames:v", "1", tmp])
        if not os.path.isfile(tmp):
            raise Fail("ffmpeg wrote no contact sheet", 1)
        place_new(tmp, out)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return out


def needs_still(shot):
    return ((shot.get("visual") or {}).get("type")) in STILL_TYPES


def cmd_takes(a):
    d = project_dir(a.project)
    table, jobs, _up, _o = load_table()
    shots, look, brief = load_project(d)
    if a.shot:
        chosen = []
        for sid in a.shot:
            s = find_shot(shots, sid)
            if not needs_still(s):
                raise Fail(f"{sid} is {(s.get('visual') or {}).get('type')}; it needs no still", 2)
            chosen.append(s)
    else:
        chosen = [s for s in shots["shots"] if needs_still(s)]
    if not chosen:
        raise Fail("no shot needs a still", 1)
    n = a.n if a.n is not None else int(((brief.get("take_budget") or {}).get("still")) or 4)
    if n < 1 or n > 64:
        raise Fail("--n must be 1 to 64", 2)
    loras = lora_args(a)
    plans = [(s, plan_shot(d, shots, look, s, a, table, jobs)) for s in chosen]
    wait = lock_timeout(a.lock_timeout)
    ffmpeg = None if a.no_contact else find_ffmpeg()
    for shot, p in plans:
        sid = shot["id"]
        entry = p["entry"]
        engine = find_engine(entry["edit_bin"] if p["refs"] else entry["bin"])
        if loras and not entry.get("lora"):
            raise Fail(f"{entry['name']} takes no LoRA in this table", 2)
        folder = os.path.join(d, "takes", sid)
        os.makedirs(folder, exist_ok=True)
        numbers = take_numbers(folder, n)
        if a.seed is not None:
            seeds = [a.seed + i for i in range(n)]
        else:
            rng = random.SystemRandom()
            seeds = []
            while len(seeds) < n:
                s = rng.randrange(1, 2**31)
                if s not in seeds:
                    seeds.append(s)
        gw, gh = p["gen"]
        quant = entry["quantize"] if a.quantize is None else (a.quantize or None)
        precision = a.compute_precision or entry.get("compute_precision")
        refs_abs = [os.path.join(d, r) for r, _ in p["refs"]]
        built = p["built"]
        for w in built["warnings"]:
            note(f"warning: {sid}: {w}")
        stage = tempfile.mkdtemp(prefix="keyframes-takes-")
        try:
            cmd = build_cmd(entry, engine, built["prompt"], gw, gh, seeds, os.path.join(stage, "still-{seed}.png"),
                            refs=refs_abs, steps=a.steps or entry["steps"], guidance=entry["guidance"], quantize=quant,
                            precision=precision, low_ram=a.low_ram, vae_tiling=a.vae_tiling, loras=loras,
                            negative=built["negative"])
            note(f"{sid}: {n} takes with {p['key']} ({p['job']}) at {gw}x{gh}")
            out, secs = run_heavy(cmd, a.timeout or max(1800, 900 * n), wait)
            # mflux 0.25 appends "_seed_{seed}" to the output stem when it gets more than one seed
            # (cli/parser/parsers.py), so two seeds write still-5_seed_5.png, not still-5.png.
            made = [os.path.join(stage, f"still-{s}_seed_{s}.png" if len(seeds) > 1 else f"still-{s}.png") for s in seeds]
            lost = [m for m in made if not os.path.isfile(m)]
            if lost:
                raise Fail(f"{sid}: the engine wrote {n - len(lost)} of {n} images", 1)
            peak = peak_gb(out)
            paths = []
            for num, seed, src in zip(numbers, seeds, made):
                img = os.path.join(folder, f"still-{num}.png")
                side = os.path.join(folder, f"still-{num}.json")
                place_new(src, img)
                write_json_new(side, {
                    "shot_id": sid,
                    "kind": "still",
                    "take": num,
                    "image": rel(d, img),
                    "model": p["key"],
                    "job": p["job"],
                    "engine": os.path.basename(engine),
                    "weights_repo": entry["repo"],
                    "prompt": built["prompt"],
                    "prompt_style": built["style"],
                    "negative_prompt": built["negative"],
                    "warnings": built["warnings"],
                    "seed": seed,
                    "size": [gw, gh],
                    "steps": a.steps or entry["steps"],
                    "guidance": entry["guidance"],
                    "quantize": quant,
                    "compute_precision": precision if entry.get("precision") else None,
                    "loras": [{"path": lp, "scale": ls} for lp, ls in loras],
                    "refs": [{"path": r, "role": role, "sha256": sha256(os.path.join(d, r))} for r, role in p["refs"]],
                    "seconds": round(secs / n, 1),
                    "peak_gb": peak,
                    "ai_generated": True,
                    "draft": True,
                    "mflux_pin": MFLUX_PIN,
                    "created": now(),
                })
                paths.append(rel(d, img))
                kv("take", rel(d, img) + f" seed={seed}")
        finally:
            shutil.rmtree(stage, ignore_errors=True)

        def apply(s, paths=paths, p=p):
            v = s.setdefault("visual", {})
            v["prompt"] = p["built"]["prompt"]
            v["model"] = p["key"]
            st = s.setdefault("status", {})
            takes = st.setdefault("takes", {})
            takes["still"] = list(takes.get("still") or []) + paths
            if st.get("stage") in (None, "planned", "failed"):
                st["stage"] = "still"

        update_shot(d, sid, apply)
        kv("shot", f"{sid} takes={len(paths)} model={p['key']} job={p['job']}")
        if ffmpeg:
            try:
                c = contact_sheet(d, folder, sid, p["size"], ffmpeg)
                if c:
                    kv("contact", rel(d, c))
            except Fail as e:
                note(f"warning: {sid}: contact sheet skipped: {e}")
        elif not a.no_contact:
            note(f"warning: {sid}: contact sheet skipped, ffmpeg not found")
    kv("shots", rel(d, os.path.join(d, "shots.json")))
    return 0


# ---------- finish ----------

def grade_filters(d, look, stage):
    g = (look or {}).get("grade") or {}
    out = []
    lut = g.get("lut")
    if lut:
        src = safe_rel(d, lut, "grade.lut")
        if not os.path.isfile(src):
            raise Fail(f"grade LUT not found: {lut}", 1)
        ext = os.path.splitext(src)[1] or ".cube"
        shutil.copyfile(src, os.path.join(stage, "look" + ext))
        out.append(f"lut3d=file=look{ext}")
    out.append("curves=master='0/0.03 0.25/0.23 0.75/0.77 1/0.97'")
    try:
        grain = float(g.get("grain") or 0)
    except (TypeError, ValueError):
        grain = 0.0
    grain = min(max(grain, 0.0), 1.0)
    if grain > 0:
        s = max(1, int(round(grain * 100)))
        out += ["format=yuv444p", f"noise=c0s={s}:c0f=u", "format=rgb24"]
    return out, {"lut": lut, "grain": grain, "curve": "soft film S"}


def final_numbers(folder):
    used = [int(m.group(1)) for name in os.listdir(folder) if (m := re.fullmatch(r"final-(\d+)\.(png|json)", name))]
    return max(used, default=0) + 1


def finish_one(d, shots, look, sid, take_rel, a, table, up):
    take = safe_rel(d, take_rel, "take")
    if re.fullmatch(r"takes/[^/]+/final-\d+\.png", take_rel):
        raise Fail(f"{sid}: {take_rel} is already finished. Pass --take N to finish another take", 2)
    m = re.fullmatch(r"takes/([^/]+)/still-(\d+)\.png", take_rel)
    if not m or m.group(1) != sid:
        raise Fail(f"{sid}: {take_rel} is not a still take of this shot (takes/{sid}/still-<n>.png)", 2)
    side_path = take[:-4] + ".json"
    if not os.path.isfile(take):
        raise Fail(f"take not found: {take_rel}", 1)
    side = read_json(side_path, "take sidecar")
    seed = side.get("seed")
    key = side.get("model")
    pw, ph = tuple(shots.get("size") or [1080, 1920])
    ffmpeg = need_ffmpeg(f"the still must be scaled to {pw}x{ph}")
    wait = lock_timeout(a.lock_timeout)
    folder = os.path.dirname(take)
    stage = tempfile.mkdtemp(prefix="keyframes-finish-")
    method = []
    peak = None
    t0 = time.time()
    try:
        src = take
        steps = side.get("steps")
        quant = side.get("quantize")
        if a.rerender:
            if key not in table:
                raise Fail(f"{sid}: the take was made with {key}, which is not in the model table", 1)
            entry = table[key]
            refs = [safe_rel(d, r["path"], "reference") for r in side.get("refs") or []]
            for r in refs:
                if not os.path.isfile(r):
                    raise Fail(f"reference not found: {r}", 1)
            engine = find_engine(entry["edit_bin"] if refs else entry["bin"])
            gw, gh = side.get("size") or list(gen_size(entry, shots.get("aspect") or "9:16", (pw, ph)))
            steps = a.steps or side.get("steps") or entry["steps"]
            quant = entry["final_quantize"] if a.quantize is None else (a.quantize or None)
            loras = [(x["path"], x["scale"]) for x in side.get("loras") or []]
            out_png = os.path.join(stage, "rerender.png")
            cmd = build_cmd(entry, engine, side["prompt"], gw, gh, [seed], out_png, refs=refs, steps=steps,
                            guidance=side.get("guidance"), quantize=quant, precision=side.get("compute_precision"),
                            low_ram=a.low_ram, vae_tiling=a.vae_tiling, loras=loras, negative=side.get("negative_prompt"))
            note(f"{sid}: re-rendering take {m.group(2)} with seed {seed}")
            out, _s = run_heavy(cmd, a.timeout or 1800, wait)
            peak = peak_gb(out)
            if not os.path.isfile(out_png):
                raise Fail("engine finished but wrote no image", 1)
            src = out_png
            method.append("rerender")
        if a.upscale:
            engine = find_engine(up["bin"])
            out_png = os.path.join(stage, "upscaled.png")
            cmd = [engine, "--model", up["model"], "--image-path", src, "--resolution", str(min(pw, ph)),
                   "--seed", str(seed if seed is not None else 42), "--softness", str(a.softness if a.softness is not None else up["softness"])]
            if up.get("quantize"):
                cmd += ["--quantize", str(up["quantize"])]
            if a.low_ram:
                cmd += ["--low-ram"]
            cmd += ["--output", out_png]
            note(f"{sid}: upscaling with SeedVR2 to a short edge of {min(pw, ph)}")
            out, _s = run_heavy(cmd, a.timeout or 1800, wait)
            peak = max(filter(None, [peak, peak_gb(out)]), default=None)
            if not os.path.isfile(out_png):
                raise Fail("SeedVR2 wrote no image", 1)
            src = out_png
            method.append("upscale")
        if not method:
            method.append("scale")
        vf = [f"scale={pw}:{ph}:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd+full_chroma_int", f"crop={pw}:{ph}"]
        grade = None
        if a.grade:
            extra, grade = grade_filters(d, look, stage)
            vf += extra
        final_tmp = os.path.join(stage, "final.png")
        run([ffmpeg, "-loglevel", "error", "-i", src, "-vf", ",".join(vf), "-frames:v", "1", final_tmp], cwd=stage)
        if not os.path.isfile(final_tmp):
            raise Fail("ffmpeg wrote no image", 1)
        k = final_numbers(folder)
        final = os.path.join(folder, f"final-{k}.png")
        place_new(final_tmp, final)
        write_json_new(os.path.join(folder, f"final-{k}.json"), {
            "shot_id": sid,
            "kind": "still",
            "image": rel(d, final),
            "from_take": take_rel,
            "method": "+".join(method),
            "model": key,
            "prompt": side.get("prompt"),
            "seed": seed,
            "size": [pw, ph],
            "source_size": side.get("size"),
            "steps": steps,
            "quantize": quant,
            "upscale": {"model": up["model"], "repo": up["repo"]} if a.upscale else None,
            "grade": grade,
            "seconds": round(time.time() - t0, 1),
            "peak_gb": peak,
            "ai_generated": True,
            "mflux_pin": MFLUX_PIN,
            "created": now(),
        })
    finally:
        shutil.rmtree(stage, ignore_errors=True)

    final_rel = rel(d, final)

    def apply(s):
        v = s.setdefault("visual", {})
        v["seed"] = seed
        if key:
            v["model"] = key
        if side.get("prompt"):
            v["prompt"] = side["prompt"]
        st = s.setdefault("status", {})
        st["still"] = final_rel
        if st.get("stage") in (None, "planned", "failed"):
            st["stage"] = "still"

    update_shot(d, sid, apply)
    kv("still", f"{final_rel} shot={sid} take={take_rel} seed={seed} method={'+'.join(method)}")
    return final_rel


def cmd_finish(a):
    d = project_dir(a.project)
    table, _jobs, up, _o = load_table()
    shots, look, _brief = load_project(d)
    if a.all == bool(a.shot):
        raise Fail("pass --shot ID (with --take N or a chosen take) or --all", 2)
    if a.shot:
        shot = find_shot(shots, a.shot)
        if a.take is not None:
            take_rel = f"takes/{a.shot}/still-{a.take}.png"
        else:
            take_rel = (shot.get("status") or {}).get("still")
            if not take_rel:
                raise Fail(f"{a.shot}: no chosen take. Pass --take N, or let shot-judge set status.still", 2)
        finish_one(d, shots, look, a.shot, take_rel, a, table, up)
        return 0
    done = 0
    for shot in shots["shots"]:
        if not needs_still(shot):
            continue
        sid = shot["id"]
        chosen = (shot.get("status") or {}).get("still")
        if not chosen:
            kv("skip", f"{sid} no chosen take (run shot-judge or finish --shot {sid} --take N)")
            continue
        if re.fullmatch(r"takes/[^/]+/final-\d+\.png", chosen):
            kv("skip", f"{sid} already finished: {chosen}")
            continue
        finish_one(d, shots, look, sid, chosen, a, table, up)
        done += 1
    kv("finished", done)
    return 0 if done else 1


# ---------- prompt preview ----------

def cmd_prompt(a):
    table, jobs, _up, _o = load_table()
    if a.project:
        if not a.shot:
            raise Fail("--project needs --shot", 2)
        d = project_dir(a.project)
        shots, look, _brief = load_project(d)
        shot = find_shot(shots, a.shot)
        p = plan_shot(d, shots, look, shot, a, table, jobs)
        key, built, job = p["key"], p["built"], p["job"]
    else:
        job = a.job or "people"
        if job not in jobs:
            raise Fail(f"unknown --job '{job}': use one of {', '.join(sorted(jobs))}", 2)
        key = a.model or jobs[job]
        if key not in table:
            raise Fail(f"unknown --model '{key}': use one of {', '.join(sorted(table))}", 2)
        look = read_json(os.path.expanduser(a.look), "look") if a.look else {}
        if not (a.subject or a.action):
            raise Fail("give at least --subject (or --project and --shot)", 2)
        fields = {
            "subject": a.subject or "", "action": a.action or "", "place": a.place or "",
            "light": a.light if a.light is not None else look_light(look),
            "camera": a.camera if a.camera is not None else ((look.get("camera") or {}).get("line") or ""),
            "style": a.style if a.style is not None else (look.get("style_text") or ""),
            "position": a.position, "text_zone": a.text_zone, "shot_size": a.shot_size, "aspect": a.aspect,
            "clutter": a.clutter or "", "skin": a.skin, "person": None,
            "refs": [(r[0], r[1]) for r in a.ref or []], "negative": a.negative,
        }
        built = build_prompt(fields, table[key], look, strict=a.strict)
    if a.json:
        print(json.dumps({"model": key, "job": job, **built}, ensure_ascii=False, indent=2))
        return 0
    kv("model", key)
    kv("job", job)
    kv("style", built["style"])
    kv("words", built["words"])
    for w in built["warnings"]:
        kv("warning", w)
    kv("prompt", built["prompt"])
    return 0


# ---------- doctor and models ----------

def free_memory_gb():
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            info = dict(line.split(":", 1) for line in f if ":" in line)
        total = int(info["MemTotal"].split()[0]) / 1e6 * 1.024
        avail = int(info["MemAvailable"].split()[0]) / 1e6 * 1.024
        return round(avail, 1), round(total, 1)
    except (OSError, KeyError, ValueError):
        pass
    try:
        total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=10).stdout.strip()) / 1e9
        vm = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=10).stdout
        page = int(re.search(r"page size of (\d+)", vm).group(1))
        pages = 0
        for k in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"):
            mm = re.search(k + r":\s+(\d+)", vm)
            if mm:
                pages += int(mm.group(1))
        return round(pages * page / 1e9, 1), round(total, 1)
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None, None


def hf_cache():
    if os.environ.get("HF_HUB_CACHE"):
        return os.path.expanduser(os.environ["HF_HUB_CACHE"])
    if os.environ.get("HF_HOME"):
        return os.path.join(os.path.expanduser(os.environ["HF_HOME"]), "hub")
    return os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub")


WEIGHT_EXT = (".safetensors", ".gguf", ".bin", ".pth", ".npz")


def weights_cached(repo):
    """True when a snapshot holds a weight file. A refused gated download still leaves README.md there."""
    snap = os.path.join(hf_cache(), "models--" + repo.replace("/", "--"), "snapshots")
    for root, _dirs, files in os.walk(snap):
        if any(f.endswith(WEIGHT_EXT) for f in files):
            return True
    return False


def flags_for(entry, edit):
    f = ["--model", "--prompt", "--width", "--height", "--seed", "--steps", "--output", "--quantize", "--low-ram", "--vae-tiling"]
    if edit:
        f.append("--image-paths")
    if entry.get("lora"):
        f.append("--lora")
    if entry.get("precision"):
        f.append("--compute-precision")
    if entry.get("negative"):
        f.append("--negative-prompt")
    return f


def cmd_doctor(a):
    table, jobs, up, override = load_table()
    rep = {"mflux_bin_dir": bin_dir(), "mflux_pin": MFLUX_PIN, "mflux_version": None, "mflux_version_ok": None,
           "override": override, "lock": lock_path(), "lock_held": os.path.isdir(lock_path()), "bins": {},
           "flags": {}, "weights": {}, "ffmpeg": None, "free_gb": None, "total_gb": None, "hf_cache": hf_cache(),
           "jobs": dict(jobs), "warnings": []}
    bins = {"mflux-capabilities", "mflux-train", up["bin"]}
    for e in table.values():
        bins.add(e["bin"])
        if e.get("edit_bin"):
            bins.add(e["edit_bin"])
    for b in sorted(bins):
        p = engine_path(b)
        rep["bins"][b] = os.path.isfile(p) and os.access(p, os.X_OK)
    caps = None
    if rep["bins"].get("mflux-capabilities"):
        try:
            r = subprocess.run([engine_path("mflux-capabilities"), "--format", "json"], capture_output=True, text=True, timeout=300)
            caps = json.loads(r.stdout) if r.returncode == 0 else None
        except (OSError, ValueError, subprocess.SubprocessError):
            caps = None
    if caps:
        rep["mflux_version"] = caps.get("mflux_version")
        rep["mflux_version_ok"] = rep["mflux_version"] == MFLUX_PIN
        if not rep["mflux_version_ok"]:
            rep["warnings"].append(f"mflux {rep['mflux_version']} is installed, keyframes is pinned to {MFLUX_PIN}: "
                                   f"uv tool install mflux=={MFLUX_PIN}, or check the flags below")
        by_cmd = {c.get("command"): c for c in caps.get("commands") or []}
        for key, e in table.items():
            for b, edit in ((e["bin"], False), (e.get("edit_bin"), True)):
                if not b or b in rep["flags"]:
                    continue
                c = by_cmd.get(b)
                if not c:
                    rep["flags"][b] = "missing-command"
                    continue
                if c.get("coverage") != "full":
                    rep["flags"][b] = "unknown"
                    continue
                opts = {}
                for o in c.get("options") or []:
                    opts[o.get("flag")] = o.get("status")
                    for al in o.get("aliases") or []:
                        opts[al] = o.get("status")
                missing = [f for f in flags_for(e, edit) if f not in opts]
                off = [f for f in flags_for(e, edit) if opts.get(f) in ("ignored", "rejected")]
                rep["flags"][b] = "ok" if not missing and not off else \
                    ";".join(x for x in (("missing:" + ",".join(missing)) if missing else "", ("ignored:" + ",".join(off)) if off else "") if x)
    elif any(rep["bins"].values()):
        rep["warnings"].append("mflux-capabilities did not answer: version and flags unchecked")
    for e in table.values():
        rep["weights"][e["repo"]] = weights_cached(e["repo"])
    rep["weights"][up["repo"]] = weights_cached(up["repo"])
    try:
        rep["ffmpeg"] = find_ffmpeg()
    except Fail:
        rep["ffmpeg"] = None
    rep["free_gb"], rep["total_gb"] = free_memory_gb()
    missing_jobs = sorted({jobs[j] for j in jobs if not rep["bins"].get(table[jobs[j]]["bin"])})
    for w in rep["warnings"]:
        note("warning: " + w)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        kv("mflux_bin_dir", rep["mflux_bin_dir"])
        kv("mflux_pin", MFLUX_PIN)
        kv("mflux_version", rep["mflux_version"] or "unknown")
        kv("mflux_version_ok", "unknown" if rep["mflux_version_ok"] is None else rep["mflux_version_ok"])
        for b, ok in rep["bins"].items():
            kv(f"bin.{b}", "found" if ok else "missing")
        for b, s in rep["flags"].items():
            kv(f"flags.{b}", s)
        for repo, ok in rep["weights"].items():
            kv(f"weights.{repo}", "cached" if ok else "missing")
        kv("hf_cache", rep["hf_cache"])
        kv("ffmpeg", rep["ffmpeg"] or "missing")
        kv("free_gb", rep["free_gb"] if rep["free_gb"] is not None else "unknown")
        kv("total_gb", rep["total_gb"] if rep["total_gb"] is not None else "unknown")
        kv("lock", "held" if rep["lock_held"] else "free")
        kv("override", rep["override"] or "none")
        for j in sorted(jobs):
            kv(f"job.{j}", jobs[j])
    return 4 if missing_jobs else 0


def cmd_models(a):
    table, jobs, up, override = load_table()
    if a.json:
        print(json.dumps({"models": table, "jobs": jobs, "upscale": up, "override": override}, ensure_ascii=False, indent=2))
        return 0
    for key, e in table.items():
        sizes = ",".join(f"{k}:{v[0]}x{v[1]}" for k, v in e["sizes"].items())
        log(f"model={key} bin={e['bin']} edit_bin={e.get('edit_bin') or '-'} repo={e['repo']} steps={e['steps']} "
            f"guidance={e['guidance']} quantize={e['quantize']} final_quantize={e['final_quantize']} "
            f"style={e['prompt_style']} negative={'yes' if e['negative'] else 'no'} max_refs={e['max_refs']} sizes={sizes}")
    for j in sorted(jobs):
        log(f"job={j} model={jobs[j]}")
    log(f"upscale={up['model']} bin={up['bin']}")
    kv("override", override or "none")
    return 0


# ---------- LoRA training ----------

ZIMAGE_TARGETS = [
    "layers.{block}.attention.to_q", "layers.{block}.attention.to_k", "layers.{block}.attention.to_v",
    "layers.{block}.attention.to_out.0", "layers.{block}.feed_forward.w1", "layers.{block}.feed_forward.w2",
    "layers.{block}.feed_forward.w3",
]
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


def lora_targets(model, rank, targets_file):
    if targets_file:
        t = read_json(os.path.expanduser(targets_file), "LoRA targets")
        t = t.get("targets") if isinstance(t, dict) else t
        if not isinstance(t, list) or not t:
            raise Fail("--targets must hold a list of lora_layers targets", 2)
        return [dict(x, rank=rank) for x in t]
    if model != "z-image-turbo":
        raise Fail(f"no built-in LoRA targets for {model}: pass --targets FILE (the lora_layers.targets list)", 2)
    # From mflux v.0.25.0 src/mflux/models/common/training/_example/train.json
    t = [{"module_path": m, "blocks": {"start": 0, "end": 30}, "rank": rank} for m in ZIMAGE_TARGETS]
    t += [{"module_path": "cap_embedder.1", "rank": rank}, {"module_path": "all_final_layer.2-1.linear", "rank": rank}]
    return t


def cmd_train_lora(a):
    d = project_dir(a.project)
    table, _jobs, _up, _o = load_table()
    char = a.character
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", char or ""):
        raise Fail(f"bad --character '{char}'", 2)
    name = a.name or char
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name):
        raise Fail(f"bad --name '{name}'", 2)
    if a.model not in table or not table[a.model].get("train"):
        ok = ", ".join(k for k, e in table.items() if e.get("train"))
        raise Fail(f"mflux-train does not train {a.model} in this table. Use: {ok}", 2)
    entry = table[a.model]
    src_dir = os.path.abspath(os.path.expanduser(a.images)) if a.images else os.path.join(d, "sheets", char)
    images = []
    if os.path.isdir(src_dir):
        images = sorted(os.path.join(src_dir, f) for f in os.listdir(src_dir) if f.lower().endswith(IMAGE_EXT))
    sheet = os.path.join(d, "sheets", f"{char}.png")
    if not a.images and os.path.isfile(sheet):
        images.insert(0, sheet)
    if len(images) < 4:
        raise Fail(f"{len(images)} images for {char}: a LoRA needs at least 4 (10 to 25 is better). "
                   f"Put them in sheets/{char}/ or pass --images DIR", 2)
    if len(images) < 10:
        note(f"warning: {len(images)} images; 10 to 25 varied photos hold a face better")
    trigger = a.trigger or f"{char}_person"
    base = os.path.join(d, "lora", name)
    os.makedirs(base, exist_ok=True)
    runs = [int(m.group(1)) for f in os.listdir(base) if (m := re.fullmatch(r"run-(\d+)", f))]
    rn = max(runs, default=0) + 1
    run_dir = os.path.join(base, f"run-{rn}")
    data_dir = os.path.join(run_dir, "data")
    os.makedirs(data_dir)
    for i, img in enumerate(images, 1):
        ext = os.path.splitext(img)[1].lower()
        dst = os.path.join(data_dir, f"{i:03d}{ext}")
        shutil.copyfile(img, dst)
        cap_src = os.path.splitext(img)[0] + ".txt"
        cap = ""
        if os.path.isfile(cap_src):
            with open(cap_src, encoding="utf-8") as f:
                cap = f.read().strip()
        if not cap:
            cap = a.caption or "a photo of the person"
        if trigger not in cap:
            cap = f"{trigger}, {cap}"
        with open(os.path.join(data_dir, f"{i:03d}.txt"), "w", encoding="utf-8") as f:
            f.write(cap + "\n")
    preview = a.preview_prompt or f"{trigger}, sitting at a desk by a window, soft side light, 35mm photo"
    with open(os.path.join(data_dir, "preview.txt"), "w", encoding="utf-8") as f:
        f.write(preview + "\n")
    pw, ph = entry["sizes"].get("9:16", [864, 1536])
    config = {
        "model": entry["mflux_model"],
        "data": data_dir,
        "seed": 4,
        "steps": entry["steps"],
        "guidance": 0.0,
        "quantize": a.quantize if a.quantize is not None else None,
        "max_resolution": 1024,
        "low_ram": bool(a.low_ram),
        "training_loop": {"num_epochs": a.epochs, "batch_size": 1, "timestep_low": max(1, entry["steps"] // 2), "timestep_high": entry["steps"]},
        "optimizer": {"name": "AdamW", "learning_rate": a.learning_rate},
        "checkpoint": {"save_frequency": a.save_every, "output_path": os.path.join(run_dir, "training")},
        "monitoring": {"preview_width": pw, "preview_height": ph, "plot_frequency": a.save_every, "generate_image_frequency": a.save_every},
        "lora_layers": {"targets": lora_targets(a.model, a.rank, a.targets)},
    }
    cfg = os.path.join(run_dir, "train.json")
    write_json_new(cfg, config)
    kv("config", rel(d, cfg))
    kv("images", len(images))
    kv("trigger", trigger)
    engine = find_engine("mflux-train")
    if a.dry_run:
        run([engine, "--config", cfg, "--dry-run"], timeout=600)
        kv("dry_run", "ok")
        return 0
    note(f"training a LoRA for {char} on {len(images)} images, {a.epochs} epochs; this takes hours")
    out, secs = run_heavy([engine, "--config", cfg], a.timeout, lock_timeout(a.lock_timeout))
    ck_dir = os.path.join(run_dir, "training", "checkpoints")
    zips = sorted(f for f in os.listdir(ck_dir) if f.endswith("_checkpoint.zip")) if os.path.isdir(ck_dir) else []
    if not zips:
        raise Fail("mflux-train finished but wrote no checkpoint", 1)
    last = os.path.join(ck_dir, zips[-1])
    lora_path = os.path.join(base, f"{name}-{rn}.safetensors")
    with zipfile.ZipFile(last) as z:
        members = [m for m in z.namelist() if m.endswith("_adapter.safetensors")]
        if not members:
            raise Fail(f"no adapter in {zips[-1]}", 1)
        tmp = os.path.join(run_dir, ".adapter.tmp")
        with z.open(members[-1]) as src, open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst)
    place_new(tmp, lora_path)
    write_json_new(lora_path[: -len(".safetensors")] + ".json", {
        "character": char, "trigger": trigger, "model": a.model, "images": len(images), "rank": a.rank,
        "epochs": a.epochs, "save_every": a.save_every, "learning_rate": a.learning_rate,
        "checkpoint": rel(d, last), "config": rel(d, cfg), "seconds": round(secs, 1), "peak_gb": peak_gb(out),
        "created": now(),
    })
    kv("lora", rel(d, lora_path))
    kv("checkpoints", len(zips))
    return 0


# ---------- single-image commands (still, same-face, edit) ----------

def parse_size(spec):
    """Returns (gen_w, gen_h, final_w, final_h). final equals gen for a custom size or when native."""
    s = (spec or "reel").lower()
    if s in SIZES:
        return SIZES[s]
    m = re.fullmatch(r"(\d{3,5})x(\d{3,5})", s)
    if not m:
        raise Fail(f"bad --size '{spec}': use reel, square, portrait, landscape or WIDTHxHEIGHT", 2)
    w, h = int(m.group(1)), int(m.group(2))
    if w < 64 or h < 64:
        raise Fail(f"bad --size '{spec}': each side must be at least 64", 2)
    gw, gh = max(256, int(w / 16 + 0.5) * 16), max(256, int(h / 16 + 0.5) * 16)
    return gw, gh, w, h


def check_license(m, allow_nc):
    if m.get("commercial") is None:
        log(f"weights: {m['repo']}  license not checked (owner's choice)  ({m.get('card') or ''})")
        return
    state = "commercial use allowed" if m["commercial"] else "NOT for commercial use"
    log(f"weights: {m['repo']}  license {m['license']}  {state}  ({m['card']})")
    if not m["commercial"] and not allow_nc:
        raise Fail(
            f"refused: {m['repo']} is licensed {m['license']}, which bars commercial use.\n"
            "Pick a commercial weight, or pass --noncommercial-ok for work that is never sold or posted for a business.",
            3,
        )


def read_style(path):
    """Brand style file to prompt text. Uses the first section whose heading names image, visual, photo or style; else the whole file."""
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise Fail(f"cannot read --style-file: {e}", 1)
    sections = re.split(r"(?m)^#{1,6}\s+", text)
    heads = re.findall(r"(?m)^#{1,6}\s+(.*)$", text)
    pick = None
    for head, body in zip(heads, sections[1:]):
        if re.search(r"image|visual|photo|style|look", head, re.I):
            pick = body.split("\n", 1)[1] if "\n" in body else ""
            break
    if pick is None:
        pick = text
    pick = re.sub(r"(?m)^\s*(#+|[-*]|\d+\.)\s*", "", pick)
    pick = re.sub(r"\s+", " ", pick).strip()
    return pick[:STYLE_CAP]


def read_prompt(a):
    if a.prompt_file:
        try:
            with open(os.path.expanduser(a.prompt_file), encoding="utf-8") as f:
                p = f.read().strip()
        except OSError as e:
            raise Fail(f"cannot read --prompt-file: {e}", 1)
    else:
        p = (a.prompt or "").strip()
    if not p:
        raise Fail("a prompt is required: --prompt or --prompt-file", 2)
    if p == "-":
        raise Fail("a prompt of '-' is not allowed (the engine would read stdin)", 2)
    return p


def part(value, what):
    """One path component: letters, digits, dot, dash, underscore. No separators, no '..'."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value or "") or ".." in value:
        raise Fail(f"bad {what} '{value}': use letters, digits, dot, dash or underscore (use --out-dir for a folder)", 2)
    return value


def out_dir(a):
    if a.out_dir:
        return os.path.expanduser(a.out_dir)
    if a.owner:
        return os.path.join(kaito_home(), "owners", part(a.owner, "--owner"), "studio", part(a.job, "--job"))
    return os.path.join(os.getcwd(), "keyframes-out")


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return "-".join(s.split("-")[:6]) or "frame"


def to_final(native, final, fw, fh, ffmpeg):
    """Scale to cover fw x fh, then crop the overflow, in one ffmpeg call."""
    vf = f"scale={fw}:{fh}:force_original_aspect_ratio=increase:flags=lanczos,crop={fw}:{fh}"
    run([ffmpeg, "-y", "-loglevel", "error", "-i", native, "-vf", vf, "-frames:v", "1", final])


def generate(a, kind):
    table, jobs, _up, _o = load_table()
    key = a.model
    if not key and getattr(a, "use_job", None):
        if a.use_job not in jobs:
            raise Fail(f"unknown --use-job '{a.use_job}': use one of {', '.join(sorted(jobs))}", 2)
        key = jobs[a.use_job]
    key = key or DEFAULT_MODEL[kind]
    if key not in table or kind not in table[key]["kinds"]:
        ok = ", ".join(k for k, v in table.items() if kind in v["kinds"])
        raise Fail(f"model '{key}' is not pinned for {kind}. Pinned: {ok}", 2)
    m = table[key]
    gw, gh, fw, fh = parse_size(a.size)
    check_license(m, a.noncommercial_ok)
    user_prompt = read_prompt(a)
    style = read_style(a.style_file) if a.style_file else ""
    refs, roles = [], []
    if kind == "same-face":
        refs = [os.path.abspath(os.path.expanduser(r)) for r in a.ref]
        roles = list(a.ref_role or [])
        if roles and len(roles) != len(refs):
            raise Fail(f"{len(refs)} --ref files but {len(roles)} --ref-role labels: give one role per file", 2)
    elif kind == "edit":
        refs = [os.path.abspath(os.path.expanduser(r[0])) for r in a.ref]
        roles = [r[1] for r in a.ref]
    for r in refs:
        if not os.path.isfile(r):
            raise Fail(f"reference not found: {r}", 4)
    if refs and m.get("max_refs") and len(refs) > m["max_refs"]:
        raise Fail(f"{len(refs)} references, {m['name']} takes at most {m['max_refs']}", 2)
    parts = []
    if kind == "same-face" and not a.no_prefix:
        parts.append("The same person as in the reference image.")
    parts.append(user_prompt)
    if roles:
        parts.append(" ".join(sentence(f"image {i} is {role}") for i, role in enumerate(roles, 1)))
    if style:
        parts.append(style)
    prompt = " ".join(parts)

    engine = find_engine(m["edit_bin"] if kind in ("same-face", "edit") else m["bin"])
    native_only = a.native or (fw, fh) == (gw, gh)
    ffmpeg = None
    if not native_only:
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            raise Fail(
                f"ffmpeg not found: {gw}x{gh} must be scaled to {fw}x{fh}.\n"
                "Install ffmpeg (brew install ffmpeg), set FFMPEG_BIN, or pass --native to keep the model size.",
                4,
            )
    loras = lora_args(a)
    if loras and not m.get("lora"):
        raise Fail(f"{m['name']} takes no LoRA in this table", 2)

    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1, 2**31)
    d = out_dir(a)
    name = part(a.name, "--name") if a.name else f"{slug(user_prompt)}-{seed}"
    final_path = os.path.join(d, f"{name}.png")
    native_path = final_path if native_only else os.path.join(d, f"{name}.native.png")
    side_path = os.path.join(d, f"{name}.json")
    for p in (final_path, native_path, side_path):
        if os.path.exists(p) and not a.overwrite:
            raise Fail(f"exists: {p} (pass --overwrite or --name)", 1)
    os.makedirs(d, exist_ok=True)

    # The engine writes into a fresh staging folder, so it never meets an existing file
    # (mflux renames its output then) and a failed run leaves nothing half done.
    stage = tempfile.mkdtemp(prefix="keyframes-")
    try:
        stage_native = os.path.join(stage, "native.png")
        steps = a.steps
        if not steps and kind in ("same-face", "edit"):
            steps = m["steps"]
        cmd = build_cmd(m, engine, prompt, gw, gh, [seed], stage_native, refs=refs, steps=steps,
                        quantize=a.quantize, precision=a.compute_precision, low_ram=a.low_ram,
                        vae_tiling=a.vae_tiling, loras=loras, include_model=kind != "still" or key != "z-image-turbo")
        log(f"generating {gw}x{gh} with {key}, seed {seed}")
        out, gen_s = run_heavy(cmd, 1790, lock_timeout(a.lock_timeout))
        if not os.path.isfile(stage_native):
            raise Fail("engine finished but wrote no image", 1)
        stage_final = stage_native
        if not native_only:
            stage_final = os.path.join(stage, "final.png")
            to_final(stage_native, stage_final, fw, fh, ffmpeg)
            if not os.path.isfile(stage_final):
                raise Fail("ffmpeg wrote no image", 1)
        shutil.move(stage_native, native_path)
        if not native_only:
            shutil.move(stage_final, final_path)
    finally:
        shutil.rmtree(stage, ignore_errors=True)

    side = {
        "image": os.path.basename(final_path),
        "native_image": os.path.basename(native_path),
        "kind": kind,
        "prompt": prompt,
        "user_prompt": user_prompt,
        "style_file": os.path.abspath(os.path.expanduser(a.style_file)) if a.style_file else None,
        "seed": seed,
        "model": key,
        "weights_repo": m["repo"],
        "weight_license": m["license"],
        "commercial": m["commercial"],
        "noncommercial_ok_flag": bool(a.noncommercial_ok),
        "generated_size": [gw, gh],
        "final_size": [fw, fh] if not native_only else [gw, gh],
        "refs": [{"path": r, "sha256": sha256(r), **({"role": roles[i]} if roles else {})} for i, r in enumerate(refs)],
        "quantize": a.quantize,
        "loras": [{"path": p, "scale": s} for p, s in loras],
        "engine": os.path.basename(engine),
        "seconds": round(gen_s, 1),
        "peak_gb": peak_gb(out),
        "ai_generated": True,
        "created": now(),
    }
    with open(side_path, "w", encoding="utf-8") as f:
        json.dump(side, f, indent=2, ensure_ascii=False)
        f.write("\n")
    log(f"image={final_path}")
    log(f"sidecar={side_path}")
    log(f"seed={seed} seconds={side['seconds']}")
    return 0


SCORER = r"""
import json, sys
import face_recognition as fr
import numpy as np
args = sys.argv[1:]
i = args.index("--candidate")
refs, cand = args[:i], args[i + 1]
def enc(p):
    img = fr.load_image_file(p)
    boxes = fr.face_locations(img, number_of_times_to_upsample=1, model="hog")
    if not boxes:
        return None
    big = max(boxes, key=lambda b: (b[2] - b[0]) * (b[1] - b[3]))
    return fr.face_encodings(img, [big], num_jitters=3)[0]
R = [(p, enc(p)) for p in refs]
used = [(p, e) for p, e in R if e is not None]
out = {"refs_used": [p for p, _ in used], "refs_noface": [p for p, e in R if e is None]}
c = enc(cand)
if c is None or not used:
    out["noface"] = True
else:
    d = np.linalg.norm(np.array([e for _, e in used]) - c, axis=1)
    out["mean"] = float(d.mean())
    out["min"] = float(d.min())
print(json.dumps(out))
"""


def score(a):
    py = os.path.expanduser(os.environ.get("LIKENESS_PYTHON") or "python3")
    how = (
        "Likeness scoring needs a python with dlib and face_recognition. Set LIKENESS_PYTHON to it.\n"
        "To make one (this script never installs it):\n"
        "  uv venv ~/.venvs/likeness\n"
        "  uv pip install --python ~/.venvs/likeness/bin/python dlib-bin face_recognition_models 'setuptools<81' pillow numpy\n"
        "  uv pip install --python ~/.venvs/likeness/bin/python --no-deps face_recognition\n"
        "  export LIKENESS_PYTHON=~/.venvs/likeness/bin/python"
    )
    if not shutil.which(py) and not os.path.isfile(py):
        raise Fail(f"python not found: {py}\n{how}", 4)
    try:
        probe = subprocess.run([py, "-I", "-c", "import dlib, face_recognition, numpy; print('keyframes-likeness-ok')"], capture_output=True, text=True)
    except OSError as e:
        raise Fail(f"cannot run {py}: {e}\n{how}", 4)
    if probe.returncode != 0 or "keyframes-likeness-ok" not in probe.stdout:
        raise Fail(f"dlib is not importable in {py}\n{how}", 4)
    refs = [os.path.abspath(os.path.expanduser(r)) for r in a.ref]
    cand = os.path.abspath(os.path.expanduser(a.candidate))
    for p in refs + [cand]:
        if not os.path.isfile(p):
            raise Fail(f"image not found: {p}", 4)
    r = subprocess.run([py, "-I", "-c", SCORER, *refs, "--candidate", cand], capture_output=True, text=True)
    if r.returncode != 0:
        raise Fail("scoring failed\n" + "\n".join(r.stderr.strip().splitlines()[-8:]), 1)
    try:
        res = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise Fail("scoring printed no JSON", 1)
    if res.get("noface"):
        log(f"{os.path.basename(cand)}\tnoface")
        raise Fail("no face found in the candidate or in any reference", 1)
    mean, mn = res["mean"], res["min"]
    verdict = "same person" if mean < 0.6 else "different person"
    log(f"{os.path.basename(cand)}\tmean {mean:.3f}\tmin {mn:.3f}\t{verdict}")
    log("distance: lower is closer, under 0.60 is the same-person line, 0.30 or less is a strong match. Check by eye as well.")
    return 0


def licenses(_a):
    table, _j, _u, _o = load_table()
    for k, m in table.items():
        c = "unchecked" if m["commercial"] is None else ("yes" if m["commercial"] else "no")
        log(f"{k}\t{m['repo']}\t{m['license']}\tcommercial={c}\t{','.join(m['kinds'])}\t{m.get('card') or ''}")
    log("apache-2.0 and the FLUX.2 klein 9B licence checked against the Hugging Face model cards on 2026-11-26; the rest are unchecked")
    return 0


# ---------- argument parsing ----------

def engine_flags(p):
    p.add_argument("--quantize", type=int, choices=[0, 3, 4, 5, 6, 8], help="mflux --quantize bits (0 = none)")
    p.add_argument("--compute-precision", choices=["float16", "bfloat16", "float32"], help="mflux --compute-precision (small or no gain on M4 and M5)")
    p.add_argument("--low-ram", action="store_true", help="mflux --low-ram")
    p.add_argument("--vae-tiling", action="store_true", help="mflux --vae-tiling")
    p.add_argument("--lock-timeout", type=float, help=f"seconds to wait for the heavy lock (default KAITO_LOCK_TIMEOUT or {LOCK_TIMEOUT_DEFAULT:g})")


def common(p, kind):
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--style-file", help="brand style file (markdown or text) appended to the prompt")
    p.add_argument("--size", default="reel", help="reel (1080x1920), square, portrait (1080x1350), landscape (1920x1080) or WIDTHxHEIGHT")
    p.add_argument("--native", action="store_true", help="keep the model's own size, no ffmpeg step")
    p.add_argument("--seed", type=int)
    p.add_argument("--steps", type=int)
    p.add_argument("--model")
    p.add_argument("--name")
    p.add_argument("--out-dir")
    p.add_argument("--owner")
    p.add_argument("--job", default="keyframes", help="studio job folder name under the owner")
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--noncommercial-ok", action="store_true", help="allow a weight whose license bars commercial use")
    p.add_argument("--lora", nargs="+", action="append", metavar=("PATH", "SCALE"), help="LoRA file and optional scale; repeatable")
    engine_flags(p)
    if kind == "still":
        p.add_argument("--use-job", help="pick the model by job: people, hero, layout, editorial")
    elif kind == "same-face":
        p.add_argument("--ref", nargs="+", required=True, help="reference photos of the person")
        p.add_argument("--ref-role", action="append", help="what each --ref shows, in the same order; repeat per file")
        p.add_argument("--no-prefix", action="store_true", help="do not add 'The same person as in the reference image.'")
    elif kind == "edit":
        p.add_argument("--ref", nargs=2, action="append", required=True, metavar=("PATH", "ROLE"),
                       help="a reference image and what it is for, e.g. sheets/c1.png \"the woman's face and hair\"; repeatable")


def project_flags(p):
    p.add_argument("--project", required=True, help="the Reel project folder")
    p.add_argument("--timeout", type=float, help="seconds before an engine run is stopped")
    engine_flags(p)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="keyframes.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    common(sub.add_parser("still", help="styled still from a prompt"), "still")
    common(sub.add_parser("same-face", help="same-face still from reference photos"), "same-face")
    common(sub.add_parser("edit", help="still from role-labelled reference images (FLUX 3 Image Klein)"), "edit")
    sp = sub.add_parser("score", help="likeness distance between references and a candidate (dlib)")
    sp.add_argument("--ref", nargs="+", required=True)
    sp.add_argument("--candidate", required=True)
    sub.add_parser("licenses", help="print the weight licenses")

    tp = sub.add_parser("takes", help="draft takes for the shots of a project")
    project_flags(tp)
    tp.add_argument("--shot", action="append", help="shot id; repeatable. Default: every shot that needs a still")
    tp.add_argument("--n", type=int, help="takes per shot (default brief.take_budget.still, else 4)")
    tp.add_argument("--job", help="force a job: people, hero, layout, editorial, edit, same-face, product")
    tp.add_argument("--model", help="force a model key from the table")
    tp.add_argument("--seed", type=int, help="first seed; the others follow it. Default: random")
    tp.add_argument("--steps", type=int)
    tp.add_argument("--lora", nargs="+", action="append", metavar=("PATH", "SCALE"))
    tp.add_argument("--strict", action="store_true", help="refuse (exit 3) instead of stripping banned words")
    tp.add_argument("--allow-missing-refs", action="store_true", help="go on when a character or product sheet is missing")
    tp.add_argument("--no-contact", action="store_true", help="skip the contact sheet")

    fp = sub.add_parser("finish", help="finish the chosen take of a shot at the project size")
    project_flags(fp)
    fp.add_argument("--shot")
    fp.add_argument("--take", type=int)
    fp.add_argument("--all", action="store_true", help="every shot whose status.still is a chosen take")
    fp.add_argument("--rerender", action="store_true", help="render the take again with its seed at final quality")
    fp.add_argument("--upscale", action="store_true", help="SeedVR2 upscale before the final resize")
    fp.add_argument("--softness", type=float, help="SeedVR2 --softness, 0 to 1")
    fp.add_argument("--steps", type=int, help="steps for --rerender")
    fp.add_argument("--grade", action="store_true", help="add look.json grade (tone curve, grain, LUT) after the resize")

    pp = sub.add_parser("prompt", help="build and lint a prompt without generating")
    pp.add_argument("--project")
    pp.add_argument("--shot")
    pp.add_argument("--job")
    pp.add_argument("--model")
    pp.add_argument("--look", help="a look.json for camera, light, style and banned words")
    pp.add_argument("--subject", help="subject and what it is doing")
    pp.add_argument("--action")
    pp.add_argument("--place")
    pp.add_argument("--light")
    pp.add_argument("--camera")
    pp.add_argument("--style")
    pp.add_argument("--position", help="left_third, right_third, center, lower_third, upper_third or text")
    pp.add_argument("--text-zone", help="top, middle, bottom or text")
    pp.add_argument("--shot-size")
    pp.add_argument("--aspect", default="9:16")
    pp.add_argument("--clutter")
    pp.add_argument("--negative")
    pp.add_argument("--skin", dest="skin", action="store_true", default=None)
    pp.add_argument("--no-skin", dest="skin", action="store_false")
    pp.set_defaults(skin=None)
    pp.add_argument("--ref", nargs=2, action="append", metavar=("PATH", "ROLE"))
    pp.add_argument("--allow-missing-refs", action="store_true")
    pp.add_argument("--strict", action="store_true")
    pp.add_argument("--json", action="store_true")

    lp = sub.add_parser("train-lora", help="train a character LoRA with mflux-train")
    lp.add_argument("--project", required=True)
    lp.add_argument("--character", required=True)
    lp.add_argument("--name")
    lp.add_argument("--images", help="folder of photos (default sheets/<character>/ plus sheets/<character>.png)")
    lp.add_argument("--trigger")
    lp.add_argument("--caption", help="caption for photos without a .txt beside them")
    lp.add_argument("--preview-prompt")
    lp.add_argument("--model", default="z-image-turbo")
    lp.add_argument("--targets", help="JSON list of lora_layers targets, for a model without built-in targets")
    lp.add_argument("--rank", type=int, default=16)
    lp.add_argument("--epochs", type=int, default=50)
    lp.add_argument("--save-every", type=int, default=15)
    lp.add_argument("--learning-rate", type=float, default=1e-4)
    lp.add_argument("--quantize", type=int, choices=[3, 4, 5, 6, 8])
    lp.add_argument("--low-ram", action="store_true")
    lp.add_argument("--dry-run", action="store_true", help="write the config and let mflux-train check it")
    lp.add_argument("--timeout", type=float, default=6 * 3600)
    lp.add_argument("--lock-timeout", type=float)

    dp = sub.add_parser("doctor", help="engines, mflux version, flags, memory and cached weights")
    dp.add_argument("--json", action="store_true")
    mp = sub.add_parser("models", help="print the model table and job routes")
    mp.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    try:
        if a.cmd in ("still", "same-face", "edit"):
            return generate(a, a.cmd)
        if a.cmd == "score":
            return score(a)
        if a.cmd == "licenses":
            return licenses(a)
        return {"takes": cmd_takes, "finish": cmd_finish, "prompt": cmd_prompt, "train-lora": cmd_train_lora,
                "doctor": cmd_doctor, "models": cmd_models}[a.cmd](a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
