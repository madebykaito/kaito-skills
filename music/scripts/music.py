#!/usr/bin/env python3
"""Instrumental music beds with ACE-Step through ComfyUI. Python 3 standard library only.

  music.py --style "warm lo-fi, soft keys" --seconds 30 --takes 3 --out-dir DIR [--lufs -20] [--fit 25]
  music.py --project DIR [--takes 3] [--take N] [--redo]
  music.py --finish in.wav --out bed.wav [--fit 25] [--lufs -20] [--fade-in 1] [--fade-out 2]

Each take gets its own style tags and seed, and is written as a 48 kHz stereo WAV with a sidecar JSON.
Runs through the shared ComfyUI client in local-video/scripts/comfy.py: one heavy model at a time,
/free before and after, refuses to start when free memory is below the need (exit 3).
Finishing (two-pass loudness to --lufs, fades, --fit to a length by trim or loop) runs with ffmpeg on a take
when --lufs, --fit or --project is given, and on any file with --finish.
Exit codes: 0 ok, 1 error, 2 usage, 3 needs a human decision (low memory, lock timeout), 4 not found (engine, ComfyUI, ffmpeg).
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(os.path.dirname(HERE), "workflows", "acestep_instrumental.json")
SAMPLE_RATE = 48000

# Style modifiers added to the base style, one per take, in order. Twelve takes is the cap, so none repeats.
VARIANTS = [
    "",
    "warm analog pads, soft felt piano, slow and spacious",
    "plucked strings, light percussion, airy and hopeful",
    "deep sub bass, ambient textures, slowly evolving",
    "acoustic guitar, brushed drums, organic and warm",
    "mellow electric piano, lo-fi drums, relaxed groove",
    "cinematic strings, gentle swells, subtle low drums",
    "soft synth arpeggios, warm bass, dreamy and slow",
    "kalimba and marimba, light shakers, playful",
    "dusty piano, upright bass, soft brushed snare, late night",
    "glassy bells, wide reverb, minimal and calm",
    "warm cello, sparse piano, tender and reflective",
]
SEED_STEP = 7919


def _load_comfy():
    here = os.path.join(os.path.dirname(os.path.dirname(HERE)), "local-video", "scripts")
    kaito = os.environ.get("KAITO_HOME") or os.path.join(os.path.expanduser("~"), ".kaito")
    for d in (here, os.path.join(kaito, "store", "local-video", "scripts")):
        if os.path.isfile(os.path.join(d, "comfy.py")):
            sys.path.insert(0, d)
            import comfy
            return comfy
    print("error: music needs the local-video skill (its scripts/comfy.py). Install both skills.", file=sys.stderr)
    sys.exit(4)


comfy = _load_comfy()


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def plan_takes(style, takes, seed, bpm, key, variants=None):
    pool = variants or VARIANTS
    if len(pool) < takes:
        raise comfy.Usage(f"--variants has {len(pool)} styles for {takes} takes; give at least one per take")
    out = []
    for i in range(takes):
        mod = pool[i % len(pool)]
        tags = ", ".join(x for x in (style, mod, "instrumental, no vocals") if x)
        out.append({"take": i + 1, "tags": tags, "style_variant": mod, "seed": seed + i * SEED_STEP, "bpm": bpm, "key": key})
    return out


def wav_info(path):
    try:
        with wave.open(path, "rb") as w:
            return {"sample_rate": w.getframerate(), "channels": w.getnchannels(), "width": w.getsampwidth(), "seconds": round(w.getnframes() / float(w.getframerate()), 2)}
    except (wave.Error, EOFError):
        return None


def to_wav48(src, dst):
    """48 kHz stereo 16-bit WAV. A file that already is one is copied."""
    info = wav_info(src)
    if info and info["sample_rate"] == SAMPLE_RATE and info["channels"] == 2 and info["width"] == 2:
        shutil.copyfile(src, dst)
        return
    if not shutil.which("ffmpeg"):
        raise comfy.Missing("ffmpeg is not installed (brew install ffmpeg); it converts ACE-Step's FLAC to a 48 kHz WAV")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le", dst], capture_output=True, text=True)
    if r.returncode != 0:
        raise comfy.ComfyError("ffmpeg failed: " + r.stderr.strip()[-600:])


DEFAULT_STYLE = "calm instrumental bed, soft pads"
BED_LUFS = -20.0


def ffmpeg_bin():
    ff = os.environ.get("FFMPEG_BIN", "ffmpeg")
    if not shutil.which(ff):
        raise comfy.Missing("ffmpeg is not installed (brew install ffmpeg); it levels, fades and fits the bed")
    return ff


def ff_run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise comfy.ComfyError("ffmpeg failed: " + r.stderr.strip()[-600:])
    return r


def audio_seconds(path):
    info = wav_info(path)
    if info:
        return info["seconds"]
    probe = os.environ.get("FFPROBE_BIN", "ffprobe")
    r = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise comfy.ComfyError(f"cannot read the length of {path}")


def measure(ff, path, lufs, tp):
    """First loudnorm pass. None when the file is silent or too short to measure."""
    r = subprocess.run([ff, "-hide_banner", "-nostats", "-i", path, "-af",
                        f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        vals = {k: float(m[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}
    except (ValueError, KeyError):
        return None
    return vals if all(math.isfinite(v) for v in vals.values()) else None


def finish(src, dst, fit=None, lufs=BED_LUFS, tp=-2.0, fade_in=1.0, fade_out=2.0):
    """Fit to a length (trim, or loop a short take), fade in and out, then two-pass loudness. Returns a summary."""
    ff = ffmpeg_bin()
    length = audio_seconds(src)
    target = fit or length
    if target <= 0:
        raise comfy.Usage("the bed must be longer than zero seconds")
    fade_in = min(fade_in, target / 3)
    fade_out = min(fade_out, target / 3)
    stage = dst + ".fit.wav"
    loop = ["-stream_loop", "-1"] if fit and fit > length else []
    af = (f"afade=t=in:d={fade_in:.3f},afade=t=out:st={max(target - fade_out, 0):.3f}:d={fade_out:.3f}")
    try:
        ff_run([ff, "-v", "error", "-y", *loop, "-i", src, "-t", f"{target:.3f}", "-af", af,
                "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le", stage])
        base = f"loudnorm=I={lufs}:TP={tp}:LRA=11"
        m = measure(ff, stage, lufs, tp)
        if m:
            base += (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
                     f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        tmp = dst + ".part.wav"
        ff_run([ff, "-v", "error", "-y", "-i", stage, "-af", base, "-ar", str(SAMPLE_RATE), "-ac", "2",
                "-c:a", "pcm_s16le", tmp])
        os.replace(tmp, dst)
    finally:
        for f in (stage, dst + ".part.wav"):
            if os.path.exists(f):
                os.unlink(f)
    return {"lufs_target": lufs, "true_peak_target": tp, "fit_seconds": fit, "looped": bool(loop),
            "fade_in": round(fade_in, 3), "fade_out": round(fade_out, 3),
            "measured_lufs": round(m["input_i"], 2) if m else None, "seconds": round(target, 3)}


def write_json(path, data):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=d)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, path)


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise comfy.Usage(f"cannot read {path}: {e}")


def project_length(shots):
    """Seconds the piece runs: the end of the last shot, else the planned duration."""
    ends = [(s.get("start_ms") or 0) + (s.get("duration_ms") or 0) for s in shots.get("shots", []) if isinstance(s, dict)]
    ms = max(ends) if ends and max(ends) > 0 else shots.get("duration_ms")
    if not isinstance(ms, (int, float)) or ms <= 0:
        raise comfy.Usage("shots.json gives no length (no shot times and no duration_ms)")
    return ms / 1000.0


def project_style(proj):
    """Style tags from the brief's feel and the look's market position, under a plain bed."""
    bits = [DEFAULT_STYLE]
    brief = read_json(os.path.join(proj, "brief.json")) if os.path.isfile(os.path.join(proj, "brief.json")) else {}
    look = read_json(os.path.join(proj, "look.json")) if os.path.isfile(os.path.join(proj, "look.json")) else {}
    if isinstance(brief.get("feel"), str) and brief["feel"].strip():
        bits.append(brief["feel"].strip())
    tier = ((look.get("market") or {}).get("position") or {}).get("tier")
    if isinstance(tier, str) and tier.strip():
        bits.append(f"{tier.strip()} brand, understated")
    return ", ".join(bits)


TAKE_RE = re.compile(r"^bed-take(\d+)\.wav$")


def existing_takes(d):
    if not os.path.isdir(d):
        return []
    return sorted(int(m.group(1)) for m in (TAKE_RE.match(f) for f in os.listdir(d)) if m)


def choose_bed(proj, take, redo):
    src = os.path.join(proj, "audio", "music", f"bed-take{take}.wav")
    if not os.path.isfile(src):
        raise comfy.Usage(f"no take {take}: {src} does not exist")
    dst = os.path.join(proj, "audio", "bed.wav")
    if os.path.exists(dst):
        if not redo:
            raise comfy.NeedsDecision(f"{dst} exists; pass --redo to move it aside and choose again")
        n = 1
        while os.path.exists(os.path.join(proj, "audio", f"bed.prev-{n}.wav")):
            n += 1
        os.rename(dst, os.path.join(proj, "audio", f"bed.prev-{n}.wav"))
    tmp = dst + ".part"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)
    return dst


def build_parser():
    ap = argparse.ArgumentParser(prog="music.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--style", help=f"base style tags, comma separated (default \"{DEFAULT_STYLE}\", or from the brief and look with --project)")
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--takes", type=int, help="how many beds (default 1); each gets its own style tags and seed")
    ap.add_argument("--variants", help="your own per-take style additions, separated by |; replaces the built-in list")
    ap.add_argument("--bpm", type=int, default=66)
    ap.add_argument("--key", default="D minor")
    ap.add_argument("--seed", type=int, default=7, help="seed of take 1; later takes add %d each" % SEED_STEP)
    ap.add_argument("--steps", type=int, help="sampler steps (template default 8)")
    ap.add_argument("--out-dir", default="music-out")
    ap.add_argument("--name", default="music", help="file name stem: <name>-take1.wav")
    ap.add_argument("--url", help="ComfyUI base URL (default: COMFY_URL, else ports 8188, 8189, 8288)")
    ap.add_argument("--start", action="store_true", help="open Comfy Desktop if no ComfyUI answers (macOS)")
    ap.add_argument("--need-gb", type=float, help="free memory the run needs; below it the run is refused (exit 3)")
    ap.add_argument("--timeout", type=float, default=1800, help="seconds to wait for each take")
    ap.add_argument("--lock-timeout", type=float, default=3600)
    ap.add_argument("--settle", type=float, default=3.0)
    ap.add_argument("--dry-run", action="store_true", help="print the planned takes as JSON and stop")
    ap.add_argument("--project", help="project folder: length from shots.json, style from brief and look, takes in audio/music/")
    ap.add_argument("--take", type=int, help="with --project: copy this finished take to audio/bed.wav")
    ap.add_argument("--redo", action="store_true", help="with --take: move an earlier audio/bed.wav aside")
    ap.add_argument("--finish", metavar="WAV", help="finish an existing file (no generation); needs --out")
    ap.add_argument("--out", help="output of --finish")
    ap.add_argument("--lufs", type=float, help=f"integrated loudness target (default {BED_LUFS} for a bed)")
    ap.add_argument("--tp", type=float, default=-2.0, help="true peak ceiling in dBTP")
    ap.add_argument("--fit", type=float, help="trim or loop to this many seconds, with the fade-out at the end")
    ap.add_argument("--fade-in", type=float, default=1.0)
    ap.add_argument("--fade-out", type=float, default=2.0)
    return ap


def main(argv):
    a = build_parser().parse_args(argv)
    try:
        if a.fit is not None and not 1 <= a.fit <= 600:
            raise comfy.Usage("--fit must be between 1 and 600 seconds")
        if a.fade_in < 0 or a.fade_out < 0:
            raise comfy.Usage("fades must not be negative")
        if a.finish:
            if not a.out:
                raise comfy.Usage("--finish needs --out")
            if not os.path.isfile(a.finish):
                raise comfy.Usage(f"not found: {a.finish}")
            if os.path.exists(a.out):
                raise comfy.NeedsDecision(f"{a.out} exists; choose another --out")
            res = finish(a.finish, a.out, a.fit, BED_LUFS if a.lufs is None else a.lufs, a.tp, a.fade_in, a.fade_out)
            print(f"out={a.out}")
            for k in ("seconds", "measured_lufs", "lufs_target", "looped"):
                print(f"{k}={res[k]}")
            return 0
        offset = 0
        if a.project:
            proj = os.path.abspath(a.project)
            if not os.path.isfile(os.path.join(proj, "shots.json")):
                raise comfy.Usage(f"{proj} has no shots.json")
            if a.take is not None and a.takes is None:  # choose only, no generation
                print(f"bed={choose_bed(proj, a.take, a.redo)}")
                return 0
            a.fit = a.fit or project_length(read_json(os.path.join(proj, "shots.json")))
            a.seconds = float(min(240, max(5, math.ceil(a.fit) + 1)))
            a.style = a.style or project_style(proj)
            a.out_dir = os.path.join(proj, "audio", "music")
            a.name = "bed"
            offset = existing_takes(a.out_dir)[-1] if existing_takes(a.out_dir) else 0  # new takes never overwrite
        a.style = a.style or DEFAULT_STYLE
        a.takes = 1 if a.takes is None else a.takes
        finishing = bool(a.project or a.lufs is not None or a.fit)
        if not a.name or a.name in (".", "..") or "/" in a.name or "\\" in a.name:
            raise comfy.Usage("--name must be a file name, not a path")
        if not 5 <= a.seconds <= 240:
            raise comfy.Usage("--seconds must be between 5 and 240")
        if not 1 <= a.takes <= 12:
            raise comfy.Usage("--takes must be between 1 and 12")
        if offset + a.takes > 12:
            raise comfy.Usage(f"the project already has {offset} takes; at most 12 in all")
        variants = [v.strip() for v in a.variants.split("|")] if a.variants else None
        if variants and offset:
            variants = [""] * offset + variants  # a new run's own variants apply to its new takes
        takes = plan_takes(a.style, offset + a.takes, a.seed, a.bpm, a.key, variants)[offset:]
        meta, _ = comfy.load_template(TEMPLATE)
        need = comfy.need_gb_for(meta, a.need_gb)
        if a.dry_run:
            print(json.dumps({"seconds": a.seconds, "need_gb": need, "takes": takes, "fit": a.fit}, indent=1))
            return 0
        log("licence: ACE-Step weights are published under an open licence by ACE Studio; check the model card of the checkpoint you use before commercial work.")
        os.makedirs(a.out_dir, exist_ok=True)
        if finishing:
            ffmpeg_bin()  # before any model time is spent
        t0 = time.time()

        def preflight(c):
            comfy.resolve_models(c, meta, comfy.coerce(meta, {}))

        results = []
        with comfy.heavy_session(a.url, a.start, need, a.lock_timeout, a.settle, preflight) as c:
            for t in takes:  # the model stays loaded between takes
                log(f"take {t['take']} of {len(takes)}: seed {t['seed']}, {t['tags']}")
                params = {"tags": t["tags"], "seed": t["seed"], "seconds": a.seconds, "bpm": a.bpm, "key": a.key,
                          "steps": a.steps, "prefix": f"audio/{a.name}-take{t['take']}"}
                params = {k: v for k, v in params.items() if v is not None}
                tmp = tempfile.mkdtemp(prefix=".dl-", dir=a.out_dir)
                t1 = time.time()
                res = comfy.run_template(c, TEMPLATE, params, tmp, a.timeout)
                src = next((f["path"] for f in res["files"] if f["kind"] == "audio"), None)
                if not src:
                    raise comfy.ComfyError("ComfyUI finished but returned no audio file")
                dst = os.path.join(a.out_dir, f"{a.name}-take{t['take']}.wav")
                done = None
                if finishing:
                    raw = os.path.join(tmp, "raw48.wav")
                    to_wav48(src, raw)
                    done = finish(raw, dst, a.fit, BED_LUFS if a.lufs is None else a.lufs, a.tp, a.fade_in, a.fade_out)
                else:
                    to_wav48(src, dst)
                shutil.rmtree(tmp, ignore_errors=True)
                info = wav_info(dst) or {}
                side = {"tool": "music", "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "engine": "acestep", "model": "ace_step_1.5_turbo",
                        "take": t["take"], "tags": t["tags"], "style_variant": t["style_variant"], "base_style": a.style, "seed": t["seed"],
                        "bpm": a.bpm, "key": a.key, "seconds_requested": a.seconds, "steps": res["params"].get("steps"),
                        "output": os.path.basename(dst), **info, "seconds_elapsed": round(time.time() - t1, 1), "comfy": c.base,
                        "vocals": False}
                if done:
                    side["finish"] = done
                write_json(dst[:-4] + ".json", side)
                print(f"take{t['take']}={dst}")
                results.append(dst)
        print(f"seconds={round(time.time() - t0, 1)}")
        if a.project:
            pick = a.take if a.take is not None else (takes[0]["take"] if len(takes) == 1 and offset == 0 else None)
            if pick is not None:
                print(f"bed={choose_bed(proj, pick, a.redo)}")
            else:
                print("bed=none (listen, then run again with --take N)")
        return 0
    except comfy.ComfyError as e:
        log(f"error: {e}")
        return e.code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
