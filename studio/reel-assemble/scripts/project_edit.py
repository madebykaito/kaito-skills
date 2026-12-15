"""The --project edit of reel-assemble: shots.json in, out/final-<n>.mp4, out/final.mp4 and out/edl.json out.

Python 3 standard library; ffmpeg and ffprobe through FFMPEG_BIN and FFPROBE_BIN; on-screen text drawn by
headless Chrome through the captions skill (CHROME).
"""
import contextlib
import importlib.util
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace

TRANSITIONS = ("cut", "fade", "dissolve")
WORD_PAD, WORD_SHIFT_MAX = 0.03, 0.2  # a cut keeps 30 ms clear of a word and moves at most 200 ms to get there
AUDIO_FADE = 0.03  # 30 ms fade on every piece of clip sound and effect at its cut
CAMERA_MOVES = ("push_in", "pull_out", "pan_left", "pan_right", "tilt_up", "tilt_down")


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def ff():
    exe = os.environ.get("FFMPEG_BIN", "ffmpeg")
    if not shutil.which(exe):
        raise Fail(f"ffmpeg not found ({exe}). Install ffmpeg (brew install ffmpeg) or set FFMPEG_BIN.", 4)
    return exe


def probe_bin():
    exe = os.environ.get("FFPROBE_BIN", "ffprobe")
    if not shutil.which(exe):
        raise Fail(f"ffprobe not found ({exe}). Install ffmpeg or set FFPROBE_BIN.", 4)
    return exe


def run(cmd, binary=False):
    r = subprocess.run(cmd, capture_output=True, text=not binary)
    if r.returncode:
        err = r.stderr if not binary else r.stderr.decode("utf-8", "replace")
        raise Fail(f"{os.path.basename(cmd[0])} failed: {err.strip()[-1500:]}")
    return r


def read_json(path, what, required=True):
    if not path.is_file():
        if required:
            raise Fail(f"{what} not found: {path}", 2)
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read {what}: {e}", 2)


def write_json(path, data):
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, path)


def nin(inputs):
    """The ffmpeg index the next -i will get."""
    return sum(1 for x in inputs if x == "-i")


def media(proj, rel, what):
    """A path from a project JSON: relative, inside the project, a regular file (no link out)."""
    if not isinstance(rel, str) or not rel:
        raise Fail(f"{what}: missing path", 2)
    p = pathlib.Path(rel)
    if p.anchor or ".." in p.parts:
        raise Fail(f"{what}: {rel} must be a relative path inside the project", 2)
    full = (proj / p).resolve()
    if proj not in full.parents or not full.is_file():
        raise Fail(f"{what}: {rel} is not a file inside the project", 2)
    return str(full)


def load_captions_module():
    here = pathlib.Path(__file__).resolve().parents[2]
    kh = pathlib.Path(os.environ.get("KAITO_HOME") or pathlib.Path.home() / ".kaito")
    for d in (here / "captions" / "scripts", kh / "store" / "captions" / "scripts"):
        f = d / "captions.py"
        if f.is_file():
            spec = importlib.util.spec_from_file_location("kaito_captions", f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise Fail("on-screen text needs the captions skill (captions/scripts/captions.py). Install it.", 4)


# ---- measurements ----

def mean_rgb(path, at=None):
    """Mean colour of a picture (or one frame of a clip), from a 1x1 area scale."""
    cmd = [ff(), "-v", "error"] + (["-ss", f"{at:.3f}"] if at else []) + ["-i", path, "-frames:v", "1", "-vf",
           "scale=1:1:flags=area,format=rgb24", "-f", "rawvideo", "-"]
    out = run(cmd, binary=True).stdout
    if len(out) < 3:
        raise Fail(f"could not measure the colour of {path}")
    return out[0], out[1], out[2]


def media_seconds(path):
    r = run([probe_bin(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def has_audio(path):
    r = run([probe_bin(), "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path])
    return bool(r.stdout.strip())


def loudnorm_two_pass(path, lufs, tp):
    base = f"loudnorm=I={lufs}:TP={tp}:LRA=11"
    r = subprocess.run([ff(), "-hide_banner", "-nostats", "-i", path, "-af", base + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        vals = [float(m[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")]
    except (ValueError, KeyError):
        return base, None
    if not all(math.isfinite(v) for v in vals):
        return base, None
    return (f"{base}:measured_I={vals[0]}:measured_TP={vals[1]}:measured_LRA={vals[2]}:"
            f"measured_thresh={vals[3]}:offset={vals[4]}:linear=true"), vals[0]


def ebur128(path):
    """Integrated loudness, loudness range and true peak, as ffmpeg's ebur128 filter reports them."""
    r = subprocess.run([ff(), "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr[r.stderr.rfind("Summary:"):] if "Summary:" in r.stderr else ""
    def grab(pat):
        m = re.search(pat, txt)
        return float(m.group(1)) if m else None
    return {"lufs": grab(r"I:\s+(-?[\d.]+|-inf) LUFS"), "lra": grab(r"LRA:\s+(-?[\d.]+) LU"),
            "true_peak": grab(r"Peak:\s+(-?[\d.]+|-inf) dBFS")}


# ---- the plan ----

def frames(ms, fps):
    return int(round(ms * fps / 1000.0))


def plan(proj, doc, a, words):
    fps = doc.get("fps") or 24
    if not isinstance(fps, (int, float)) or not 1 <= fps <= 120:
        raise Fail("shots.json fps must be a number from 1 to 120", 2)
    shots = [s for s in doc.get("shots", []) if isinstance(s, dict)]
    if not shots:
        raise Fail("shots.json has no shots", 2)
    for s in shots:
        if not isinstance(s.get("start_ms"), (int, float)) or not isinstance(s.get("duration_ms"), (int, float)) \
                or s["duration_ms"] <= 0:
            raise Fail(f"shot {s.get('id')}: start_ms and a positive duration_ms are needed", 2)
    shots.sort(key=lambda s: s["start_ms"])
    not_ok = [str(s.get("id")) for s in shots if (s.get("status") or {}).get("stage") != "approved"]
    if not_ok and not a.allow_unapproved:
        raise Fail(f"shots not approved: {', '.join(not_ok)}. Approve them in shot-judge, or pass --allow-unapproved "
                   "for a draft cut.", 3)
    starts = [frames(s["start_ms"], fps) for s in shots]
    last_end = frames(shots[-1]["start_ms"] + shots[-1]["duration_ms"], fps)
    planned = list(starts)
    moved = 0
    if words and not a.no_word_guard:
        for i in range(1, len(starts)):
            f = guard_cut(starts[i], fps, words)
            if f != starts[i]:
                moved += 1
                starts[i] = f
    bounds = starts + [last_end]
    plan_rows = []
    for i, s in enumerate(shots):
        n = bounds[i + 1] - bounds[i]
        if n <= 0:
            raise Fail(f"shot {s.get('id')} has no frames between {bounds[i]} and {bounds[i + 1]}; shots overlap", 2)
        st = s.get("status") or {}
        vis = s.get("visual") or {}
        tr = s.get("transition_in") or "cut"
        if tr not in TRANSITIONS:
            raise Fail(f"shot {s.get('id')}: transition_in must be one of {', '.join(TRANSITIONS)}", 2)
        if i == 0:
            tr = "cut"
        if st.get("clip"):
            kind, src = "clip", media(proj, st["clip"], f"shot {s.get('id')} clip")
        elif vis.get("type") == "text_card":
            kind, src = "card", None
        elif st.get("still"):
            kind = "kenburns" if vis.get("type") == "kenburns" else "still"
            src = media(proj, st["still"], f"shot {s.get('id')} still")
        else:
            raise Fail(f"shot {s.get('id')} has no status.clip or status.still", 1)
        plan_rows.append({"shot": s, "id": s.get("id"), "kind": kind, "src": src, "rel": st.get("clip") or st.get("still"),
                          "start_f": bounds[i], "frames": n, "planned_f": planned[i], "transition": tr})
    return fps, plan_rows, last_end, moved


def guard_cut(f, fps, words):
    """Keep a cut out of a spoken word: move it to 30 ms before or after the word, at most 200 ms away."""
    t = f / fps
    hit = next((w for w in words if w["start"] - WORD_PAD < t < w["end"] + WORD_PAD and w["start"] < t < w["end"]), None)
    if not hit:
        return f
    def clear(x):
        return all(not (w["start"] - WORD_PAD < x / fps < w["end"] + WORD_PAD) for w in words)
    options = [math.floor((hit["start"] - WORD_PAD) * fps), math.ceil((hit["end"] + WORD_PAD) * fps)]
    options = [x for x in options if abs(x / fps - t) <= WORD_SHIFT_MAX and clear(x)]
    return min(options, key=lambda x: abs(x - f)) if options else f


# ---- video ----

def camera_move(cam, n, amt=0.08):
    centre_x, centre_y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if cam == "pull_out":
        return f"{1 + amt:.3f}-{amt}*on/{n}", centre_x, centre_y
    if cam in ("pan_left", "pan_right", "tilt_up", "tilt_down"):
        z = f"{1 + amt:.3f}"
        prog = f"on/{n}" if cam in ("pan_right", "tilt_down") else f"(1-on/{n})"
        if cam.startswith("pan"):
            return z, f"(iw-iw/zoom)*{prog}", centre_y
        return z, centre_x, f"(ih-ih/zoom)*{prog}"
    return f"1+{amt}*on/{n}", centre_x, centre_y  # push_in, and the default for a still with no move


def grade_gains(ref_rgb, rgb):
    return [max(0.6, min(1.6, (r + 1) / (c + 1))) for r, c in zip(ref_rgb, rgb)]


def video_graph(rows, fps, W, H, a, look, tmp, inputs, report):
    """Build the per-shot chains and the timeline. Returns (filters, label)."""
    filters = []
    grade = (look.get("grade") or {}) if isinstance(look, dict) else {}
    ref = grade.get("reference_still") if not a.no_grade and not a.no_match else None
    ref_rgb = mean_rgb(media(a.proj, ref, "look grade.reference_still")) if ref else None
    dissolve_f = max(1, int(round(a.dissolve * fps)))
    dip = max(1.0 / fps, a.dip)
    card = ((look.get("palette") or {}).get("secondary") if isinstance(look, dict) else None) or "#202020"
    if not re.match(r"^#[0-9A-Fa-f]{6}$", card):
        card = "#202020"
    for i, r in enumerate(rows):
        nxt = rows[i + 1]["transition"] if i + 1 < len(rows) else "cut"
        n = r["frames"] + (dissolve_f if nxt == "dissolve" else 0)
        r["tail_frames"] = n - r["frames"]
        k = nin(inputs)
        fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
        match = ""
        if ref_rgb and r["kind"] != "card":
            at = None
            if r["kind"] == "clip":
                at = min(media_seconds(r["src"]) / 2, r["frames"] / fps / 2)
            gains = grade_gains(ref_rgb, mean_rgb(r["src"], at))
            match = f",colorchannelmixer=rr={gains[0]:.4f}:gg={gains[1]:.4f}:bb={gains[2]:.4f}"
            report.setdefault("match", {})[r["id"]] = [round(g, 3) for g in gains]
        if r["kind"] == "clip":
            inputs += ["-i", r["src"]]
            chain = f"[{k}:v]{fit},fps={fps}{match},tpad=stop_mode=clone:stop={n},trim=end_frame={n}"
        elif r["kind"] == "still":
            inputs += ["-loop", "1", "-framerate", str(fps), "-i", r["src"]]
            chain = f"[{k}:v]{fit},fps={fps}{match},trim=end_frame={n}"
        elif r["kind"] == "kenburns":
            inputs += ["-i", r["src"]]
            cam = (r["shot"].get("visual") or {}).get("camera")
            z, x, y = camera_move(cam if cam in CAMERA_MOVES else "push_in", n)
            chain = (f"[{k}:v]scale={2 * W}:{2 * H}:force_original_aspect_ratio=increase,crop={2 * W}:{2 * H}{match},"
                     f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={fps},setsar=1,trim=end_frame={n}")
        else:
            inputs += ["-f", "lavfi", "-i", f"color=c=0x{card[1:]}:s={W}x{H}:r={fps}"]
            chain = f"[{k}:v]setsar=1,trim=end_frame={n}"
        chain += ",setpts=PTS-STARTPTS,format=yuv420p"
        if nxt == "fade":
            chain += f",fade=t=out:st={max(r['frames'] / fps - dip, 0):.4f}:d={dip:.4f}"
        if r["transition"] == "fade":
            chain += f",fade=t=in:st=0:d={dip:.4f}"
        filters.append(chain + f"[s{i}]")
    cur = "s0"
    for i in range(1, len(rows)):
        lab = f"t{i}"
        if rows[i]["transition"] == "dissolve":
            off = rows[i]["start_f"] / fps
            filters.append(f"[{cur}][s{i}]xfade=transition=fade:duration={dissolve_f / fps:.4f}:offset={off:.4f}[{lab}]")
        else:
            filters.append(f"[{cur}][s{i}]concat=n=2:v=1:a=0[{lab}]")
        cur = lab
    # one grade over the whole timeline: LUT, then grain. Nothing soft comes after the grain.
    tail = []
    if not a.no_grade:
        lut = grade.get("lut")
        if lut:
            src = media(a.proj, lut, "look grade.lut")
            dst = pathlib.Path(tmp) / ("grade" + pathlib.Path(src).suffix.lower())
            shutil.copyfile(src, dst)  # a plain path, so nothing in the name needs filter escaping
            tail.append(f"lut3d=file={dst.as_posix()}")
            report["lut"] = lut
        grain = a.grain if a.grain is not None else grade.get("grain")
        if isinstance(grain, (int, float)) and grain > 0:
            strength = max(1, min(100, int(round(min(grain, 1) * 100))))
            tail.append(f"noise=alls={strength}:allf=t")
            report["grain"] = strength
    if tail:
        filters.append(f"[{cur}]{','.join(tail)}[graded]")
        cur = "graded"
    return filters, cur


def text_overlays(rows, fps, W, H, a, look, tmp, inputs, filters, cur):
    """On-screen text, drawn like captions (headless Chrome, brand type, the look's two sizes, inside the safe zone)."""
    items = [(r, r["shot"].get("on_screen_text")) for r in rows]
    items = [(r, o) for r, o in items if isinstance(o, dict) and isinstance(o.get("text"), str) and o["text"].strip()]
    if not items:
        return cur, 0
    cap = load_captions_module()
    chrome = cap.find_chrome()
    look = look if isinstance(look, dict) else {}
    typ, pal, safe = look.get("type") or {}, look.get("palette") or {}, look.get("safe_zone") or {}
    style = cap.look_style(a.proj / "look.json") if (a.proj / "look.json").is_file() else {}
    top, bottom = safe.get("top", 288), safe.get("bottom", H - 672)
    side = int(safe.get("side", 60))
    family = f"'{typ['family']}',{cap.FONTS}" if cap.FONT_NAME.match(str(typ.get("family") or "")) else cap.FONTS
    n = 0
    for r, o in items:
        text = o["text"].strip()
        heading = r["shot"].get("role") == "hook" or len(cap.clusters(text)) <= 18
        size = int(typ.get("heading_px" if heading else "support_px") or (96 if heading else 56))
        per_line = max(6, int((W - 2 * side) / (size * 0.58)))
        lines = cap.break_lines(text.split(), per_line, 2) or [text.split()]
        box = int(size * 1.3 * len(lines) + 40)
        zone = o.get("zone") or "top"
        y = {"top": top, "middle": int((top + bottom - box) / 2), "bottom": bottom - box}.get(zone, top)
        y = max(0, min(H - box, int(y)))
        ns = SimpleNamespace(height=box, color=style.get("color", "#ffffff"), stroke=style.get("stroke", "#000000"),
                             stroke_width=4, font_family=family, font_size=size, pad=side, accent=None)
        png = pathlib.Path(tmp) / f"text{n:02d}.png"
        body = "".join('<span class="l">' + " ".join(cap.html.escape(w) for w in ln) + "</span>" for ln in lines)
        cap.render_png(chrome, text, png, ns, tmp, body)
        t0 = (o["in_ms"] / 1000) if isinstance(o.get("in_ms"), (int, float)) else r["start_f"] / fps
        t1 = (o["out_ms"] / 1000) if isinstance(o.get("out_ms"), (int, float)) else (r["start_f"] + r["frames"]) / fps
        k = nin(inputs)
        inputs += ["-loop", "1", "-i", str(png)]
        lab = f"o{n}"
        filters.append(f"[{cur}][{k}:v]overlay=0:{y}:enable='gte(t,{t0:.3f})*lt(t,{t1:.3f})'[{lab}]")
        cur = lab
        n += 1
    return cur, n


def caption_overlays(a, inputs, filters, cur):
    cj = a.proj / "captions" / "captions.json"
    doc = read_json(cj, "captions.json", required=False)
    if not doc:
        return cur, 0
    y = int(doc.get("y", 1380))
    n = 0
    for c in doc.get("captions", []):
        try:
            png = media(cj.parent.resolve(), c["file"], "caption")
            start, end = float(c["start"]), float(c["end"])
        except (KeyError, TypeError, ValueError):
            raise Fail("captions.json has a caption without file, start and end", 2)
        if end <= start:
            continue
        k = nin(inputs)
        inputs += ["-loop", "1", "-i", png]
        lab = f"c{n}"
        filters.append(f"[{cur}][{k}:v]overlay=0:{y}:enable='gte(t,{start:.3f})*lt(t,{end:.3f})'[{lab}]")
        cur = lab
        n += 1
    return cur, n


# ---- audio ----

def sfx_entries(proj, shot):
    out = []
    for e in (shot.get("audio") or {}).get("sfx") or []:
        if isinstance(e, str):
            e = {"file": e}
        if not isinstance(e, dict) or not e.get("file"):
            raise Fail(f"shot {shot.get('id')}: each audio.sfx entry is a path or {{\"file\", \"at_ms\", \"gain_db\"}}", 2)
        out.append({"file": media(proj, e["file"], f"shot {shot.get('id')} sfx"), "rel": e["file"],
                    "at": float(e.get("at_ms") or 0) / 1000, "gain": float(e.get("gain_db") or 0)})
    return out


def mix_audio(rows, fps, T, a, tmp, report):
    """Voice, ducked bed, room tone, clip sound and effects, each piece faded 30 ms at its cut. Returns mix.wav."""
    proj = a.proj
    inputs = ["-f", "lavfi", "-t", f"{T:.4f}", "-i", "anullsrc=r=48000:cl=stereo"]
    fl, mix = [], ["[base]"]
    fl.append("[0:a]asetpts=PTS-STARTPTS[base]")
    st = "aresample=48000,aformat=channel_layouts=stereo"
    voice = proj / "voice" / "voice.wav"
    side = None
    if voice.is_file():
        k = nin(inputs)
        inputs += ["-i", str(voice)]
        fl.append(f"[{k}:a]{st},apad=whole_dur={T:.4f},atrim=0:{T:.4f},asplit=2[voice][side]")
        mix.append("[voice]")
        side = "[side]"
        report["voice"] = "voice/voice.wav"
    bed = proj / "audio" / "bed.wav"
    if bed.is_file():
        inputs += ["-stream_loop", "-1", "-i", str(bed)]
        k = nin(inputs) - 1
        fl.append(f"[{k}:a]{st},atrim=0:{T:.4f},volume={a.bed_db}dB[bed0]")
        if side:
            fl.append(f"[bed0]{side}sidechaincompress=threshold=0.05:ratio=6:attack=20:release=350[bed]")
        else:
            fl.append("[bed0]anull[bed]")
        mix.append("[bed]")
        report["bed"] = "audio/bed.wav"
    elif side:
        fl.append(f"{side}anullsink")
    room = proj / "audio" / "room.wav"
    if room.is_file():
        inputs += ["-stream_loop", "-1", "-i", str(room)]
        k = nin(inputs) - 1
        fl.append(f"[{k}:a]{st},atrim=0:{T:.4f},volume={a.room_db}dB[room]")
        mix.append("[room]")
        report["room_tone"] = "audio/room.wav"
    pieces = []
    for r in rows:
        first = len(pieces)
        t0, dur = r["start_f"] / fps, r["frames"] / fps
        sid = str(r["id"])
        own = proj / "audio" / f"{sid}.wav"
        keep = bool((r["shot"].get("audio") or {}).get("keep_clip_audio"))
        src = None
        if re.match(r"^[A-Za-z0-9_-]+$", sid) and own.is_file():
            src = (str(own), f"audio/{sid}.wav")
        elif keep and r["kind"] == "clip" and has_audio(r["src"]):
            src = (r["src"], r["rel"])  # the clip's own sound only when the shot keeps it; model music is dropped
        if src:
            pieces.append({"file": src[0], "rel": src[1], "at": t0, "len": dur, "gain": a.clip_db, "kind": "clip"})
        for e in sfx_entries(proj, r["shot"]):
            ln = min(media_seconds(e["file"]), max(dur - e["at"], 0))
            if ln > 0:
                pieces.append({"file": e["file"], "rel": e["rel"], "at": t0 + e["at"], "len": ln,
                               "gain": a.sfx_db + e["gain"], "kind": "sfx"})
        r["audio"] = [p["rel"] for p in pieces[first:]]
    for j, p in enumerate(pieces):
        inputs += ["-i", p["file"]]
        k = nin(inputs) - 1
        fade = min(AUDIO_FADE, p["len"] / 2)
        fl.append(f"[{k}:a]{st},atrim=0:{p['len']:.4f},asetpts=PTS-STARTPTS,afade=t=in:d={fade:.3f},"
                  f"afade=t=out:st={max(p['len'] - fade, 0):.4f}:d={fade:.3f},volume={p['gain']}dB,"
                  f"adelay={int(round(p['at'] * 1000))}:all=1[p{j}]")
        mix.append(f"[p{j}]")
    report["pieces"] = [{"file": p["rel"], "kind": p["kind"], "at": round(p["at"], 3), "len": round(p["len"], 3)}
                        for p in pieces]
    fl.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0:dropout_transition=0,"
              f"atrim=0:{T:.4f}[mix]")
    out = pathlib.Path(tmp) / "mix.wav"
    run([ff(), "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fl), "-map", "[mix]", "-ar", "48000",
         "-ac", "2", "-c:a", "pcm_s16le", str(out)])
    return out


# ---- output ----

def next_render(out_dir):
    nums = [int(m.group(1)) for m in (re.match(r"^final-(\d+)\.mp4$", f.name) for f in out_dir.iterdir()) if m]
    legacy = out_dir / "final.mp4"
    if legacy.exists() and not nums:  # a render from before numbering: keep it as the first one
        os.rename(legacy, out_dir / "final-1.mp4")
        nums = [1]
    return (max(nums) if nums else 0) + 1


def main(a):
    try:
        return build(a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return e.code


def build(a):
    if a.preset == "ultrafast":
        raise Fail("--preset ultrafast turns off H.264 High features; use superfast or slower", 2)
    a.proj = pathlib.Path(a.project).resolve()
    if not a.proj.is_dir():
        raise Fail(f"project folder not found: {a.proj}", 2)
    doc = read_json(a.proj / "shots.json", "shots.json")
    look = read_json(a.proj / "look.json", "look.json", required=False) or {}
    wd = read_json(a.proj / "voice" / "words.json", "words.json", required=False)
    words = [w for w in (wd or {}).get("words", []) if isinstance(w, dict)
             and isinstance(w.get("start"), (int, float)) and isinstance(w.get("end"), (int, float))]
    fps, rows, last_f, moved = plan(a.proj, doc, a, words)
    ff()
    probe_bin()
    size = doc.get("size") or [1080, 1920]
    W, H = int(size[0]), int(size[1])
    T = last_f / fps
    out_dir = a.proj / "out"
    out_dir.mkdir(exist_ok=True)
    report = {}
    with tempfile.TemporaryDirectory(prefix="reel-") as tmp:
        inputs = []
        filters, cur = video_graph(rows, fps, W, H, a, look, tmp, inputs, report)
        cur, n_text = text_overlays(rows, fps, W, H, a, look, tmp, inputs, filters, cur)
        cur, n_caps = caption_overlays(a, inputs, filters, cur)  # captions last, over the grade and the text
        mix = mix_audio(rows, fps, T, a, tmp, report)
        second, measured = loudnorm_two_pass(str(mix), a.lufs, a.tp)
        k = nin(inputs)
        inputs += ["-i", str(mix)]
        filters.append(f"[{k}:a]{second},aresample=48000[aout]")
        filters.append(f"[{cur}]null[vout]")
        n = next_render(out_dir)
        final = out_dir / f"final-{n}.mp4"
        part = out_dir / f".final-{n}.part.mp4"
        try:
            run([ff(), "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[vout]",
                 "-map", "[aout]", "-t", f"{T:.4f}", "-r", str(fps), "-c:v", "libx264", "-profile:v", "high",
                 "-pix_fmt", "yuv420p", "-preset", a.preset, "-crf", str(a.crf), "-c:a", "aac", "-b:a", "192k",
                 "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(part)])
            os.replace(part, final)
        finally:
            with contextlib.suppress(FileNotFoundError):
                part.unlink()
    copy = out_dir / ".final.part.mp4"
    shutil.copyfile(final, copy)
    os.replace(copy, out_dir / "final.mp4")
    loud = ebur128(str(final))
    voice_loud = ebur128(str(a.proj / "voice" / "voice.wav")) if (a.proj / "voice" / "voice.wav").is_file() else {}
    edl = {"version": 1, "render": f"out/{final.name}", "fps": fps, "size": [W, H], "duration_s": round(T, 3),
           "cuts_moved": moved,
           "shots": [{"id": r["id"], "source": r["rel"], "kind": r["kind"], "transition_in": r["transition"],
                      "in": 0.0, "out": round((r["frames"] + r.get("tail_frames", 0)) / fps, 3),
                      "start": round(r["start_f"] / fps, 3), "end": round((r["start_f"] + r["frames"]) / fps, 3),
                      "planned_start": round(r["shot"]["start_ms"] / 1000, 3), "frames": r["frames"],
                      "audio": r.get("audio", [])} for r in rows],
           "audio": {k: report[k] for k in ("voice", "bed", "room_tone", "pieces") if k in report},
           "grade": {k: report[k] for k in ("match", "lut", "grain") if k in report},
           "overlays": {"text": n_text, "captions": n_caps},
           "loudness": {"target_lufs": a.lufs, "target_tp": a.tp, "mix_lufs_before": measured, **loud,
                        "voice_lufs": voice_loud.get("lufs")}}
    write_json(out_dir / f"final-{n}.edl.json", edl)
    write_json(out_dir / "edl.json", edl)
    print(f"video={final}")
    print(f"final={out_dir / 'final.mp4'}")
    print(f"edl={out_dir / 'edl.json'}")
    print(f"fps={fps}")
    print(f"shots={len(rows)}")
    print(f"cuts_moved={moved}")
    print(f"text_overlays={n_text}")
    print(f"captions={n_caps}")
    for key in ("lufs", "true_peak", "lra"):
        print(f"{key}={loud.get(key)}")
    print(f"voice_lufs={voice_loud.get('lufs')}")
    return 0
