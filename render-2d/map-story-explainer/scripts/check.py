"""check.py: look at the finished video before anyone else does.

    python check.py <story folder> [--vertical]
    python check.py <story folder> --stills      (before the full render: checks build/beats and build/stills)

Writes out/<slug>_sheet.jpg (one frame every 2 seconds, with the time on each) and prints the length,
the loudness (aim for about -14 LUFS) and any long silent or black stretch. Open the sheet and look at
every frame: text cut off, things on top of each other, a caption still typing when the shot changes.

It also runs the "bland" test, two frames a second:
  FLAT   more than 35% of the frame is one flat colour block (a big yellow fill) for a second or more
  BARE   too few lines on screen (under 12% of the frame has a line edge) for a second or more
  STILL  nothing moves for more than 1.5 seconds
  EMPTY  for half a second or more only the map and the caption card are on screen (from the plan: no tag, bar,
         sticker, note, letters, route or line drawing on), most often while the camera moves
Each is printed with its times. Fix them before you post: zoom out, turn the fill into a band or an
outline, add a landmark, a bar, a route or a pulse for those words.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, ffmpeg, media_duration, build_dir, empty_stretches  # noqa: E402


LOOK_W, LOOK_H = 240, 135


def look(rgb):
    """(lines, flat) for one small RGB frame: the share of pixels on a line edge, and the share in the flat yellow."""
    g = [(rgb[i] * 3 + rgb[i + 1] * 6 + rgb[i + 2]) // 10 for i in range(0, len(rgb), 3)]
    W, H = LOOK_W, LOOK_H
    edges = 0
    for y in range(H - 1):
        r = y * W
        for x in range(W - 1):
            v = g[r + x]
            if abs(v - g[r + x + 1]) + abs(v - g[r + W + x]) > 28:
                edges += 1
    flat = 0
    for i in range(0, len(rgb), 3):
        R, G, B = rgb[i], rgb[i + 1], rgb[i + 2]
        if R > 120 and R - B > 70 and G > B and R >= G and R - G < 95:
            flat += 1
    return edges / ((W - 1) * (H - 1)), flat / (W * H), g


def runs(flags, step, min_len):
    """Stretches where flags are on for at least min_len seconds -> [(start, end)]."""
    out, st = [], None
    for i, f in enumerate(flags + [False]):
        if f and st is None:
            st = i
        if not f and st is not None:
            if (i - st) * step >= min_len - 1e-6:
                out.append((st * step, i * step))
            st = None
    return out


def bland_video(vid, fps=2):
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", vid, "-vf", "fps=%d,scale=%d:%d:flags=area" % (fps, LOOK_W, LOOK_H),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n, fs = len(raw) // (LOOK_W * LOOK_H * 3), LOOK_W * LOOK_H * 3
    lines, flat, still, prev = [], [], [], None
    for i in range(n):
        ln, fl, g = look(raw[i * fs:(i + 1) * fs])
        lines.append(ln); flat.append(fl)
        if prev is not None:
            moved = sum(1 for a_, b_ in zip(g, prev) if abs(a_ - b_) > 24) / len(g)
            still.append(moved < 0.004)
        prev = g
    step = 1.0 / fps
    out = {"FLAT": runs([f > 0.35 for f in flat], step, 1.0), "BARE": runs([x < 0.12 for x in lines], step, 1.0),
           "STILL": [(a_ + step, b_ + step) for a_, b_ in runs(still, step, 1.5 + step)]}
    avg = (sum(lines) / max(1, len(lines)), sum(flat) / max(1, len(flat)))
    return out, avg


def bland_stills(folder):
    from PIL import Image
    bad = 0
    for sub in ("beats", "stills"):
        d = os.path.join(folder, "build", sub)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith(".jpg"):
                continue
            im = Image.open(os.path.join(d, f)).convert("RGB").resize((LOOK_W, LOOK_H), Image.BOX)
            ln, fl, _ = look(im.tobytes())
            msg = []
            if fl > 0.35:
                msg.append("FLAT %.0f%% one colour" % (fl * 100))
            if ln < 0.12:
                msg.append("BARE only %.0f%% lines" % (ln * 100))
            bad += bool(msg)
            print("%-8s %-18s lines %4.0f%%  flat %4.0f%%  %s" % (sub, f, ln * 100, fl * 100, "  ".join(msg) or "ok"))
    print("bland test on stills: %s" % ("%d to fix" % bad if bad else "all ok"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--every", type=float, default=2.0)
    ap.add_argument("--stills", action="store_true", help="only the bland test, on build/beats and build/stills")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    if a.stills:
        return bland_stills(folder)
    S = load_story(folder)
    vid = os.path.join(folder, "out", "%s_%s.mp4" % (S.get("slug", "story"), "9x16" if a.vertical else "16x9"))
    if not os.path.exists(vid):
        sys.exit("no video yet: " + vid)
    dur = media_duration(vid)
    from PIL import Image, ImageDraw
    times = [t + 0.5 for t in [i * a.every for i in range(int((dur - 0.5) // a.every) + 1)]]
    ims = []
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate(times):
            p = os.path.join(d, "%03d.jpg" % i)
            subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", "%.2f" % t, "-i", vid, "-frames:v", "1", "-q:v", "3", p])
            if os.path.exists(p):
                ims.append((t, Image.open(p).copy()))
    cols = 4 if not a.vertical else 6
    w = 480 if not a.vertical else 270
    h = int(w * ims[0][1].height / ims[0][1].width)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 20)), (18, 18, 18))
    dr = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + 20)
        sheet.paste(im.resize((w, h)), (x, y + 20))
        dr.text((x + 6, y + 4), "%.1f s" % t, fill=(255, 220, 120))
    out = vid.replace(".mp4", "_sheet.jpg")
    sheet.save(out, quality=86)
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", vid, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    r2 = subprocess.run([ffmpeg(), "-hide_banner", "-i", vid, "-af", "silencedetect=n=-45dB:d=2.5", "-vf", "blackdetect=d=0.5", "-f", "null", "-"],
                        capture_output=True, text=True)
    sil = re.findall(r"silence_start: ([\d.]+)", r2.stderr)
    blk = re.findall(r"black_start:([\d.]+)", r2.stderr)
    print("video: %s\nlength: %.1f s\nloudness: %s LUFS (aim about -14), true peak %s dBFS" % (vid, dur, lufs[-1] if lufs else "no sound", peak[-1] if peak else "?"))
    if sil:
        print("silent stretches (2.5 s or more) start at: " + ", ".join(sil))
    if blk:
        print("black frames start at: " + ", ".join(blk))
    res, avg = bland_video(vid)
    print("bland test (average lines %.0f%%, flat colour %.0f%%):" % (avg[0] * 100, avg[1] * 100))
    nbad = 0
    for k, why in (("FLAT", "one flat colour over 35% of the frame"), ("BARE", "under 12% of the frame has lines"),
                   ("STILL", "nothing moves for over 1.5 s")):
        for st, en in res[k]:
            nbad += 1
            print("  %-5s %5.1f to %5.1f s  %s" % (k, st, en, why))
    sj = os.path.join(build_dir(folder), "story_9x16.js" if a.vertical else "story.js")
    if os.path.exists(sj):
        txt = open(sj, encoding="utf-8").read()
        P = json.loads(txt[txt.index("=") + 1:].rstrip().rstrip(";"))
        for st, en in empty_stretches(P["beats"], P["duration"]):
            nbad += 1
            print("  EMPTY %5.1f to %5.1f s  only the map and the caption card on screen" % (st, en))
    if not nbad:
        print("  all ok")
    print("contact sheet: " + out)


if __name__ == "__main__":
    main()
