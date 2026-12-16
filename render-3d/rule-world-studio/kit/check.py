"""check.py: Automated QC + 1 fps contact sheet for rule-world-studio."""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import captions


def load_env():
    env_path = os.path.join(KIT, "env.json")
    if not os.path.exists(env_path):
        sys.exit("Missing kit/env.json. Run: python kit/setup.py")
    return json.load(open(env_path, encoding="utf-8"))


def extract_frame(ff_bin, vid, t_sec, w=270, h=480):
    proc = subprocess.run(
        [ff_bin, "-loglevel", "error", "-ss", f"{t_sec:.3f}", "-i", vid, "-frames:v", "1",
         "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
    )
    if len(proc.stdout) < w * h * 3:
        return None
    return Image.frombytes("RGB", (w, h), proc.stdout[: w * h * 3])


def main():
    ap = argparse.ArgumentParser(description="QC + 1-fps contact sheet for rule-world-studio.")
    ap.add_argument("story", help="Story folder")
    ap.add_argument("video", nargs="?", default="final.mp4")
    args = ap.parse_args()

    env = load_env()
    ff = env["ffmpeg"]
    story_dir = os.path.abspath(args.story)
    vid = os.path.join(story_dir, args.video) if not os.path.isabs(args.video) else args.video
    out_dir = os.path.join(story_dir, "check")
    os.makedirs(out_dir, exist_ok=True)
    if not os.path.exists(vid):
        sys.exit(f"Missing video: {vid}")

    probe = subprocess.run([ff, "-hide_banner", "-i", vid], capture_output=True, text=True).stderr
    m_dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", probe)
    dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)) if m_dur else 0.0
    m_res = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", probe)
    w, h = (int(m_res.group(1)), int(m_res.group(2))) if m_res else (0, 0)
    m_fps = re.search(r"(\d+(?:\.\d+)?) fps", probe)
    fps = float(m_fps.group(1)) if m_fps else 0.0
    has_audio = "Audio:" in probe

    fails, notes = [], []
    notes.append(f"video: {os.path.basename(vid)} ({os.path.getsize(vid)/(1024*1024):.2f} MB)")
    notes.append(f"size: {w}x{h}, fps: {fps:.2f}, duration: {dur:.2f} s, audio={has_audio}")
    if (w, h) != (1080, 1920):
        fails.append(f"size is {w}x{h}, expected 1080x1920")
    if abs(fps - 30.0) > 0.2:
        fails.append(f"fps is {fps:.2f}, expected 30")
    if not (45.0 <= dur <= 95.0):
        fails.append(f"duration {dur:.2f} s outside 45-95 s range")
    if not has_audio:
        fails.append("missing voice audio track")

    # Black frame check at 5 fps
    W, Hh = 72, 128
    raw = subprocess.run(
        [ff, "-loglevel", "error", "-i", vid, "-vf", f"fps=5,scale={W}:{Hh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
    ).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, Hh, W, 3).astype(np.int16)
    lum = arr.mean(axis=(1, 2, 3))
    black = int((lum < 12).sum())
    notes.append(f"mean luma: min={lum.min():.1f}, median={np.median(lum):.1f}, max={lum.max():.1f}, black={black}")
    if black > 0:
        fails.append(f"{black} black frames detected")

    # 1-fps contact sheet
    n_secs = max(1, int(math.ceil(dur)))
    cols = 8
    rows = (n_secs + cols - 1) // cols
    tw, th, lh, pad = 216, 384, 30, 8
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + lh) + (rows + 1) * pad), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    font = captions.load_font(18)
    for s in range(n_secs):
        t_sec = min(float(s) + 0.15, max(0.0, dur - 0.08))
        r, c = divmod(s, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + lh + pad)
        im = extract_frame(ff, vid, t_sec, w=tw, h=th)
        if im:
            sheet.paste(im, (x0, y0 + lh))
        draw.text((x0 + 6, y0 + 5), f"{s:02d}s", fill=(240, 245, 255), font=font)
    sheet_path = os.path.join(out_dir, "contact_sheet_1fps.jpg")
    sheet.save(sheet_path, quality=90)
    notes.append(f"contact sheet (1 fps): {sheet_path}")

    rep = [f"# QC Check: {os.path.basename(vid)}", ""] + [f"- {n}" for n in notes] + [""] + ([f"- FAIL: {f}" for f in fails] if fails else ["- PASS"])
    open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("\n".join(rep))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
