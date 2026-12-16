"""finish.py: Composite animated top HUD onto rendered frames and encode a SILENT 1080x1920 H.264 MP4.

Uses imageio_ffmpeg's bundled ffmpeg binary (saved in kit/env.json).
Zero code-generated audio! Outputs a clean silent MP4 by default.
Pass --audio path/to/external_sfx.wav ONLY if you have external recorded/ElevenLabs SFX to mux.

Usage:
  python kit/finish.py STORY
  python kit/finish.py STORY --out STORY/final_silent.mp4
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time
from PIL import Image

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import hud


def load_env():
    env_path = os.path.join(KIT, "env.json")
    if not os.path.exists(env_path):
        sys.exit("Missing kit/env.json. Run: python kit/setup.py")
    return json.load(open(env_path, encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description="Composite HUD and encode silent 1080x1920 30fps H.264 MP4.")
    ap.add_argument("story", help="Story/run directory containing plan.json and frames/")
    ap.add_argument("--out", default=None, help="Output MP4 path (default: STORY/final_silent.mp4)")
    ap.add_argument("--audio", default=None, help="Optional external SFX WAV/MP3 to mux (default: silent)")
    ap.add_argument("--crf", type=int, default=17, help="H.264 CRF quality (default 17)")
    args = ap.parse_args()

    env = load_env()
    ff = env["ffmpeg"]
    story_dir = os.path.abspath(args.story)
    plan_path = os.path.join(story_dir, "plan.json")
    frames_dir = os.path.join(story_dir, "frames")
    out_mp4 = os.path.abspath(args.out) if args.out else os.path.join(story_dir, "final_silent.mp4")

    if not os.path.exists(plan_path):
        sys.exit(f"Missing plan.json: {plan_path}")
    frame_files = sorted(glob.glob(os.path.join(frames_dir, "*.jpg")) + glob.glob(os.path.join(frames_dir, "*.png")))
    if not frame_files:
        sys.exit(f"No rendered frames found in {frames_dir}")

    plan = json.load(open(plan_path, encoding="utf-8"))
    fps = int(plan.get("fps", 30))
    hud_r = hud.HudRenderer(plan)

    cmd = [
        ff,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-r",
        str(fps),
        "-i",
        "-",
    ]
    if args.audio:
        cmd.extend(["-i", os.path.abspath(args.audio), "-c:a", "aac", "-b:a", "192k", "-shortest"])
    else:
        cmd.append("-an")

    cmd.extend([
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        str(args.crf),
        "-preset",
        "medium",
        "-movflags",
        "+faststart",
        out_mp4,
    ])

    t0 = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for idx, fp in enumerate(frame_files):
            t_sec = idx / float(fps)
            im = Image.open(fp).convert("RGB")
            if im.size != (1080, 1920):
                im = im.resize((1080, 1920), Image.Resampling.LANCZOS)
            hud_r.composite_on_frame(im, t_sec)
            proc.stdin.write(im.tobytes())
            if (idx + 1) % 100 == 0 or (idx + 1) == len(frame_files):
                print(f"  encoded {idx + 1}/{len(frame_files)} frames ({time.time() - t0:.1f}s)")
    finally:
        proc.stdin.close()
    rc = proc.wait()
    dt = time.time() - t0
    if rc != 0:
        sys.exit(f"ffmpeg encode failed with code {rc}")

    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    stats = {
        "out_mp4": out_mp4,
        "frames": len(frame_files),
        "fps": fps,
        "duration_s": round(len(frame_files) / float(fps), 3),
        "silent": args.audio is None,
        "size_mb": round(size_mb, 2),
        "encode_seconds": round(dt, 2),
    }
    with open(os.path.join(story_dir, "finish_stats.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)
    print(f"FINISH OK: {out_mp4} ({stats['duration_s']} s, {size_mb:.2f} MB, {dt:.2f} s)")


if __name__ == "__main__":
    main()
