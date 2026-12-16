"""check.py: quality check of a finished Short before anyone sees it.

    python kit/check.py STORY                 checks STORY/final.mp4
    python kit/check.py STORY --video x.mp4   checks another file

Checks: size 1080x1920 at 30 fps, length 55-80 s, sound present and near -16 LUFS with peaks under -1 dB,
no black stretches, no frozen stretches longer than 1.5 s, captions cover the narration (from timing.json),
every number in script.md appears in sources.md. Writes STORY/qc.json and STORY/qc_sheet.jpg (16 frames to look at).
Exit 0 = PASS, 1 = something to fix (listed).
"""
import argparse
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import chunk_words, ffmpeg_exe  # noqa: E402


def probe(ff, video):
    r = subprocess.run([ff, "-hide_banner", "-i", video], capture_output=True, text=True)
    err = r.stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    v = re.search(r"Video: .*?, (\d{3,5})x(\d{3,5}).*?, ([\d.]+) fps", err)
    return {"duration": dur, "width": int(v.group(1)) if v else 0, "height": int(v.group(2)) if v else 0,
            "fps": float(v.group(3)) if v else 0.0, "audio": "Audio:" in err}


def run_filters(ff, video):
    r = subprocess.run([ff, "-hide_banner", "-nostats", "-i", video, "-vf", "blackdetect=d=0.3:pix_th=0.06,freezedetect=n=0.001:d=1.5",
                        "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    e = r.stderr
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)
    freezes = re.findall(r"freeze_duration: ([\d.]+)", e)
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
    return {"black": [(float(a), float(b)) for a, b in blacks], "freezes": [float(x) for x in freezes],
            "lufs": float(i[-1]) if i else None, "peak_db": float(pk[-1]) if pk else None}


def numbers_check(story):
    sp, src = os.path.join(story, "script.md"), os.path.join(story, "sources.md")
    if not (os.path.exists(sp) and os.path.exists(src)):
        return ["no sources.md next to script.md: every fact needs a source line"]
    script = "\n".join(l for l in open(sp, encoding="utf-8") if l.startswith("["))
    sources = open(src, encoding="utf-8").read()
    probs = []
    for num in sorted(set(re.findall(r"\d[\d,.]*\d|\d", script))):
        if num not in sources:
            probs.append(f"the number {num} is in script.md but not in sources.md")
    return probs


def sheet(ff, video, dur, out, n=16):
    tmp = out + "_tmp"
    os.makedirs(tmp, exist_ok=True)
    tiles = []
    for k in range(n):
        t = (k + 0.5) * dur / n
        p = os.path.join(tmp, f"{k:02d}.jpg")
        subprocess.run([ff, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=270:480", p])
        if os.path.exists(p):
            tiles.append((t, Image.open(p).convert("RGB")))
    cols = 8
    rows = (len(tiles) + cols - 1) // cols
    img = Image.new("RGB", (cols * 270, rows * 504), (18, 18, 18))
    d = ImageDraw.Draw(img)
    for i, (t, tile) in enumerate(tiles):
        x, y = (i % cols) * 270, (i // cols) * 504
        img.paste(tile, (x, y + 24))
        d.text((x + 6, y + 4), f"{t:05.2f}s", fill=(255, 210, 80), font=ImageFont.load_default())
    img.save(out, quality=88)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--video")
    a = ap.parse_args()
    story = os.path.abspath(a.story)
    video = a.video or os.path.join(story, "final.mp4")
    if not os.path.exists(video):
        sys.exit(f"no video at {video}: run kit/finish.py first")
    ff = ffmpeg_exe()
    info = probe(ff, video)
    flt = run_filters(ff, video)
    fails, warns = [], []
    if (info["width"], info["height"]) != (1080, 1920):
        fails.append(f"size is {info['width']}x{info['height']}, should be 1080x1920")
    if abs(info["fps"] - 30) > 0.5:
        fails.append(f"{info['fps']} fps, should be 30")
    if not 55 <= info["duration"] <= 80:
        warns.append(f"length {info['duration']:.1f} s: the format works best at 55-80 s")
    if not info["audio"]:
        fails.append("no sound track")
    if flt["lufs"] is not None and abs(flt["lufs"] + 16) > 1.5:
        warns.append(f"loudness {flt['lufs']} LUFS, aim for -16")
    if flt["peak_db"] is not None and flt["peak_db"] > -0.5:
        warns.append(f"peaks reach {flt['peak_db']} dB: may clip on phones")
    for b0, b1 in flt["black"]:
        fails.append(f"black picture from {b0:.2f} s to {b1:.2f} s")
    for fr in flt["freezes"]:
        warns.append(f"a still picture lasting {fr:.1f} s: the format keeps moving")
    tj = os.path.join(story, "timing.json")
    if os.path.exists(tj):
        T = json.load(open(tj, encoding="utf-8"))
        words = T["words"]
        chunks = chunk_words(words)
        covered = sum(1 for w in words if any(c["start"] <= w["start"] < c["end"] for c in chunks))
        if covered < len(words):
            fails.append(f"captions miss {len(words) - covered} of {len(words)} words")
        longest = max((len(" ".join(x["w"] for x in c["words"])) for c in chunks), default=0)
        if longest > 22:
            warns.append(f"a caption has {longest} characters: keep them short")
    fails += numbers_check(story)
    out_sheet = os.path.join(story, "qc_sheet.jpg")
    sheet(ff, video, info["duration"], out_sheet)
    res = {"video": video, **info, **flt, "fails": fails, "warnings": warns, "sheet": out_sheet}
    json.dump(res, open(os.path.join(story, "qc.json"), "w", encoding="utf-8"), indent=1)
    print(f"{'PASS' if not fails else 'FIX'}: {info['duration']:.1f} s, {info['width']}x{info['height']}, {flt['lufs']} LUFS, peak {flt['peak_db']} dB")
    for f in fails:
        print("  FIX:", f)
    for w in warns:
        print("  note:", w)
    print("  look at:", out_sheet)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
