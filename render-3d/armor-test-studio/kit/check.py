"""check.py: Automated QC + labeled 1 fps contact sheet + 390px phone preview for armor-test-studio.

Checks:
  - Resolution 1080x1920, 30 fps, H.264 yuv420p
  - Duration 15 to 35 s (sweet spot 18 to 24 s)
  - Silent stream verified (default) or external audio noted
  - Zero black frames, zero single-frame flashes
  - Generates check/contact_sheet_1fps.jpg, check/phone_390px.jpg, and check/report.md

Usage:
  python kit/check.py STORY [video_filename]
"""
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
import hud


def load_env():
    env_path = os.path.join(KIT, "env.json")
    if not os.path.exists(env_path):
        sys.exit("Missing kit/env.json. Run: python kit/setup.py")
    return json.load(open(env_path, encoding="utf-8"))


def ff(ff_bin, args, text=True):
    return subprocess.run([ff_bin, "-hide_banner"] + args, capture_output=True, text=text)


def extract_frame_rgb(ff_bin, vid, t_sec, w=1080, h=1920):
    proc = subprocess.run(
        [
            ff_bin,
            "-loglevel",
            "error",
            "-ss",
            f"{t_sec:.3f}",
            "-i",
            vid,
            "-frames:v",
            "1",
            "-vf",
            f"scale={w}:{h}",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
    )
    expected = w * h * 3
    if len(proc.stdout) < expected:
        return None
    return Image.frombytes("RGB", (w, h), proc.stdout[:expected])


def make_contact_sheet_1fps(ff_bin, vid, dur_s, out_path):
    """Build a crisp 1-frame-per-second labeled contact sheet (0s..floor(dur)s)."""
    n_secs = max(1, int(math.ceil(dur_s)))
    times = [min(float(s) + 0.05 if s == 0 else float(s), max(0.0, dur_s - 0.05)) for s in range(n_secs)]
    cols = 5
    rows = (len(times) + cols - 1) // cols
    tw, th = 270, 480
    lh = 34
    pad = 10
    W = cols * tw + (cols + 1) * pad
    H = rows * (th + lh) + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (20, 22, 28))
    draw = ImageDraw.Draw(sheet)
    font = hud._load_font(22)

    for idx, t_sec in enumerate(times):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + lh + pad)
        im = extract_frame_rgb(ff_bin, vid, t_sec, w=tw, h=th)
        if im is not None:
            sheet.paste(im, (x0, y0 + lh))
        draw.text((x0 + 8, y0 + 6), f"{idx:02d}s ({t_sec:.2f}s)", fill=(240, 245, 255), font=font)

    sheet.save(out_path, quality=92)
    return out_path


def make_phone_sheet(ff_bin, vid, plan, dur_s, out_path):
    """Build a 390px phone-width visual legibility check of hook + key hits + verdicts."""
    picks = [("Hook", 0.05)]
    for i, t in enumerate(plan.get("tiers", []), 1):
        hit = t.get("hit_s", (t["start_s"] + t["end_s"]) * 0.5)
        ver = t.get("verdict_s", t["end_s"] - 0.5)
        picks.append((f"T{i} Hit", min(hit + 0.08, dur_s - 0.05)))
        picks.append((f"T{i} Verdict", min(ver + 0.45, dur_s - 0.05)))

    tw, th = 390, 693
    lh = 38
    pad = 14
    cols = min(4, len(picks))
    rows = (len(picks) + cols - 1) // cols
    W = cols * tw + (cols + 1) * pad
    H = rows * (th + lh) + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    font = hud._load_font(24)

    for idx, (label, t_sec) in enumerate(picks):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + lh + pad)
        im = extract_frame_rgb(ff_bin, vid, t_sec, w=tw, h=th)
        if im is not None:
            sheet.paste(im, (x0, y0 + lh))
        draw.text((x0 + 8, y0 + 6), f"{label} ({t_sec:.2f}s)", fill=(242, 246, 255), font=font)

    sheet.save(out_path, quality=92)
    return out_path


def main():
    ap = argparse.ArgumentParser(description="QC check + 1 fps contact sheet for armor-test-studio.")
    ap.add_argument("story", help="Story/run directory")
    ap.add_argument("video", nargs="?", default="final_silent.mp4", help="Video filename inside STORY")
    ap.add_argument("--allow-audio", action="store_true", help="Allow audio stream (if external SFX was muxed)")
    args = ap.parse_args()

    env = load_env()
    ff_bin = env["ffmpeg"]
    story_dir = os.path.abspath(args.story)
    vid = os.path.join(story_dir, args.video) if not os.path.isabs(args.video) else args.video
    out_dir = os.path.join(story_dir, "check")
    os.makedirs(out_dir, exist_ok=True)

    if not os.path.exists(vid):
        sys.exit(f"Missing video: {vid}")

    fails, notes = [], []
    probe = ff(ff_bin, ["-i", vid]).stderr

    m_dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", probe)
    dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)) if m_dur else 0.0
    m_res = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", probe)
    w, h = (int(m_res.group(1)), int(m_res.group(2))) if m_res else (0, 0)
    m_fps = re.search(r"(\d+(?:\.\d+)?) fps", probe)
    fps = float(m_fps.group(1)) if m_fps else 0.0
    has_audio = "Audio:" in probe
    has_h264 = "h264" in probe.lower()
    has_yuv420p = "yuv420p" in probe.lower()

    notes.append(f"video: {os.path.basename(vid)} ({os.path.getsize(vid) / (1024 * 1024):.2f} MB)")
    notes.append(f"size: {w}x{h}, fps: {fps:.2f}, duration: {dur:.2f} s")
    notes.append(f"codec: h264={has_h264}, yuv420p={has_yuv420p}, audio_stream={has_audio}")

    if (w, h) != (1080, 1920):
        fails.append(f"size is {w}x{h}, expected 1080x1920")
    if abs(fps - 30.0) > 0.2:
        fails.append(f"fps is {fps:.2f}, expected 30")
    if not (15.0 <= dur <= 35.0):
        fails.append(f"duration {dur:.2f} s outside 15 to 35 s Short range")
    if not has_h264 or not has_yuv420p:
        fails.append("video must be H.264 (libx264) yuv420p")
    if has_audio and not args.allow_audio:
        fails.append("unexpected audio stream found (proof render must be silent; pass --allow-audio for external SFX)")

    # Frame brightness & glitch check at 15 fps
    W, Hh = 72, 128
    raw = subprocess.run(
        [ff_bin, "-loglevel", "error", "-i", vid, "-vf", f"fps=15,scale={W}:{Hh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
    ).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, Hh, W, 3).astype(np.int16)
    lum = arr.mean(axis=(1, 2, 3))
    black = int((lum < 12).sum())
    dm = np.abs(np.diff(arr, axis=0)).mean(axis=(1, 2, 3))
    flash = [
        i for i in range(1, len(dm) - 1)
        if dm[i - 1] > 42 and dm[i] > 42 and np.abs(arr[i + 1] - arr[i - 1]).mean() < 12
    ]
    notes.append(f"mean luma: min={lum.min():.1f}, median={np.median(lum):.1f}, max={lum.max():.1f}")
    notes.append(f"black frames: {black}, single-frame glitches: {len(flash)}")
    if black > 0:
        fails.append(f"{black} black frames detected")
    if flash:
        fails.append(f"{len(flash)} single-frame flashes near {[round(i / 15.0, 2) for i in flash[:5]]} s")

    # Contact sheet (1 fps) + 390px phone legibility sheet
    plan_path = os.path.join(story_dir, "plan.json")
    plan = json.load(open(plan_path, encoding="utf-8")) if os.path.exists(plan_path) else {"tiers": []}
    sheet_path = make_contact_sheet_1fps(ff_bin, vid, dur, os.path.join(out_dir, "contact_sheet_1fps.jpg"))
    phone_path = make_phone_sheet(ff_bin, vid, plan, dur, os.path.join(out_dir, "phone_390px.jpg"))
    notes.append(f"contact sheet (1 fps): {sheet_path}")
    notes.append(f"phone 390px sheet: {phone_path}")

    report_lines = (
        [f"# QC Check: {os.path.basename(vid)}", ""]
        + [f"- {n}" for n in notes]
        + [""]
        + ([f"- FAIL: {f}" for f in fails] if fails else ["- PASS"])
    )
    report_path = os.path.join(out_dir, "report.md")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(report_lines) + "\n")

    print("\n".join(report_lines))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
