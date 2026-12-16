"""Encode both cuts and the cover pictures, then read the files back and print what is in them.

  out/<slug>_9x16.mp4         1080x1920, 30 fps, H.264 High, TV-range yuv420p (bt709), AAC 192k, 2-pass 9 Mbit/s
  out/<slug>_x_7x8.mp4        1008x1152, 30 fps, 2-pass, under 10 MB (the size X shows a video at in the feed)
  out/<slug>_cover_9x16.jpg   the cover picture: the frame at book.json "cover_at" seconds (default: the first spread with its tag up)
  out/<slug>_cover_7x8.jpg

  python engine/encode.py [all|9x16|7x8]
"""
import os
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

from common import ROOT, SIZES, FPS, book, slug, timeline, ffmpeg, frame_path, n_frames

FF = ffmpeg()
OUT = ROOT / "out"
SLUG = slug()
WAV = OUT / f"{SLUG}_audio.wav"
COLOR = ["-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
VF = "scale={w}:{h}:in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos,format=yuv420p,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709"
X_LIMIT = 10_000_000


def run(args):
    r = subprocess.run([FF, "-hide_banner", "-y"] + args, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise SystemExit("ffmpeg failed")
    return r.stderr


def audio_len():
    with wave.open(str(WAV)) as w:
        return w.getnframes() / w.getframerate()


def probe(path):
    r = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    return [l.strip() for l in r.stderr.splitlines() if "Duration" in l or "Stream #" in l]


def count_frames(path):
    r = subprocess.run([FF, "-hide_banner", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"frame=\s*(\d+)", r.stderr)
    return int(m[-1]) if m else -1


def two_pass(fmt, dst, video_k, audio_k, preset, level):
    w, h = SIZES[fmt]
    log = str(OUT / f"x264_2pass_{fmt}")
    base = ["-framerate", str(FPS), "-i", str(ROOT / "frames" / fmt / "f%05d.png")]
    venc = ["-vf", VF.format(w=w, h=h), "-c:v", "libx264", "-preset", preset, "-b:v", f"{video_k}k", "-maxrate", f"{int(video_k * 1.6)}k", "-bufsize", f"{int(video_k * 2.4)}k",
            "-profile:v", "high", "-level", level, "-r", str(FPS)] + COLOR + ["-passlogfile", log]
    run(base + venc + ["-pass", "1", "-an", "-f", "null", os.devnull])
    run(base + ["-i", str(WAV)] + venc + ["-pass", "2", "-c:a", "aac", "-b:a", f"{audio_k}k", "-ar", "48000", "-movflags", "+faststart", str(dst)])
    for f in os.listdir(OUT):
        if f.startswith(f"x264_2pass_{fmt}"):
            os.remove(OUT / f)


def covers():
    tl = timeline()
    t = book().get("cover_at")
    if t is None:
        t = tl["spreads"][0]["still"]
    for fmt in SIZES:
        k = min(round(float(t) * FPS), n_frames(fmt) - 1)
        p = frame_path(fmt, k)
        if p.exists():
            dst = OUT / f"{SLUG}_cover_{fmt}.jpg"
            Image.open(p).convert("RGB").save(dst, quality=92, subsampling=0)
            print(f"cover {fmt}: frame {k} ({k / FPS:.2f} s) -> {dst}")


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if not WAV.exists():
        sys.exit(f"{WAV} is missing: run the sound stage first")
    al = audio_len()
    if which in ("all", "9x16"):
        n = n_frames("9x16")
        dst = OUT / f"{SLUG}_9x16.mp4"
        # 2-pass at 9 Mbit/s (constant quality comes out more than twice as big because of the paper grain)
        two_pass("9x16", dst, 9000, 192, "slow", "4.2")
        print(f"9x16: {n} frames in, audio {al:.3f} s, video 9000 kbps 2-pass -> {dst} {dst.stat().st_size} bytes = {dst.stat().st_size / 1e6:.2f} MB")
    if which in ("all", "7x8"):
        n = n_frames("7x8")
        dst = OUT / f"{SLUG}_x_7x8.mp4"
        dur, audio_k, target = n / FPS, 128, 9.55e6
        for attempt in range(4):
            video_k = int(target * 8 / dur / 1000 - audio_k - 12)
            two_pass("7x8", dst, video_k, audio_k, "slower", "4.1")
            size = dst.stat().st_size
            print(f"7x8: {n} frames in, video {video_k} kbps 2-pass -> {dst} {size} bytes = {size / 1e6:.2f} MB ({'under' if size < X_LIMIT else 'OVER'} 10 MB)")
            if size < X_LIMIT:
                break
            target *= 0.94
    covers()
    for name in (f"{SLUG}_9x16.mp4", f"{SLUG}_x_7x8.mp4"):
        path = OUT / name
        if path.exists():
            print("---", name, f"{path.stat().st_size} bytes")
            for l in probe(path):
                print("   ", l)
            print(f"    video frames: {count_frames(path)}")


if __name__ == "__main__":
    main()
