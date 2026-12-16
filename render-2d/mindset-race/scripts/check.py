"""check.py: look at the finished video before anyone else does.

    python check.py <story folder>

Writes out/<slug>_sheet.jpg (one frame every 2 seconds, with the time on each) and prints the length, the
loudness and any silent or black stretch. Then it runs two motion tests, four frames a second:
  STILL       nothing moves anywhere for more than 1.5 s
  LANE STILL  one lane that is still in the race (not grey, not finished) doesn't move for more than 3 s
Open the sheet and look at every frame: words cut off or on top of each other, a figure off the edge of its
lane, a line still typing when the next one starts.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, ffmpeg, media_duration, read_story_js  # noqa: E402

SW, SH = 135, 240  # small enough that snow and rain specks blur away


def spans(flags, step, min_len):
    out, st = [], None
    for i, f in enumerate(flags + [False]):
        if f and st is None:
            st = i
        if not f and st is not None:
            if (i - st) * step >= min_len - 1e-6:
                out.append((st * step, i * step))
            st = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--every", type=float, default=2.0)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_story(folder)
    st = read_story_js(folder)
    vid = os.path.join(folder, "out", "%s.mp4" % (S.get("slug") or "story"))
    if not os.path.exists(vid):
        sys.exit("no video yet: " + vid)
    dur = media_duration(vid)
    from PIL import Image, ImageDraw
    times = [0.5 + i * a.every for i in range(int((dur - 0.5) // a.every) + 1)]
    ims = []
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate(times):
            p = os.path.join(d, "%03d.jpg" % i)
            subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", "%.2f" % t, "-i", vid, "-frames:v", "1", "-q:v", "3", p])
            if os.path.exists(p):
                ims.append((t, Image.open(p).copy()))
    cols, w = 6, 270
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
    print("video: %s\nlength: %.1f s (the story says %.1f)" % (vid, dur, st["duration"]))
    print("loudness: %s LUFS, true peak %s dBFS" % (lufs[-1] if lufs else "no sound", peak[-1] if peak else "?"))
    if sil:
        print("silent stretches (2.5 s or more) start at: " + ", ".join(sil))
    if blk:
        print("black frames start at: " + ", ".join(blk))
    # motion tests
    import numpy as np
    fps = 4
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", vid, "-vf", "fps=%d,scale=%d:%d:flags=area,format=gray" % (fps, SW, SH),
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (SW * SH)
    fr = np.frombuffer(raw[:n * SW * SH], dtype=np.uint8).reshape(n, SH, SW).astype(np.int16)
    k = SH / st["format"]["h"]
    lay = st["layout"]
    boxes = [(int((lay["top"] + i * (lay["lane_h"] + lay["gap"])) * k), int((lay["top"] + i * (lay["lane_h"] + lay["gap"]) + lay["lane_h"]) * k))
             for i in range(len(st["lanes"]))]
    still_all, lane_still = [], [[] for _ in boxes]
    for i in range(1, n):
        dif = np.abs(fr[i] - fr[i - 1]) > 18
        still_all.append(dif.mean() < 0.0015)
        for j, (y0, y1) in enumerate(boxes):
            lane_still[j].append(dif[y0:y1].mean() < 0.003)
    step = 1.0 / fps
    bad = 0
    end_at = st.get("end_at") or st["duration"]
    for s0, s1 in spans(still_all, step, 1.5 + step):
        bad += 1
        print("  STILL       %5.1f to %5.1f s  nothing moves" % (s0, s1))
    for j, L in enumerate(st["lanes"]):
        out_t = min([e["t"] for e in L["events"] if e.get("grey") or e.get("rank") or e.get("dim")] + [end_at])
        for s0, s1 in spans(lane_still[j], step, 3.0):
            if s0 < out_t - 0.5:
                bad += 1
                print("  LANE STILL  %5.1f to %5.1f s  %s doesn't move (add an action, a line or an effect)" % (s0, min(s1, out_t), L["name"]))
    print("motion tests: %s" % ("all ok" if not bad else "%d to look at" % bad))
    print("contact sheet: " + out)


if __name__ == "__main__":
    main()
