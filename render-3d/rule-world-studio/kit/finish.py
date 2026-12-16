"""finish.py: Burn one-word yellow captions + coin pops and encode 1080x1920 30fps MP4 with voice.

Voice-only by default (zero code-generated music or SFX). Pass --music only for external tracks.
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
import captions


def load_env():
    env_path = os.path.join(KIT, "env.json")
    if not os.path.exists(env_path):
        sys.exit("Missing kit/env.json. Run: python kit/setup.py")
    return json.load(open(env_path, encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description="Composite yellow captions + money pops and encode MP4.")
    ap.add_argument("story", help="Story folder with frames/, words.json, voice.wav, plan.json")
    ap.add_argument("--out", default=None, help="Output MP4 path (default: STORY/final.mp4)")
    ap.add_argument("--crf", type=int, default=18, help="H.264 CRF quality (default 18)")
    args = ap.parse_args()

    env = load_env()
    ff = env["ffmpeg"]
    story_dir = os.path.abspath(args.story)
    frames_dir = os.path.join(story_dir, "frames")
    words_path = os.path.join(story_dir, "words.json")
    plan_path = os.path.join(story_dir, "plan.json")
    voice_path = os.path.join(story_dir, "voice.wav")
    out_mp4 = os.path.abspath(args.out) if args.out else os.path.join(story_dir, "final.mp4")

    frame_files = sorted(glob.glob(os.path.join(frames_dir, "*.jpg")) + glob.glob(os.path.join(frames_dir, "*.png")))
    if not frame_files:
        sys.exit(f"No rendered frames in {frames_dir}")
    words = json.load(open(words_path, encoding="utf-8")) if os.path.exists(words_path) else []
    plan = json.load(open(plan_path, encoding="utf-8")) if os.path.exists(plan_path) else {}
    fps = int(plan.get("fps", 30))
    pops = plan.get("pops", [])

    ov = captions.CaptionOverlay(words, pops=pops)

    cmd = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "1080x1920", "-r", str(fps), "-i", "-",
    ]
    if os.path.exists(voice_path):
        cmd.extend(["-i", voice_path, "-c:a", "aac", "-b:a", "192k", "-shortest"])
    else:
        cmd.append("-an")
    cmd.extend([
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", str(args.crf), "-preset", "medium", "-movflags", "+faststart",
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
            ov.composite_on_frame(im, t_sec)
            proc.stdin.write(im.tobytes())
            if (idx + 1) % 200 == 0 or (idx + 1) == len(frame_files):
                print(f"  encoded {idx + 1}/{len(frame_files)} frames ({time.time() - t0:.1f}s)")
    finally:
        proc.stdin.close()
    rc = proc.wait()
    dt = time.time() - t0
    if rc != 0:
        sys.exit(f"ffmpeg failed with code {rc}")

    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    stats = {
        "out_mp4": out_mp4,
        "frames": len(frame_files),
        "fps": fps,
        "duration_s": round(len(frame_files) / float(fps), 2),
        "size_mb": round(size_mb, 2),
        "encode_seconds": round(dt, 2),
        "voice_only": os.path.exists(voice_path),
    }
    with open(os.path.join(story_dir, "finish_stats.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)
    print(f"FINISH OK: {out_mp4} ({stats['duration_s']} s, {size_mb:.2f} MB, {dt:.2f} s)")


if __name__ == "__main__":
    main()
