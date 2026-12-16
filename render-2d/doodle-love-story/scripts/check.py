"""check.py: look at the finished video before anyone else does.

    python check.py <story folder>

Writes out/<slug>_sheet.jpg (a frame every 1.5 s, cropped to the band with the card, the picture strip and the
handle, with the time on each) and prints:
  - length, size, frame rate (the format: 1080x1920, 30 fps, 22 to 36 s)
  - loudness (the format sits near -16 LUFS) and the true peak
  - silent stretches of 2.5 s or more (the format never goes silent once there is sound)
  - STILL  nothing moves for more than 3.5 s (the end hold may run 2 to 4 s; anything longer drags)
  - black frames (there should be none: hard cuts only)
Then open the sheet and look at every frame: a bubble over a face, a bubble cut by the edge, the series card or
the handle covered, someone cut in half by the frame edge in a wide shot.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_compiled, ffmpeg, media_duration  # noqa: E402


def still_runs(vid, min_len=3.5, fps=4):
    W, H = 108, 74
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", vid, "-vf", "fps=%d,crop=1080:740:0:590,scale=%d:%d:flags=area" % (fps, W, H),
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    n, fs = len(raw) // (W * H), W * H
    flags, prev = [], None
    for i in range(n):
        g = raw[i * fs:(i + 1) * fs]
        if prev is not None:
            moved = sum(1 for a_, b_ in zip(g, prev) if abs(a_ - b_) > 10) / fs
            flags.append(moved < 0.002)
        prev = g
    out, st = [], None
    for i, f in enumerate(flags + [False]):
        if f and st is None:
            st = i
        if not f and st is not None:
            if (i - st) / fps >= min_len:
                out.append(((st + 1) / fps, (i + 1) / fps))
            st = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--every", type=float, default=1.5)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    st = load_compiled(folder)
    vid = os.path.join(folder, "out", "%s.mp4" % st.get("slug", "story"))
    if not os.path.exists(vid):
        sys.exit("no video yet: " + vid + " (run encode.py)")
    dur = media_duration(vid)
    info = subprocess.run([ffmpeg(), "-hide_banner", "-i", vid], capture_output=True, text=True).stderr
    m = re.search(r"Video: (\w+).*?, (\d+)x(\d+).*?, ([\d.]+) fps", info)
    from PIL import Image, ImageDraw
    times = [0.3 + i * a.every for i in range(int((dur - 0.3) // a.every) + 1)]
    ims = []
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate(times):
            p = os.path.join(d, "%03d.jpg" % i)
            subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", "%.2f" % t, "-i", vid, "-frames:v", "1", "-q:v", "3", p])
            if os.path.exists(p):
                ims.append((t, Image.open(p).crop((0, 500, 1080, 1420)).copy()))
    cols, w = 5, 360
    h = int(w * 920 / 1080)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 20)), (18, 18, 18))
    dr = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + 20)
        sheet.paste(im.resize((w, h)), (x, y + 20))
        dr.text((x + 6, y + 4), "%.1f s" % t, fill=(255, 220, 120))
    out = vid.replace(".mp4", "_sheet.jpg")
    sheet.save(out, quality=86)
    print("video: %s" % vid)
    if m:
        ok = m.group(2) == "1080" and m.group(3) == "1920" and abs(float(m.group(4)) - 30) < 0.1
        print("picture: %s %sx%s %s fps %s" % (m.group(1), m.group(2), m.group(3), m.group(4), "ok" if ok else "(the format is 1080x1920 at 30 fps)"))
    print("length: %.1f s %s, %.1f MB" % (dur, "ok" if 22 <= dur <= 36 else "(the format runs 22 to 36 s)", os.path.getsize(vid) / 1e6))
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", vid, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    if "Audio:" not in info:
        print("sound: none (add music.mp3 and sounds/, then sound.py and encode.py again)")
    else:
        print("loudness: %s LUFS (aim about -16), true peak %s dBFS" % (lufs[-1] if lufs else "?", peak[-1] if peak else "?"))
        r2 = subprocess.run([ffmpeg(), "-hide_banner", "-i", vid, "-af", "silencedetect=n=-45dB:d=2.5", "-f", "null", "-"], capture_output=True, text=True)
        sil = re.findall(r"silence_start: ([\d.]+)", r2.stderr)
        if sil:
            print("silent stretches (2.5 s or more) start at: " + ", ".join(sil))
    r3 = subprocess.run([ffmpeg(), "-hide_banner", "-i", vid, "-vf", "crop=1080:740:0:590,blackdetect=d=0.2", "-an", "-f", "null", "-"], capture_output=True, text=True)
    blk = re.findall(r"black_start:([\d.]+)", r3.stderr)
    if blk:
        print("black picture strip starts at: " + ", ".join(blk))
    for s0, s1 in still_runs(vid):
        print("STILL %.1f to %.1f s: nothing moves (add a blink, a small move, a sparkle or cut sooner)" % (s0, s1))
    print("contact sheet: " + out + "  (open it and look at every frame)")


if __name__ == "__main__":
    main()
