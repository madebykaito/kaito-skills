#!/usr/bin/env python3
"""Local video on this Mac: clips from approved stills, trim, lip sync, clip sound, upscale, Ken Burns. Python 3 standard library only.

Project flow (the folder layout is video-script/references/contract.md):
  local_video.py doctor   [--json] [--backend NAME]
  local_video.py prompt   --project DIR [--shot s01] [--speed normal] [--energy steady] [--check TEXT]
  local_video.py takes    --project DIR [--shot s01] [--n N] [--backend auto|ltx-mlx|h3|h3-mlx|h3-metal|parallax|kenburns]
  local_video.py trim     --project DIR --shot s01 --take N (--start S [--end E] | --auto)
  local_video.py lipsync  --project DIR --shot s01 [--engine ltx-mlx|musetalk]
  local_video.py sound    --project DIR [--shot s01] [--mmaudio]
  local_video.py upscale  --project DIR [--shot s01] [--model 3b|7b] [--color lab|wavelet]
  local_video.py bench    [--still PATH] [--backends a,b] [--out FILE]

Single clips (older commands, still supported):
  local_video.py i2v      --image still.png --prompt "..." [--engine h3|ltx] [--seconds 5] --out-dir DIR
  local_video.py t2v      --prompt "..." [--seconds 5] [--aspect 9:16] --out-dir DIR
  local_video.py upscale  --video clip.mp4 [--mult 2] --out-dir DIR
  local_video.py kenburns --image still.png --duration 4 --out-dir DIR
  local_video.py kenburns --shots shots.json --parts parts.json --out-dir DIR

Heavy runs hold /tmp/kaito-heavy.lock, one heavy model at a time. Results are key=value lines on stdout.
Exit codes: 0 ok, 1 error, 2 usage, 3 refused (no approved still, licence not accepted, low memory, lint, lock timeout),
4 engine or tool not found.
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import comfy  # noqa: E402
import lv_backends as B  # noqa: E402
import lv_media as M  # noqa: E402
import lv_project as P  # noqa: E402

WORKFLOWS = os.path.join(os.path.dirname(HERE), "workflows")
MOVES = B.MOVES
kenburns_cmd = B.kenburns_cmd

LICENSES = {
    "minimax-h3": (
        "MiniMax H3 Community License. It does not cover use in the US, EU, UK or South Korea, it needs a separate "
        "authorisation above US$20M annual revenue, and commercial use of the outputs needs a MiniMax licence. "
        "Read the licence on the model card before any client or paid work. Pass --license-ok to say you did."),
    "ltx": "LTX-Video weights carry their own licence (an OpenRAIL-style licence, with revenue limits on some versions). Read the one for the checkpoint you use before commercial work.",
    "seedvr2": "SeedVR2 is Apache-2.0 (ByteDance-Seed). Check the weights' model card for the build you use.",
}

ASPECTS = {"9:16": "9:16 (Portrait Widescreen)", "16:9": "16:9 (Widescreen)", "1:1": "1:1 (Square)"}
SETTLE_S = 0.5  # unsettled first frames of a generated take, skipped by trim --auto


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def stamp():
    return time.strftime("%Y%m%d-%H%M%S")


def write_sidecar(path, data):
    data = {"tool": "local-video", "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **data}
    with open(path, "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")


def add_heavy_args(ap, legacy=True):
    if legacy:
        ap.add_argument("--out-dir", default="local-video-out", help="where the result and its .json sidecar go")
        ap.add_argument("--name", help="output file name without extension")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--url", help="ComfyUI base URL (default: COMFY_URL, else ports 8188, 8189, 8288)")
    ap.add_argument("--start", action="store_true", help="open Comfy Desktop if no ComfyUI answers (macOS)")
    ap.add_argument("--need-gb", type=float, help="free memory the run needs; below it the run is refused (exit 3). Backend default otherwise")
    ap.add_argument("--timeout", type=float, default=3600, help="seconds to wait for the job")
    ap.add_argument("--lock-timeout", type=float, default=3600, help="seconds to wait for the heavy-model lock")
    ap.add_argument("--settle", type=float, default=3.0, help="seconds to let ComfyUI release memory after /free")
    ap.add_argument("--dry-run", action="store_true", help="print the plan as JSON and stop; nothing runs")
    if legacy:
        ap.add_argument("--license-ok", action="store_true", help="you have read the model licence (required for H3)")


def build_parser():
    ap = argparse.ArgumentParser(prog="local_video.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    for mode in ("i2v", "t2v"):
        sp = sub.add_parser(mode)
        add_heavy_args(sp)
        sp.add_argument("--prompt", required=True)
        sp.add_argument("--engine", choices=("h3", "ltx"), default="h3")
        sp.add_argument("--seconds", type=float, default=5.0)
        sp.add_argument("--steps", type=int, help="H3 default 8 with the Turbo LoRA; fewer than 6 is refused")
        sp.add_argument("--megapixels", type=float, default=0.4, help="H3 canvas size; 0.4 is about 480x864 in portrait")
        sp.add_argument("--lora", help="H3 Turbo LoRA file as ComfyUI lists it (default H3-PK-Parasyte-Turbo.safetensors)")
        sp.add_argument("--lora-strength", type=float, help="H3 LoRA strength (default 1.5)")
        if mode == "i2v":
            sp.add_argument("--image", required=True)
            sp.add_argument("--ltx-checkpoint", help="LTX checkpoint file name as ComfyUI lists it")
            sp.add_argument("--width", type=int, help="LTX only, multiple of 32")
            sp.add_argument("--height", type=int, help="LTX only, multiple of 32")
        else:
            sp.add_argument("--aspect", default="9:16", help="9:16, 16:9, 1:1 or a ResolutionSelector choice")

    sp = sub.add_parser("upscale")
    add_heavy_args(sp)
    sp.add_argument("--video", help="one clip (older form)")
    sp.add_argument("--project", help="upscale the chosen clips of a project that passed the judge")
    sp.add_argument("--shot")
    sp.add_argument("--mult", type=float, help="scale factor (default 2 for --video; for --project, up to the project size)")
    sp.add_argument("--chunk", type=int, help="frames per chunk: 4n+1, at least 5 (lower uses less memory)")
    sp.add_argument("--model", choices=("7b", "3b"), default="3b", help="SeedVR2 size: 3B is the one kept on the owner's Mac; 7B if installed")
    sp.add_argument("--color", choices=("lab", "wavelet", "adain", "none"), default="lab", help="colour correction")

    sp = sub.add_parser("kenburns")
    sp.add_argument("--image", action="append", default=[], help="a still; repeat for several (each gets the same duration)")
    sp.add_argument("--shots", help="JSON list of {image, move, duration | line, share}")
    sp.add_argument("--duration", type=float, help="seconds per shot")
    sp.add_argument("--parts", help="voice parts JSON; a shot lasts as long as its line")
    sp.add_argument("--line", type=int, default=0, help="which part a single --image plays under")
    sp.add_argument("--move", choices=sorted(MOVES), default="push_in")
    sp.add_argument("--size", default="1080x1920")
    sp.add_argument("--fps", type=int, default=24)
    sp.add_argument("--out-dir", default="local-video-out")
    sp.add_argument("--name")
    sp.add_argument("--dry-run", action="store_true")

    sp = sub.add_parser("doctor", help="check every backend: found, memory need, free memory")
    sp.add_argument("--json", action="store_true")
    sp.add_argument("--backend", help="check one backend")

    sp = sub.add_parser("prompt", help="build and lint the motion prompt of each generated_video shot")
    sp.add_argument("--project", required=True)
    sp.add_argument("--shot")
    sp.add_argument("--speed", default="normal", choices=sorted(P.SPEED_WORDS))
    sp.add_argument("--energy", default="steady", choices=sorted(P.ENERGY_WORDS))
    sp.add_argument("--check", help="lint this prompt against the shot instead of building one (needs --shot)")
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("takes", help="make clip takes from approved stills")
    add_heavy_args(sp, legacy=False)
    sp.add_argument("--project", required=True)
    sp.add_argument("--shot")
    sp.add_argument("--n", type=int, help="takes per shot (default brief.take_budget.clip; 1 for parallax and Ken Burns)")
    sp.add_argument("--backend", default=os.environ.get("KAITO_VIDEO_BACKEND", "auto"))
    sp.add_argument("--draft", action="store_true", help="use ltx-mlx, the fast draft route")
    sp.add_argument("--seconds", type=float, help="generated length (default 5, at least the shot plus 0.5 s)")
    sp.add_argument("--size", help="WxH working size (default per backend: 480x864 for H3, 512x896 for LTX)")
    sp.add_argument("--steps", type=int, help="denoising steps (H3 with Turbo LoRA: 8, never under 6)")
    sp.add_argument("--lora", help="H3 Turbo LoRA (ComfyUI file name, or a path for h3-mlx)")
    sp.add_argument("--lora-strength", type=float)
    sp.add_argument("--ltx-mode", choices=B.LtxMlx.MODES, help="ltx-mlx pipeline (default distilled, or LTX_MLX_MODE)")
    sp.add_argument("--speed", default="normal", choices=sorted(P.SPEED_WORDS))
    sp.add_argument("--energy", default="steady", choices=sorted(P.ENERGY_WORDS))
    sp.add_argument("--prompt", help="your own motion prompt (needs --shot); it is linted")
    sp.add_argument("--last-still", help="project path of the approved last-frame still, for a shot with visual.last_frame")
    sp.add_argument("--intensity", type=float, default=1.0, help="parallax depth strength, 0 to 2")

    sp = sub.add_parser("trim", help="cut the kept window of a take to the shot's length")
    sp.add_argument("--project", required=True)
    sp.add_argument("--shot", required=True)
    sp.add_argument("--take", type=int, help="the clip-<n> take to trim (default: the take shot-judge chose in status.clip)")
    sp.add_argument("--start", type=float)
    sp.add_argument("--end", type=float)
    sp.add_argument("--auto", action="store_true", help="pick the steadiest window after the first frames")
    sp.add_argument("--skip", type=float, help=f"seconds to skip at the start with --auto (default {SETTLE_S} for generated takes, 0 for stills in motion)")
    sp.add_argument("--dry-run", action="store_true")

    sp = sub.add_parser("lipsync", help="a lip-synced take from the shot's slice of voice/voice.wav")
    add_heavy_args(sp, legacy=False)
    sp.add_argument("--project", required=True)
    sp.add_argument("--shot", required=True)
    sp.add_argument("--engine", choices=("ltx-mlx", "musetalk"), default="ltx-mlx")
    sp.add_argument("--take", type=int, help="musetalk: the take to dub (default status.clip)")
    sp.add_argument("--size")
    sp.add_argument("--ltx-mode", choices=B.LtxMlx.MODES)
    sp.add_argument("--speed", default="normal", choices=sorted(P.SPEED_WORDS))
    sp.add_argument("--energy", default="steady", choices=sorted(P.ENERGY_WORDS))

    sp = sub.add_parser("sound", help="keep or strip clip sound per shot; write audio/<shot>.wav when kept")
    sp.add_argument("--project", required=True)
    sp.add_argument("--shot")
    sp.add_argument("--mmaudio", action="store_true", help="make sound with MMAudio for a silent clip that should keep sound")
    sp.add_argument("--seed", type=int)
    sp.add_argument("--need-gb", type=float)
    sp.add_argument("--lock-timeout", type=float, default=3600)
    sp.add_argument("--timeout", type=float, default=3600)

    sp = sub.add_parser("bench", help="time each installed backend on one still at default settings")
    sp.add_argument("--still")
    sp.add_argument("--backends", help="comma list (default: every installed video backend)")
    sp.add_argument("--out", help="JSON table path (default <out-dir>/bench.json)")
    sp.add_argument("--out-dir", help="where the bench clips go (default ./local-video-bench-<time>)")
    sp.add_argument("--seconds", type=float, default=5.0)
    sp.add_argument("--seed", type=int, default=7)
    sp.add_argument("--lock-timeout", type=float, default=3600)
    sp.add_argument("--timeout", type=float, default=7200)
    sp.add_argument("--settle", type=float, default=3.0)
    return ap


# ---------------------------------------------------------------- older single-clip commands

def template_with_lora(name, lora):
    meta, graph = comfy.load_template(os.path.join(WORKFLOWS, name))
    meta = json.loads(json.dumps(meta))
    if lora:
        for m in meta.get("models", []):
            if m.get("node") == "LoraLoaderModelOnly":
                m["file"] = "{{lora}}"
    return {"meta": meta, "graph": graph}


def heavy(a, template, params, sidecar, preferred_ext):
    tdata = template if isinstance(template, dict) else os.path.join(WORKFLOWS, template)
    tname = template["meta"].get("name", "template") + ".json" if isinstance(template, dict) else template
    meta, graph = comfy.load_template(tdata)
    lic = meta.get("license")
    p = comfy.coerce(meta, {k: v for k, v in params.items() if v is not None})
    plan = {"template": tname, "engine": meta.get("engine"), "params": {k: v for k, v in p.items()}, "need_gb": comfy.need_gb_for(meta, a.need_gb), "license": lic}
    if a.dry_run:
        print(json.dumps(plan, indent=1))
        return 0
    if lic in LICENSES:
        log("licence: " + LICENSES[lic])
    if lic == "minimax-h3" and not a.license_ok:
        raise comfy.NeedsDecision("MiniMax H3 needs --license-ok. Read the licence text above first; it restricts commercial use and some countries.")

    def preflight(c):
        comfy.resolve_models(c, meta, p, comfy.fill(graph, {**p, "image": "x", "video": "x"}))

    t0 = time.time()
    with comfy.heavy_session(a.url, a.start, plan["need_gb"], a.lock_timeout, a.settle, preflight) as c:
        for key in ("image", "video"):
            if params.get(key):
                p[key] = c.upload(params[key])
        os.makedirs(a.out_dir, exist_ok=True)
        res = comfy.run_template(c, {"meta": meta, "graph": graph}, p, a.out_dir, a.timeout)
        base = c.base
    outs = [f for f in res["files"] if f["kind"] == "video"] or res["files"]
    main = outs[0]["path"]
    name = a.name or f"{a.cmd}-{meta.get('engine')}-{stamp()}"
    ext = os.path.splitext(main)[1] or preferred_ext
    final = os.path.join(a.out_dir, name + ext)
    if os.path.abspath(final) != os.path.abspath(main):
        os.replace(main, final)
    shown = {k: v for k, v in res["params"].items() if k not in ("image", "video")}
    write_sidecar(os.path.join(a.out_dir, name + ".json"), {
        "command": a.cmd, "engine": meta.get("engine"), "workflow": tname, "params": shown, "input": params.get("image") or params.get("video"),
        "output": os.path.basename(final), "seconds_elapsed": round(time.time() - t0, 1), "comfy": base, "license": lic,
        "license_note": LICENSES.get(lic), "workflow_note": meta.get("note")})
    print(f"video={final}")
    print(f"sidecar={os.path.join(a.out_dir, name + '.json')}")
    print(f"seconds={round(time.time() - t0, 1)}")
    return 0


def check_h3_steps(steps):
    if steps is not None and steps < 6:
        raise comfy.Usage("H3 with a Turbo LoRA needs at least 6 steps (8 is the default); 4 leaves the clip unfinished")


def cmd_gen(a):
    t2v = a.cmd == "t2v"
    if a.seconds <= 0 or a.seconds > 30:
        raise comfy.Usage("--seconds must be between 0 and 30")
    if not t2v and not os.path.isfile(a.image):
        raise comfy.Usage(f"no such image: {a.image}")
    seed = a.seed if a.seed is not None else None
    if a.engine == "h3":
        check_h3_steps(a.steps)
        side = int((a.megapixels * 1024 * 1024) ** 0.5)
        B.attention_check(side, side, B.h3_frames(a.seconds))
        params = {"prompt": a.prompt, "seconds": a.seconds, "megapixels": a.megapixels, "steps": a.steps, "seed": seed,
                  "lora": a.lora, "lora_strength": a.lora_strength}
        if t2v:
            params["aspect"] = ASPECTS.get(a.aspect, a.aspect)
        else:
            params["image"] = a.image
        name = "h3_t2v.json" if t2v else "h3_i2v.json"
        return heavy(a, template_with_lora(name, a.lora) if a.lora else name, params, {}, ".mp4")
    if t2v:
        raise comfy.Usage("LTX is wired for image to video only. Use i2v with --engine ltx, or t2v with the default engine h3.")
    fps = 24
    frames = int(round(a.seconds * fps / 8.0)) * 8 + 1
    B.attention_check(a.width or 768, a.height or 512, frames, family="ltx")
    if a.ltx_checkpoint:
        comfy.refuse_fp8([a.ltx_checkpoint])
    params = {"prompt": a.prompt, "image": a.image, "frames": frames, "fps": fps, "steps": a.steps, "seed": seed,
              "width": a.width, "height": a.height, "ckpt": a.ltx_checkpoint}
    return heavy(a, "ltx_i2v.json", params, {}, ".mp4")


def check_chunk(chunk):
    if chunk is not None and (chunk < 5 or (chunk - 1) % 4):
        raise comfy.Usage("--chunk must be 4n+1 frames and at least 5 (5, 9, 13, 17, 21, ...)")


def uniform_chunk(chunk, frames):
    """A 4n+1 chunk size that leaves no short tail chunk: SeedVR2 wants every batch the same size."""
    if not frames or frames <= chunk:
        return chunk
    c = chunk
    while c >= 5:
        tail = frames % c
        if tail == 0 or tail >= c * 0.75:
            return c
        c -= 4
    return chunk


def seedvr2_template(model):
    return "seedvr2_upscale.json" if model == "7b" else "seedvr2_3b_upscale.json"


def cmd_upscale(a):
    if a.project:
        return cmd_upscale_project(a)
    if not a.video:
        raise comfy.Usage("give --video, or --project for a project's chosen clips")
    if not os.path.isfile(a.video):
        raise comfy.Usage(f"no such video: {a.video}")
    mult = 2.0 if a.mult is None else a.mult
    if mult < 1 or mult > 4:
        raise comfy.Usage("--mult must be between 1 and 4")
    check_chunk(a.chunk)
    return heavy(a, seedvr2_template(a.model), {"video": a.video, "mult": mult, "chunk": a.chunk, "seed": a.seed,
                                                "color": a.color}, {}, ".mp4")


# ---------------------------------------------------------------- Ken Burns

def part_seconds(parts, line):
    items = parts.get("parts", parts) if isinstance(parts, dict) else parts
    if not isinstance(items, list) or not 0 <= line < len(items):
        raise comfy.Usage(f"parts file has no line {line}")
    it = items[line]
    if isinstance(it, (int, float)):
        return float(it)
    if isinstance(it, dict):
        for k in ("duration", "seconds", "dur", "length"):
            if isinstance(it.get(k), (int, float)):
                return float(it[k])
        if isinstance(it.get("start"), (int, float)) and isinstance(it.get("end"), (int, float)):
            return float(it["end"]) - float(it["start"])
    raise comfy.Usage(f"part {line} has no duration (expected a number, or duration, seconds, or start and end)")


def kenburns_plan(a):
    """A list of {image, move, seconds, name} from --shots, or from --image with --duration or --parts."""
    parts = None
    if a.parts:
        with open(a.parts) as f:
            parts = json.load(f)
    shots = []
    if a.shots:
        base = os.path.dirname(os.path.abspath(a.shots))
        with open(a.shots) as f:
            raw = json.load(f)
        for i, s in enumerate(raw):
            img = os.path.expanduser(s["image"])
            img = img if os.path.isabs(img) else os.path.join(base, img)
            if "duration" in s:
                secs = float(s["duration"])
            elif "line" in s and parts is not None:
                secs = part_seconds(parts, int(s["line"])) * float(s.get("share", 1.0))
            elif a.duration:
                secs = a.duration
            else:
                raise comfy.Usage(f"shot {i + 1} has no duration: give duration, or line with --parts, or --duration")
            shots.append({"image": img, "move": s.get("move", a.move), "seconds": secs})
    else:
        if not a.image:
            raise comfy.Usage("give --image (or --shots)")
        for i, img in enumerate(a.image):
            if a.duration:
                secs = a.duration
            elif parts is not None:
                secs = part_seconds(parts, a.line + i)
            else:
                raise comfy.Usage("give --duration, or --parts with --line")
            shots.append({"image": img, "move": a.move, "seconds": secs})
    for i, s in enumerate(shots):
        if not os.path.isfile(s["image"]):
            raise comfy.Usage(f"no such image: {s['image']}")
        if s["move"] not in MOVES:
            raise comfy.Usage(f"unknown move '{s['move']}'. Moves: {', '.join(sorted(MOVES))}")
        if not 0.2 <= s["seconds"] <= 120:
            raise comfy.Usage(f"shot {i + 1} lasts {s['seconds']}s; allowed 0.2 to 120")
    return shots


def cmd_kenburns(a):
    m = re.fullmatch(r"(\d{2,5})x(\d{2,5})", a.size)
    if not m:
        raise comfy.Usage("--size looks like 1080x1920")
    size = (int(m.group(1)) // 2 * 2, int(m.group(2)) // 2 * 2)
    shots = kenburns_plan(a)
    plan = [{"image": s["image"], "move": s["move"], "seconds": round(s["seconds"], 3)} for s in shots]
    if a.dry_run:
        print(json.dumps({"size": a.size, "fps": a.fps, "shots": plan}, indent=1))
        return 0
    if not M.tool("ffmpeg"):
        raise comfy.Missing("ffmpeg is not installed (brew install ffmpeg)")
    os.makedirs(a.out_dir, exist_ok=True)
    base = a.name or f"kenburns-{stamp()}"
    for i, s in enumerate(shots):
        name = base if len(shots) == 1 else f"{base}-{i + 1:02d}"
        dst = os.path.join(a.out_dir, name + ".mp4")
        cmd, frames = kenburns_cmd(s["image"], s["move"], s["seconds"], size, a.fps, dst)
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise comfy.ComfyError("ffmpeg failed: " + r.stderr.strip()[-600:])
        write_sidecar(os.path.join(a.out_dir, name + ".json"), {
            "command": "kenburns", "engine": "ffmpeg-zoompan", "input": os.path.basename(s["image"]), "move": s["move"],
            "seconds": round(frames / a.fps, 3), "frames": frames, "fps": a.fps, "size": a.size, "output": os.path.basename(dst)})
        print(f"video={dst}")
    return 0


# ---------------------------------------------------------------- doctor

def cmd_doctor(a):
    names = [a.backend] if a.backend else list(B.BACKENDS)
    mem = M.memory()
    rows = []
    for n in names:
        d = B.get(n).doctor()
        free = d.get("comfy_free_gb", mem.get("free_gb"))
        d["free_gb"] = free
        d["refuse_below_gb"] = d["need_gb"]
        d["ok"] = bool(d["found"]) and (free is None or free >= d["need_gb"])
        rows.append(d)
    if a.json:
        print(json.dumps({"version": 1, "memory": mem, "backends": rows}, ensure_ascii=False, indent=2))
        return 0
    print(f"memory.free_gb={mem.get('free_gb')}")
    print(f"memory.total_gb={mem.get('total_gb')}")
    for d in rows:
        n = d["name"]
        print(f"{n}.found={'yes' if d['found'] else 'no'}")
        print(f"{n}.ok={'yes' if d['ok'] else 'no'}")
        print(f"{n}.need_gb={d['need_gb']:g}")
        print(f"{n}.free_gb={d['free_gb']}")
        print(f"{n}.refuse_below_gb={d['refuse_below_gb']:g}")
        print(f"{n}.how={d['how']}")
        if d.get("path"):
            print(f"{n}.path={d['path']}")
        if d.get("note"):
            print(f"{n}.note={d['note']}")
    return 0


# ---------------------------------------------------------------- prompt

def cmd_prompt(a):
    pr = P.Project(a.project)
    _, shots = pr.shots(a.shot)
    if a.check is not None:
        if not a.shot:
            raise P.BadUsage("--check needs --shot")
        problems = P.lint(a.check, shots[0])
        if a.json:
            print(json.dumps({"shot": a.shot, "prompt": a.check, "problems": problems}, ensure_ascii=False, indent=2))
        else:
            print(f"{a.shot}.lint={'ok' if not problems else 'fail'}")
            for p in problems:
                print(f"{a.shot}.problem={p}")
        return 0 if not problems else 3
    out, bad = [], 0
    for s in shots:
        if (s.get("visual") or {}).get("type") != "generated_video":
            continue
        text = P.build_prompt(s, a.speed, a.energy)
        problems = P.lint(text, s)
        bad += bool(problems)
        out.append({"shot": s.get("id"), "prompt": text, "problems": problems})
    if a.json:
        print(json.dumps({"prompts": out}, ensure_ascii=False, indent=2))
    else:
        for o in out:
            print(f"{o['shot']}.prompt={o['prompt']}")
            print(f"{o['shot']}.lint={'ok' if not o['problems'] else 'fail'}")
            for p in o["problems"]:
                print(f"{o['shot']}.problem={p}")
    return 3 if bad else 0


# ---------------------------------------------------------------- takes

def redact(cmd, project):
    """Engine call for a sidecar: project paths relative, the home folder as ~."""
    root, home = project.root, os.path.expanduser("~")
    out = []
    for c in cmd:
        if isinstance(c, str):
            c = c.replace(root + os.sep, "").replace(root, ".")
            if home and home != os.sep:
                c = c.replace(home + os.sep, "~" + os.sep)
        out.append(c)
    return out


def project_aspect(doc):
    a = str(doc.get("aspect") or "9:16")
    return a if a in ("9:16", "16:9", "1:1") else "9:16"


def project_size(doc):
    s = doc.get("size")
    if isinstance(s, list) and len(s) == 2:
        return int(s[0]), int(s[1])
    return 1080, 1920


def plan_shot(a, pr, doc, shot):
    """Everything a take needs, checked, before anything runs. Raises Refused or BadUsage."""
    v = shot.get("visual") or {}
    typ = v.get("type")
    sid = shot.get("id")
    still = P.approved_still(pr, shot)
    last = None
    if v.get("last_frame"):
        # --last-still wins; else the approved last-frame still the shot records in status.last_still
        last_rel = a.last_still or P.status(shot).get("last_still")
        if not last_rel:
            raise P.Refused(f"shot {sid} has visual.last_frame: set status.last_still to the approved last-frame still, "
                            f"or pass --last-still (with --shot {sid})")
        last = pr.path(last_rel)
        if not os.path.isfile(last):
            raise P.Refused(f"last-frame still {last_rel} does not exist")
    backend, fallback = B.choose(typ, a.backend, last=bool(last), draft=a.draft)
    if not a.dry_run:
        found = backend.find()
        if not found["found"]:
            raise B.NotFound(f"{backend.name} is not installed ({found.get('how')})" + (f": {found['note']}" if found.get("note") else ""))
    if last and not backend.supports_last:
        raise P.Refused(f"{backend.name} cannot take a last frame; use ltx-mlx or an H3 backend")
    dur = P.shot_seconds(shot)
    if backend.kind == "still-motion":
        seconds = a.seconds or dur
        n = a.n or 1
        prompt = None
    else:
        seconds = a.seconds or min(15.0, max(5.0, dur + SETTLE_S))
        n = a.n or pr.take_budget()
        if a.prompt is not None:
            if not a.shot:
                raise P.BadUsage("--prompt needs --shot")
            prompt = a.prompt
        else:
            prompt = P.build_prompt(shot, a.speed, a.energy)
        problems = P.lint(prompt, shot)
        if problems:
            raise P.Refused(f"shot {sid}: the motion prompt fails lint: " + "; ".join(problems))
    if seconds <= 0:
        raise P.BadUsage(f"shot {sid} has no duration_ms; pass --seconds")
    if n < 1 or n > 12:
        raise P.BadUsage("--n is 1 to 12")
    size = B.parse_size(a.size) if a.size else (project_size(doc) if backend.kind == "still-motion" else B.default_size(backend.name, project_aspect(doc)))
    if backend.name.startswith("h3"):
        check_h3_steps(a.steps)
    keep_audio = bool((shot.get("audio") or {}).get("keep_clip_audio"))
    move = P.CAMERA_MOVES.get(v.get("camera") or "locked", "drift")
    return {"shot": sid, "type": typ, "backend": backend, "fallback": fallback, "still": still, "last": last,
            "prompt": prompt, "seconds": seconds, "n": n, "size": size, "keep_audio": keep_audio, "move": move,
            "camera": v.get("camera")}


def make_request(a, plan, seed, extra=None):
    req = {"still": plan["still"], "last": plan["last"], "prompt": plan["prompt"] or "", "size": plan["size"],
           "seconds": plan["seconds"], "seed": seed, "steps": a.steps, "lora": getattr(a, "lora", None),
           "lora_strength": getattr(a, "lora_strength", None), "keep_audio": plan["keep_audio"], "move": plan["move"],
           "mode": getattr(a, "ltx_mode", None), "intensity": getattr(a, "intensity", 1.0)}
    req.update(extra or {})
    return req


def h3_comfy_params(req):
    w, h = req["size"]
    return {"prompt": req["prompt"], "seconds": req["seconds"], "megapixels": round(w * h / (1024 * 1024), 4),
            "steps": req.get("steps"), "seed": req["seed"], "lora": req.get("lora"), "lora_strength": req.get("lora_strength")}


def describe(backend, req, out="<out>"):
    """The engine call for a dry run: an argument list, or the ComfyUI parameters."""
    if backend.name == "h3":
        w, h = req["size"]
        return {"comfy_template": "h3_i2v.json" + (" + last_frame" if req.get("last") else ""),
                "params": h3_comfy_params(req), "attention": B.attention_check(w, h, B.h3_frames(req["seconds"]))}
    cmd, info = backend.command(req, out)
    return {"cmd": cmd, **info}


def run_backend(a, backend, req, tmp):
    """Run one engine into tmp. Returns {seconds, peak_gb, cmd, params}."""
    opts = {"url": getattr(a, "url", None), "start": getattr(a, "start", False), "need_gb": getattr(a, "need_gb", None),
            "lock_timeout": a.lock_timeout, "settle": getattr(a, "settle", 3.0), "timeout": a.timeout}
    if backend.name == "h3":
        w, h = req["size"]
        B.attention_check(w, h, B.h3_frames(req["seconds"]))
        if opts["need_gb"] is None:
            opts["need_gb"] = backend.need()
        tpl = B.h3_template(req.get("lora"), last=bool(req.get("last")))
        uploads = {"image": req["still"]}
        if req.get("last"):
            uploads["last_image"] = req["last"]
        res = B.comfy_generate({"meta": tpl[0], "graph": tpl[1]}, h3_comfy_params(req), uploads, tmp, opts)
        return {"seconds": res["seconds"], "peak_gb": None, "cmd": None, "params": res["params"], "license": res["license"]}
    cmd, info = backend.command(req, tmp)
    res = B.run_heavy(backend, cmd, backend.need(opts["need_gb"]), opts["lock_timeout"], opts["timeout"])
    if res["rc"] != 0:
        raise B.BackendError(f"{backend.name} failed (exit {res['rc']}): " + " | ".join(M.engine_lines(res["tail"])))
    if not os.path.isfile(tmp) or os.path.getsize(tmp) == 0:
        raise B.BackendError(f"{backend.name} finished but wrote no clip at {tmp}")
    shown = ["<out>" if x == tmp else x for x in cmd]
    return {"seconds": res["seconds"], "peak_gb": res["peak_gb"], "cmd": shown, "params": info, "license": None}


def store_take(pr, shot_id, tmp, sidecar, prefix="clip"):
    """Place tmp as the next <prefix>-<n>.mp4 in takes/<shot> (never replacing a file), write its sidecar."""
    d = pr.take_dir(shot_id)
    while True:
        n = max(M.next_number(d, prefix, ".mp4"), M.next_number(d, prefix, ".json"))
        dst = os.path.join(d, f"{prefix}-{n}.mp4")
        if M.place(tmp, dst):
            break
    rel = pr.rel(dst)
    sidecar = dict(sidecar)
    sidecar.update({"path": rel, "take": n})
    M.write_json(os.path.join(d, f"{prefix}-{n}.json"), sidecar)
    return n, rel


def measured(path, req, frames_hint):
    pb = M.probe(path) or {}
    fps = pb.get("fps") or B.FPS
    frames = pb.get("frames") or frames_hint
    seconds = pb.get("duration") or (round(frames / fps, 3) if frames else req["seconds"])
    size = [pb["width"], pb["height"]] if pb.get("width") else list(req["size"])
    return {"fps": fps, "frames": frames, "seconds": round(seconds, 3), "size": size, "has_audio": pb.get("has_audio")}


def sidecar_base(shot_id, backend, req, res, meas, plan, pr):
    return {"version": 1, "tool": "local-video", "shot_id": shot_id, "kind": "clip",
            "model": backend.model_label(req), "backend": backend.name, "prompt": req.get("prompt") or None,
            "seed": req["seed"], "size": meas["size"], "fps": meas["fps"], "frames": meas["frames"], "seconds": meas["seconds"],
            "peak_gb": res.get("peak_gb"), "ai_generated": True,
            "first_frame": pr.rel(req["still"]) if req.get("still") else None,
            "last_frame": pr.rel(req["last"]) if req.get("last") else None,
            "steps": req.get("steps") or backend.default_steps, "lora": req.get("lora"), "lora_strength": req.get("lora_strength"),
            "move": req.get("move") if backend.kind == "still-motion" else None,
            "has_audio": meas["has_audio"], "keep_clip_audio": plan.get("keep_audio"),
            "fallback": plan.get("fallback"), "license": res.get("license"), "elapsed_s": res.get("seconds"),
            "engine_call": redact(res["cmd"], pr) if res.get("cmd") else res.get("params"),
            "trim": None, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def cmd_takes(a):
    pr = P.Project(a.project)
    doc, shots = pr.shots(a.shot)
    if a.last_still and not a.shot:
        raise P.BadUsage("--last-still needs --shot")
    plans, skipped = [], []
    for s in shots:
        typ = (s.get("visual") or {}).get("type")
        if typ not in P.CLIP_TYPES:
            skipped.append((s.get("id"), typ))
            continue
        plans.append(plan_shot(a, pr, doc, s))  # refuses before anything runs
    if a.shot and not plans:
        raise P.Refused(f"shot {a.shot} is a {skipped[0][1]} shot; takes makes generated_video, parallax and kenburns shots")
    base_seed = a.seed if a.seed is not None else random.randint(1, 2 ** 31 - 1000)
    if a.dry_run:
        out = []
        for pl in plans:
            for i in range(pl["n"]):
                req = make_request(a, pl, base_seed + i)
                out.append({"shot": pl["shot"], "backend": pl["backend"].name, "fallback": pl["fallback"], "seed": req["seed"],
                            "prompt": req["prompt"], "size": list(req["size"]), "seconds": req["seconds"],
                            "need_gb": pl["backend"].need(a.need_gb), "engine": describe(pl["backend"], req)})
        print(json.dumps({"takes": out, "skipped": [{"shot": s, "type": t} for s, t in skipped]}, ensure_ascii=False, indent=2))
        return 0
    made = 0
    for sid, typ in skipped:
        print(f"{sid}.skipped={typ}")
    for pl in plans:
        backend = pl["backend"]
        if pl["fallback"]:
            log(f"note: {pl['shot']}: {pl['fallback']}")
            print(f"{pl['shot']}.fallback=kenburns")
        d = pr.take_dir(pl["shot"])
        for i in range(pl["n"]):
            req = make_request(a, pl, base_seed + i)
            fd, tmp = tempfile.mkstemp(prefix=".clip-partial-", suffix=".mp4", dir=d)
            os.close(fd)
            os.remove(tmp)  # engines create the file themselves
            try:
                res = run_backend(a, backend, req, tmp)
                hint = B.ltx_frames(req["seconds"]) if backend.name == "ltx-mlx" else int(round(req["seconds"] * B.FPS))
                meas = measured(tmp, req, (res.get("params") or {}).get("frames") or hint)
                side = sidecar_base(pl["shot"], backend, req, res, meas, pl, pr)
                n, rel = store_take(pr, pl["shot"], tmp, side)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
            pr.update_shot(pl["shot"], lambda s, rel=rel: P.add_clip_take(s, rel))
            made += 1
            print(f"{pl['shot']}.take={rel}")
            print(f"{pl['shot']}.backend={backend.name}")
            print(f"{pl['shot']}.seed={req['seed']}")
    print(f"takes={made}")
    return 0


# ---------------------------------------------------------------- trim

def take_paths(pr, shot_id, n):
    d = os.path.join(pr.root, "takes", shot_id)
    mp4, js = os.path.join(d, f"clip-{n}.mp4"), os.path.join(d, f"clip-{n}.json")
    if not os.path.isfile(mp4):
        raise P.BadUsage(f"no take {pr.rel(mp4)}")
    return mp4, js


def cmd_trim(a):
    pr = P.Project(a.project)
    _, shots = pr.shots(a.shot)
    shot = shots[0]
    if a.take is None:
        chosen = P.status(shot).get("clip") or ""
        m = re.fullmatch(r"takes/[^/]+/clip-(\d+)\.mp4", chosen)
        if not m:
            raise P.BadUsage(f"shot {a.shot}: give --take N (status.clip is {chosen or 'empty'}, not a clip-<n> take)")
        a.take = int(m.group(1))
    mp4, js = take_paths(pr, a.shot, a.take)
    side = M.read_json(js) if os.path.isfile(js) else {"shot_id": a.shot, "kind": "clip"}
    length = P.shot_seconds(shot)
    if a.auto and (a.start is not None or a.end is not None):
        raise P.BadUsage("give --auto or --start/--end, not both")
    if not a.auto and a.start is None:
        raise P.BadUsage("give --start (and --end), or --auto")
    pb = M.probe(mp4) or {}
    clip_s = pb.get("duration") or side.get("seconds")
    fps = pb.get("fps") or side.get("fps") or B.FPS
    still_motion = side.get("backend") in ("parallax", "kenburns")
    info = {}
    try:
        if a.auto:
            skip = a.skip if a.skip is not None else (0.0 if still_motion else SETTLE_S)
            diffs = M.frame_diffs(mp4)
            win = M.pick_window(diffs, length, fps, skip)
            if win is None:
                if clip_s is not None and clip_s >= length - 1e-3:
                    win = {"start": max(0.0, min(skip, clip_s - length)), "mean_diff": None, "spread": None}
                else:
                    raise P.Refused(f"take {a.take} is {clip_s}s long, shorter than the shot's {length:.3f}s; make a longer take")
            info = win
            start, end = M.trim_window(clip_s, length, win["start"])
        else:
            start, end = M.trim_window(clip_s, length, a.start, a.end)
    except ValueError as e:
        raise P.BadUsage(str(e))
    keep = bool((shot.get("audio") or {}).get("keep_clip_audio"))
    trim = {"start": start, "end": end, "auto": bool(a.auto), "keep_audio": keep}
    if info.get("mean_diff") is not None:
        trim.update({"mean_diff": info["mean_diff"], "spread": info["spread"]})
    if a.dry_run:
        print(json.dumps({"shot": a.shot, "take": a.take, "trim": trim}, indent=2))
        return 0
    d = os.path.dirname(mp4)
    fd, tmp = tempfile.mkstemp(prefix=".kept-partial-", suffix=".mp4", dir=d)
    os.close(fd)
    try:
        M.cut(mp4, tmp, start, end - start, keep, fps=B.FPS)
        k, kept = a.take, None
        names = [f"kept-{a.take}.mp4"] + [f"kept-{a.take}-{i}.mp4" for i in range(2, 100)]
        for name in names:
            if M.place(tmp, os.path.join(d, name)):
                kept = os.path.join(d, name)
                break
        if not kept:
            raise P.ProjectError("too many trims of this take")
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    rel = pr.rel(kept)
    trim["path"] = rel
    side["trim"] = trim
    side.setdefault("trims", []).append(trim)
    M.write_json(js, side)
    kept_side = {k2: v for k2, v in side.items() if k2 not in ("trims", "path", "take")}
    kept_side.update({"path": rel, "source": pr.rel(mp4), "source_take": k, "seconds": round(end - start, 3),
                      "frames": int(round((end - start) * B.FPS)), "fps": B.FPS, "has_audio": keep})
    M.write_json(os.path.splitext(kept)[0] + ".json", kept_side)
    pr.update_shot(a.shot, lambda s: P.status(s).__setitem__("clip", rel))
    print(f"clip={rel}")
    print(f"start={start}")
    print(f"end={end}")
    return 0


# ---------------------------------------------------------------- lipsync

def voice_slice(pr, shot, dst, cover_s=None):
    """The shot's slice of voice.wav. cover_s pads it with silence: LTX rounds frames up to 8k+1 and
    refuses audio shorter than the clip (a real a2v run on the M5 Max failed on 4.9 s for 121 frames)."""
    voice = os.path.join(pr.root, "voice", "voice.wav")
    if not os.path.isfile(voice):
        raise P.Refused("voice/voice.wav does not exist; run voiceover first")
    start = float(shot.get("start_ms") or 0) / 1000.0
    length = P.shot_seconds(shot)
    if length <= 0:
        raise P.Refused(f"shot {shot.get('id')} has no duration_ms")
    M.extract_wav(voice, dst, start, length, rate=48000, pad_to=cover_s)
    return start, length


def cmd_lipsync(a):
    pr = P.Project(a.project)
    doc, shots = pr.shots(a.shot)
    shot = shots[0]
    if not shot.get("line_id"):
        raise P.Refused(f"shot {a.shot} has no speech (line_id is null)")
    backend = B.get(a.engine)
    if not backend.supports_lipsync:
        raise P.Refused(f"{backend.name} cannot lip sync")
    f = backend.find()
    if not f["found"]:
        raise B.NotFound(f"{backend.name} is not installed: {f.get('note') or f.get('how')}")
    d = pr.take_dir(a.shot)
    seed = a.seed if a.seed is not None else random.randint(1, 2 ** 31 - 1)
    with tempfile.TemporaryDirectory(prefix=".lipsync-", dir=d) as td:
        wav = os.path.join(td, "voice-slice.wav")
        cover = None
        if backend.name == "ltx-mlx":  # audio for every frame of the 8k+1 grid, plus a little slack
            cover = B.ltx_frames(P.shot_seconds(shot)) / B.FPS + 0.2
        start, length = voice_slice(pr, shot, wav, cover)
        if backend.name == "ltx-mlx":
            still = P.approved_still(pr, shot)
            prompt = P.build_prompt(shot, a.speed, a.energy)
            size = B.parse_size(a.size) if a.size else B.default_size("ltx-mlx", project_aspect(doc))
            req = {"still": still, "last": None, "prompt": prompt, "size": size, "seconds": length, "seed": seed,
                   "audio": wav, "mode": a.ltx_mode, "keep_audio": True}
            source = None
        else:
            if a.take:
                video, _ = take_paths(pr, a.shot, a.take)
            else:
                rel = P.status(shot).get("clip")
                if not rel:
                    raise P.Refused(f"shot {a.shot} has no chosen clip to dub; pass --take N")
                video = pr.path(rel)
            req = {"still": None, "last": None, "prompt": None, "size": (0, 0), "seconds": length, "seed": seed,
                   "audio": wav, "video": video}
            source = pr.rel(video)
        if a.dry_run:
            cmd, info = backend.command(req, "<out>")
            print(json.dumps({"shot": a.shot, "engine": backend.name, "cmd": redact(cmd, pr), **info}, ensure_ascii=False, indent=2))
            return 0
        tmp = os.path.join(td, "out.mp4")
        res = run_backend(a, backend, req, tmp)
        meas = measured(tmp, {**req, "size": req["size"] if req["size"][0] else (0, 0)}, int(round(length * B.FPS)))
        side = sidecar_base(a.shot, backend, req, res, meas, {"keep_audio": True}, pr)
        side["lipsync"] = {"audio": "voice/voice.wav", "start": round(start, 3), "end": round(start + length, 3),
                           "engine": backend.name, "source": source}
        n, rel = store_take(pr, a.shot, tmp, side)
    pr.update_shot(a.shot, lambda s: P.add_clip_take(s, rel))
    print(f"{a.shot}.take={rel}")
    print(f"{a.shot}.lipsync={backend.name}")
    return 0


# ---------------------------------------------------------------- sound

def cmd_sound(a):
    pr = P.Project(a.project)
    _, shots = pr.shots(a.shot)
    adir = os.path.join(pr.root, "audio")
    done = 0
    for s in shots:
        sid = s.get("id")
        rel = P.status(s).get("clip")
        keep = bool((s.get("audio") or {}).get("keep_clip_audio"))
        if not rel:
            if a.shot:
                raise P.Refused(f"shot {sid} has no chosen clip (status.clip); trim a take first")
            continue
        if not keep:
            print(f"{sid}.sound=stripped")
            continue
        dst = os.path.join(adir, f"{sid}.wav")
        if os.path.exists(dst):
            print(f"{sid}.sound=exists")
            print(f"{sid}.audio={pr.rel(dst)}")
            continue
        clip = pr.path(rel)
        pb = M.probe(clip)
        if pb is None:
            raise M.ToolMissing("ffprobe is not installed (brew install ffmpeg), or FFPROBE_BIN points nowhere")
        os.makedirs(adir, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".sound-", suffix=".wav", dir=adir)
        os.close(fd)
        try:
            if pb.get("has_audio"):
                M.extract_wav(clip, tmp)
                how = "clip"
            elif a.mmaudio:
                how = "mmaudio"
                mma = B.get("mmaudio")
                aud = s.get("audio") or {}
                text = ", ".join([x for x in (aud.get("sfx") or []) if x] + ([aud["room_tone"]] if aud.get("room_tone") else []))
                with tempfile.TemporaryDirectory(prefix=".mmaudio-", dir=adir) as td:
                    req = {"video": clip, "prompt": text, "seconds": pb.get("duration") or P.shot_seconds(s),
                           "seed": a.seed if a.seed is not None else 42}
                    cmd, _ = mma.command(req, td)
                    res = B.run_heavy(mma, cmd, mma.need(a.need_gb), a.lock_timeout, a.timeout)
                    if res["rc"] != 0:
                        raise B.BackendError("MMAudio failed: " + " | ".join(M.engine_lines(res["tail"])))
                    made = [os.path.join(td, f) for f in os.listdir(td) if f.endswith((".flac", ".wav"))]
                    if not made:
                        raise B.BackendError("MMAudio wrote no audio file")
                    M.extract_wav(made[0], tmp)
            else:
                print(f"{sid}.sound=none")
                log(f"note: {sid} keeps clip audio but its clip is silent; pass --mmaudio to make sound for it")
                continue
            if not M.place(tmp, dst):
                print(f"{sid}.sound=exists")
                continue
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        done += 1
        print(f"{sid}.sound={how}")
        print(f"{sid}.audio={pr.rel(dst)}")
    print(f"sounds={done}")
    return 0


# ---------------------------------------------------------------- upscale per project

def cmd_upscale_project(a):
    pr = P.Project(a.project)
    doc, shots = pr.shots(a.shot)
    check_chunk(a.chunk)
    target_w, target_h = project_size(doc)
    todo = []
    for s in shots:
        st = P.status(s)
        sid = s.get("id")
        if not st.get("clip"):
            if a.shot:
                raise P.Refused(f"shot {sid} has no chosen clip")
            continue
        if st.get("verdict") != "ship":
            if a.shot:
                raise P.Refused(f"shot {sid} has not passed the judge (verdict {st.get('verdict')}); upscale only clips judged ship")
            print(f"{sid}.skipped=verdict {st.get('verdict')}")
            continue
        todo.append(s)
    if not todo:
        raise P.Refused("no chosen clip has passed the judge (status.verdict ship)")
    tpl = seedvr2_template(a.model)
    for s in todo:
        sid = s.get("id")
        clip = pr.path(P.status(s)["clip"])
        pb = M.probe(clip) or {}
        mult = a.mult
        if mult is None:
            mult = round(min(4.0, max(1.0, target_h / pb["height"])), 4) if pb.get("height") else 2.0
        meta, _ = comfy.load_template(os.path.join(WORKFLOWS, tpl))
        chunk = uniform_chunk(a.chunk or meta["defaults"]["chunk"], pb.get("frames"))
        params = {"mult": mult, "chunk": chunk, "seed": a.seed, "color": a.color}
        if a.dry_run:
            print(json.dumps({"shot": sid, "template": tpl, "params": params, "clip": pr.rel(clip)}, indent=2))
            continue
        d = pr.take_dir(sid)
        fd, tmp = tempfile.mkstemp(prefix=".up-partial-", suffix=".mp4", dir=d)
        os.close(fd)
        os.remove(tmp)
        try:
            opts = {"url": a.url, "start": a.start, "need_gb": a.need_gb, "lock_timeout": a.lock_timeout,
                    "settle": a.settle, "timeout": a.timeout}
            res = B.comfy_generate(os.path.join(WORKFLOWS, tpl), params, {"video": clip}, tmp, opts)
            old_js = os.path.splitext(clip)[0] + ".json"
            side = M.read_json(old_js) if os.path.isfile(old_js) else {"shot_id": sid, "kind": "clip", "ai_generated": True}
            side = {k: v for k, v in side.items() if k not in ("trims", "path", "take")}
            meas = measured(tmp, {"size": (0, 0), "seconds": side.get("seconds") or 0}, side.get("frames"))
            side.update({"source": pr.rel(clip), "size": meas["size"], "frames": meas["frames"], "fps": meas["fps"],
                         "upscale": {"model": f"seedvr2-{a.model}", "mult": mult, "chunk": chunk, "color": a.color,
                                     "elapsed_s": res["seconds"]}})
            n, rel = store_take(pr, sid, tmp, side, prefix="up")
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        pr.update_shot(sid, lambda s2, rel=rel: P.status(s2).__setitem__("clip", rel))
        print(f"{sid}.clip={rel}")
    return 0


# ---------------------------------------------------------------- bench

def cmd_bench(a):
    names = [n.strip() for n in a.backends.split(",")] if a.backends else list(B.GENERATORS)
    for n in names:
        if B.get(n).name not in B.GENERATORS:
            raise P.BadUsage(f"bench times clip backends: {', '.join(B.GENERATORS)}")
    out_dir = os.path.abspath(a.out_dir or f"local-video-bench-{stamp()}")
    out = os.path.abspath(a.out or os.path.join(out_dir, "bench.json"))
    if os.path.exists(out):
        raise P.Refused(f"{out} exists; pass another --out")
    os.makedirs(out_dir, exist_ok=True)
    still = a.still
    if not still:
        still = os.path.join(out_dir, "bench-still.png")
        if not os.path.exists(still):
            M.test_still(still)
    elif not os.path.isfile(still):
        raise P.BadUsage(f"no such still: {still}")
    still = os.path.abspath(still)
    mem = M.memory()
    machine = {"total_gb": mem.get("total_gb"), "free_gb_at_start": mem.get("free_gb"), "platform": sys.platform}
    if sys.platform == "darwin":
        for key, sysk in (("model", "hw.model"), ("chip", "machdep.cpu.brand_string")):
            try:
                machine[key] = subprocess.run(["sysctl", "-n", sysk], capture_output=True, text=True, timeout=10).stdout.strip()
            except (OSError, subprocess.SubprocessError):
                pass
    rows = []
    a.need_gb = None
    a.url = None
    a.start = False
    a.steps = None
    a.lora = None
    a.lora_strength = None
    a.ltx_mode = None
    for n in names:
        b = B.get(n)
        f = b.find()
        if not f["found"]:
            rows.append({"backend": n, "installed": False, "note": f.get("note")})
            continue
        size = B.default_size(n)
        secs = a.seconds if b.kind != "still-motion" else min(a.seconds, 5.0)
        req = {"still": still, "last": None, "prompt": "The subject turns its head slowly toward the camera. Static locked-off camera. "
               "Movement at natural real-time speed, not slow motion, steady, purposeful energy.", "size": size, "seconds": secs,
               "seed": a.seed, "steps": None, "lora": None, "lora_strength": None, "keep_audio": True, "move": "push_in", "mode": None}
        dst = os.path.join(out_dir, f"bench-{n}.mp4")
        if os.path.exists(dst):
            dst = os.path.join(out_dir, f"bench-{n}-{stamp()}.mp4")
        row = {"backend": n, "installed": True, "model": b.model_label(req), "size": list(size), "seconds_of_video": secs,
               "steps": b.default_steps}
        try:
            if n == "h3":
                with M.PsSampler(r"comfy") as ps:
                    res = run_backend(a, b, req, dst)
                res["peak_gb"] = ps.peak_gb
                row["peak_source"] = "ps (ComfyUI process RSS)"
            else:
                res = run_backend(a, b, req, dst)
                row["peak_source"] = "/usr/bin/time -l" if res.get("peak_gb") else None
            meas = measured(dst, req, None)
            row.update({"ok": True, "seconds": res["seconds"], "peak_gb": res.get("peak_gb"), "frames": meas["frames"],
                        "clip": dst, "seconds_per_video_second": round(res["seconds"] / max(0.1, meas["seconds"] or secs), 1)})
        except (comfy.ComfyError, B.BackendError, P.ProjectError, M.ToolMissing, RuntimeError) as e:
            row.update({"ok": False, "error": str(e)})
        rows.append(row)
        print(f"{n}.seconds={row.get('seconds')}")
        print(f"{n}.peak_gb={row.get('peak_gb')}")
    table = {"version": 1, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "machine": machine, "still": still, "results": rows}
    if os.path.exists(out):
        raise P.Refused(f"{out} appeared while the bench ran; pass another --out")
    M.write_json(out, table)
    print(f"bench={out}")
    return 0


# ---------------------------------------------------------------- main

def main(argv):
    a = build_parser().parse_args(argv)
    try:
        if getattr(a, "name", None) and (a.name in (".", "..") or "/" in a.name or "\\" in a.name):
            raise comfy.Usage("--name must be a file name, not a path")
        if a.cmd in ("i2v", "t2v"):
            return cmd_gen(a)
        if a.cmd == "upscale":
            if a.project and a.video:
                raise comfy.Usage("give --video or --project, not both")
            return cmd_upscale(a)
        if a.cmd == "kenburns":
            return cmd_kenburns(a)
        return {"doctor": cmd_doctor, "prompt": cmd_prompt, "takes": cmd_takes, "trim": cmd_trim,
                "lipsync": cmd_lipsync, "sound": cmd_sound, "bench": cmd_bench}[a.cmd](a)
    except (comfy.ComfyError, B.BackendError, P.ProjectError) as e:
        log(f"error: {e}")
        return e.code
    except M.ToolMissing as e:
        log(f"error: {e}")
        return 4
    except (RuntimeError, OSError, ValueError) as e:
        log(f"error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
