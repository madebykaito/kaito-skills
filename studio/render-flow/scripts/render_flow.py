#!/usr/bin/env python3
"""Run a local render kit and finish its picture in a Reel project."""
import argparse
from collections import Counter
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

STUDIO = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get("RENDER_KITS_ROOT", STUDIO.parent)).resolve()
TOLERANCE_MS = 100


def fail(message, code=1):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(code)


def read(path):
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        raise ValueError(f"{path.name}: {e}") from e
    if not isinstance(doc, dict):
        raise ValueError(f"{path.name}: expected an object")
    return doc


def write(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        json.dump(doc, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")
    os.replace(f.name, path)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def problem(m):
    if m.get("engine") == "cloud" or m.get("accounts"):
        return "cloud or paid kit refused"
    if m.get("engine") == "prompt":
        return "prompt guide has no renderer"
    if type(m.get("version")) is not int or m["version"] != 1:
        return "expected manifest version 1"
    if m.get("engine") not in ("blender", "three", "canvas", "python"):
        return "missing or unsupported engine"
    if m.get("voice") not in ("none", "builtin", "external"):
        return "missing or invalid voice"
    for key in ("use", "story", "render", "look"):
        if not text(m.get(key)):
            return f"missing {key}"
    if len(m["use"]) > 60 or len(m["use"].splitlines()) != 1:
        return "invalid use line"
    for key in ("fits", "needs", "accounts"):
        if not isinstance(m.get(key), list) or not all(map(text, m[key])):
            return f"invalid {key} list"
    if not m["fits"] or not re.fullmatch(r"\d+:\d+", str(m.get("aspect"))):
        return "missing fits or invalid aspect"
    for key in ("setup", "draft", "voice_in"):
        if key not in m or (m[key] is not None and not text(m[key])):
            return f"expected {key} or null"
    proof = m.get("proof")
    if not isinstance(proof, dict) or not all(text(proof.get(k)) for k in ("cmd", "out")):
        return "missing proof command or output"


def kits(name=None):
    for path in sorted(ROOT.glob("render-*/*/render.json"), key=lambda p: p.parent.name):
        folder = path.parent
        if name is not None and folder.name != name:
            continue
        if folder.parent.name not in ("render-2d", "render-3d") or "render-cloud" in path.resolve().parts:
            if name is not None:
                fail(f"{name}: cloud or unsupported bundle refused", 3)
            continue
        try:
            m = read(path)
            reason = problem(m)
        except ValueError as e:
            reason = str(e)
        if reason:
            msg = f"{folder.name} not ready: {reason}"
            if name is not None:
                fail(msg, 3)
            print(f"skip: {msg}", file=sys.stderr)
            continue
        yield folder, m


def kit(name):
    if text(name):
        for item in kits(name):
            return item
    fail(f"unknown kit: {name}", 3)


def listing(a):
    rows = []
    for folder, m in kits():
        if (a.engine and m["engine"] != a.engine) or (a.fits and a.fits not in m["fits"]):
            continue
        row = {"name": folder.name, **{k: m[k] for k in ("use", "engine", "fits", "look", "voice")}}
        rows.append(row)
        if not a.json:
            print(" ".join(f"{k}={','.join(v) if isinstance(v, list) else v}" for k, v in row.items()))
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))


def story(m):
    # 'story' is prose. Keep its template instructions intact and choose a local filename.
    first = re.split(r"\b(?:copy|from|see)\b|[:;(]", m["story"], maxsplit=1)[0]
    match = re.search(r"[\w-]+\.(?:json|js|mjs|py|html|ts|tsx|yaml|txt|md)\b", first)
    return Path("scene") / (match.group() if match else "story.json")


def pick(p, name):
    folder, m = kit(name)
    (p / "scene").mkdir(parents=True, exist_ok=True)
    write(p / "render/kit.json", {"kit": name, "story": str(story(m))})
    print(f"kit={name}\nstory={story(m)}\ntemplate={m['story']}\nfolder={folder}")
    for key in ("setup", "render", "draft", "voice", "voice_in"):
        print(f"{key}={m[key] or 'none'}")


def selected(p):
    path = p / "render/kit.json"
    if not path.is_file():
        fail("run pick --kit first", 3)
    return kit(read(path).get("kit"))


def positive(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def storyboard(p):
    lines = read(p / "lines.json").get("lines")
    scenes = read(p / "storyboard.json").get("scenes")
    if not isinstance(lines, list) or not all(isinstance(x, dict) and text(x.get("id")) for x in lines):
        raise ValueError("lines.json needs lines with ids")
    ids = {x["id"] for x in lines}
    if len(ids) != len(lines):
        raise ValueError("duplicate line id in lines.json")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("storyboard.json needs a nonempty scenes list")
    covered, seen, total = Counter(), set(), 0
    for i, s in enumerate(scenes, 1):
        if not isinstance(s, dict) or not text(s.get("id")) or s["id"] in seen:
            raise ValueError(f"scene {i} needs a unique id")
        seen.add(s["id"])
        if not isinstance(s.get("line_ids"), list) or not all(map(text, s["line_ids"])):
            raise ValueError(f"scene {i} needs a line_ids list")
        covered.update(s["line_ids"])
        if not text(s.get("visual")) or not isinstance(s.get("on_screen_text"), str):
            raise ValueError(f"scene {i} needs a visual and an on_screen_text string")
        if type(s.get("duration_ms")) is not int or s["duration_ms"] <= 0:
            raise ValueError(f"scene {i} needs positive whole duration_ms")
        total += s["duration_ms"]
    bad = sorted(k for k in ids | covered.keys() if k not in ids or covered[k] != 1)
    if bad:
        raise ValueError("cover each line exactly once, with no unknown ids: " + ", ".join(bad))
    path = p / "voice/parts.json"
    if path.exists():
        parts = read(path)
        duration = parts.get("duration")
        if duration is None and isinstance(parts.get("lines"), list):
            ends = [x.get("clip_end") for x in parts["lines"] if isinstance(x, dict)]
            if ends and all(map(positive, ends)):
                duration = max(ends)
        if not positive(duration):
            raise ValueError("voice/parts.json needs a positive duration or clip_end times")
        if abs(total - round(duration * 1000)) > TOLERANCE_MS:
            raise ValueError(f"storyboard {total} ms differs from voice {duration} s by over {TOLERANCE_MS} ms")
    return total


def probe(path, exe):
    result = subprocess.run([exe, "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                            stdout=subprocess.PIPE)
    if result.returncode:
        fail(f"ffprobe failed on {path.name}")
    try:
        doc = json.loads(result.stdout)
        video = next(s for s in doc["streams"] if s.get("codec_type") == "video")
        size = [int(video["width"]), int(video["height"])]
        rate = video.get("avg_frame_rate")
        if rate in (None, "0/0", "0"):
            rate = video["r_frame_rate"]
        fps = float(Fraction(rate))
        duration = float(doc.get("format", {}).get("duration") or video["duration"])
        if not all(map(positive, [*size, fps, duration])):
            raise ValueError()
    except (ValueError, TypeError, KeyError, StopIteration, AttributeError, ZeroDivisionError):
        fail(f"ffprobe found no valid video, size, fps or duration in {path.name}")
    return {"resolution": size, "fps": fps, "duration": duration}


def link(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dest)
    except OSError:
        with dest.open("xb") as out, src.open("rb") as inp:
            shutil.copyfileobj(inp, out)


def takes(root):
    return sorted({int(x.group(1)) for f in root.glob("take-*")
                   if (x := re.fullmatch(r"take-(\d+)\.(?:mp4|json)", f.name))}, reverse=True)


def movie(out, m):
    files = [x for x in out.rglob("*.mp4") if x.is_file() and not x.is_symlink()]
    if len(files) == 1:
        return files[0]
    matches = [x for x in files if x.name == Path(m["proof"]["out"]).name]
    if len(matches) == 1:
        return matches[0]
    fail(f"expected one kit movie under {{out}}, found {len(files)}")


def render(p, draft):
    folder, m = selected(p)
    total = storyboard(p)
    src = p / story(m)
    if not src.is_file():
        fail(f"build {story(m)} first", 3)
    exe = os.environ.get("FFPROBE_BIN", "ffprobe")
    if not shutil.which(exe):
        fail(f"ffprobe not found: {exe}. Set FFPROBE_BIN", 4)
    plan = read(p / "shots.json") if (p / "shots.json").is_file() else {}
    root = p / "render"
    command = (m["draft"] if draft else None) or m["render"]
    # Only installed manifests supply shell code. Never interpolate a project path into it.
    cmd = command
    for key, var in (("story", "KIT_STORY"), ("out", "KIT_OUT")):
        token = "{" + key + "}"
        cmd = re.sub(r"""(["'])""" + re.escape(token) + r"""(/[^"'\s]*)?\1""",
                     lambda match: token + (match[2] or ""), cmd)
        cmd = cmd.replace(token, '"$' + var + '"')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        out = Path(tmp) / "out"
        out.mkdir()
        scene = shutil.copytree(src.parent, Path(tmp) / "scene")
        # Folder-based kits write intermediate frames alongside the story.
        target = scene if m.get("story_dir") or "{story}/" in command or m["story"].startswith("<story>/") else scene / src.name
        env = dict(os.environ, KIT_STORY=str(target), KIT_OUT=str(out), PYTHONDONTWRITEBYTECODE="1")
        start = time.monotonic()
        rc = subprocess.run(["sh", "-c", cmd], cwd=folder, env=env, stdout=sys.stderr).returncode
        if rc:
            fail(f"{folder.name} exited {rc}. Check setup and needs: {', '.join(m['needs'])}", 4 if rc == 127 else 1)
        elapsed = round(time.monotonic() - start, 3)
        video = movie(out, m)
        meta = probe(video, exe)
        n = max(takes(root), default=0) + 1
        while (root / f"takes/s01/clip-{n}.mp4").exists():
            n += 1
        dest = root / f"take-{n}.mp4"
        clip = root / f"takes/s01/clip-{n}.mp4"
        link(video, dest)
        link(dest, clip)
        write(dest.with_suffix(".json"), dict(meta, kit=folder.name, cmd=command, seconds=elapsed, draft=draft))
        # Let shot-judge see a whole film as a single clip, without changing the retimed shots.
        write(root / "shots.json", {"version": 1, "size": plan.get("size", meta["resolution"]),
              "fps": plan.get("fps", meta["fps"]), "duration_ms": total, "shots": [
                  {"id": "s01", "start_ms": 0, "duration_ms": total, "visual": {"type": "footage", "speaks": False},
                   "status": {"stage": "clip", "clip": str(clip.relative_to(root))}}]})
    print(f"take={dest}\nseconds={elapsed}\nduration={meta['duration']}")
    print(f"judge=clip --project {shlex.quote(str(root))} --shot s01 --take {n}")


def latest(p, name):
    root = p / "render"
    for n in takes(root):
        path = root / f"take-{n}.mp4"
        if path.is_file() and path.with_suffix(".json").is_file():
            meta = read(path.with_suffix(".json"))
            if meta.get("kit") == name:
                return path, meta, root / f"judge/s01/clip-{n}.json"
    return None, None, None


def finish(p):
    folder, m = selected(p)
    path, meta, judge = latest(p, folder.name)
    if not path or meta["draft"]:
        fail("render a full take first", 3)
    if judge.exists() and read(judge).get("verdict") == "block":
        fail("shot-judge blocked this take. Fix the scene and render again", 5)
    assemble = STUDIO / "reel-assemble/scripts/reel-assemble.py"
    if not assemble.is_file():
        fail("reel-assemble is not installed", 4)
    plan = read(p / "shots.json") if (p / "shots.json").is_file() else {}
    rel = path.relative_to(p)
    # An isolated edit view. reel-assemble owns the numbered finals, EDL and latest copies.
    with tempfile.TemporaryDirectory(dir=p) as temp:
        view = Path(temp)
        link(path, view / rel)
        for child in ("out", "captions"):
            (p / child).mkdir(exist_ok=True)
            (view / child).symlink_to(p / child, target_is_directory=True)
        if (p / "audio/bed.wav").is_file():
            link(p / "audio/bed.wav", view / "audio/bed.wav")
        voice = view / "voice/voice.wav"
        if m["voice"] == "builtin":
            # Feed kit speech to the same sidechain as a separate voiceover.
            voice.parent.mkdir()
            ff = os.environ.get("FFMPEG_BIN", "ffmpeg")
            if not shutil.which(ff):
                fail(f"ffmpeg not found: {ff}", 4)
            if subprocess.run([ff, "-v", "error", "-i", path, "-map", "0:a:0", "-ar", "48000", voice]).returncode:
                fail("could not extract builtin voice from the kit movie")
        elif (p / "voice/voice.wav").is_file():
            link(p / "voice/voice.wav", voice)
        shot = {"id": "s01", "start_ms": 0, "duration_ms": round(meta["duration"] * 1000),
                "status": {"stage": "clip", "clip": str(rel)}, "audio": {"keep_clip_audio": False}}
        write(view / "shots.json", {"size": plan.get("size", meta["resolution"]), "fps": plan.get("fps", meta["fps"]),
                                    "shots": [shot]})
        # This is a review copy. Only the person's final gate records approval.
        result = subprocess.run([sys.executable, assemble, "--project", view, "--allow-unapproved"],
                                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), stdout=subprocess.PIPE, text=True)
        print(result.stdout.replace(str(view), str(p)), end="")
        if result.returncode:
            raise SystemExit(result.returncode)
    print(f"review={p / 'out/final.mp4'}")


def status(p):
    if not (p / "lines.json").is_file():
        return "script", "run video-script lines"
    if not (p / "voice/parts.json").is_file():
        return "voice", "measure voiceover and retime shots"
    if not (p / "render/kit.json").is_file():
        return "storyboard", "pick a kit"
    folder, m = selected(p)
    try:
        storyboard(p)
    except ValueError as e:
        return "storyboard", str(e)
    if not (p / story(m)).is_file():
        return "scene-build", f"write {story(m)}"
    path, meta, judge = latest(p, folder.name)
    if not path:
        return "render", "render --draft"
    if any(x.stat().st_mtime_ns > path.stat().st_mtime_ns for x in (p / "scene").rglob("*") if x.is_file()):
        return "render", f"scene changed since {path.name}"
    if not judge.is_file():
        return "judge", f"run shot-judge clip on {path.name} in {p / 'render'}"
    if read(judge).get("verdict") == "block":
        return "scene-build", f"fix blocked {path.name}"
    if meta["draft"]:
        return "render", "review the draft and render at full size"
    edl = p / "out/edl.json"
    final = p / "out/final.mp4"
    if not final.is_file() or not edl.is_file() or read(edl)["shots"][0]["source"] != str(path.relative_to(p)):
        return "finish", "prepare music and captions, then finish"
    tracks = ["audio/bed.wav", "captions/captions.json"]
    if m["voice"] != "builtin":
        tracks.append("voice/voice.wav")
    if any((p / x).is_file() and (p / x).stat().st_mtime_ns > final.stat().st_mtime_ns for x in tracks):
        return "finish", "a track changed since the last edit"
    check = p / "judge/final.json"
    if not check.exists() or check.stat().st_mtime < final.stat().st_mtime:
        return "judge", "run shot-judge final"
    verdict = read(check).get("verdict")
    if verdict == "block":
        return "finish", "fix failed checks in judge/final.json before review"
    return "review", f"final verdict {verdict}. Check failures and ask for the person's gate"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("list", "pick", "storyboard", "render", "finish", "status"):
        s = sub.add_parser(name)
        s.add_argument("--project", type=Path, default=argparse.SUPPRESS)
        if name == "list":
            s.add_argument("--json", action="store_true")
            s.add_argument("--fits")
            s.add_argument("--engine")
        elif name == "pick":
            s.add_argument("--kit", required=True)
        elif name == "storyboard":
            s.add_argument("action", choices=["check"])
        elif name == "render":
            s.add_argument("--draft", action="store_true")
    a = parser.parse_args()
    if a.cmd == "list":
        return listing(a)
    if not a.project:
        parser.error("--project DIR is required")
    p = a.project.resolve()
    if a.cmd == "pick":
        pick(p, a.kit)
    elif a.cmd == "storyboard":
        print(f"storyboard=ok\nduration_ms={storyboard(p)}")
    elif a.cmd == "render":
        render(p, a.draft)
    elif a.cmd == "finish":
        finish(p)
    else:
        stage, why = status(p)
        print(f"next={stage}\nreason={why}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError, TypeError, OverflowError) as error:
        fail(str(error))
