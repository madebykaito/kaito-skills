"""encode.py: frames + soundtrack -> the finished vertical MP4 in <story>/out/.

    python encode.py <story folder>                   build/frames + build/mix.wav -> out/<slug>.mp4
    python encode.py <story folder> --audio song.wav  use another sound file
    python encode.py <story folder> --silent          no sound track

1080x1920, 30 fps, H.264 (yuv420p, bt709), AAC 192 kb/s, fast start: plays on YouTube Shorts, TikTok, Reels and X.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, build_dir, run_ff, media_duration, read_story_js  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--audio", default=None)
    ap.add_argument("--silent", action="store_true")
    ap.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_story(folder)
    B = build_dir(folder)
    st = read_story_js(folder)
    fps, dur = st["format"].get("fps", 30), st["duration"]
    frames = os.path.join(B, "frames")
    n = int(round(dur * fps))
    miss = [k for k in range(n) if not os.path.exists(os.path.join(frames, "f%05d.jpg" % k))]
    if miss:
        sys.exit("%d of %d frames are missing (first: %d). Run render.py <story> frames" % (len(miss), n, miss[0]))
    out_dir = os.path.join(folder, "out")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "%s.mp4" % (S.get("slug") or "story"))
    args = ["-framerate", str(fps), "-i", os.path.join(frames, "f%05d.jpg")]
    audio = None if a.silent else (os.path.abspath(a.audio) if a.audio else os.path.join(B, "mix.wav"))
    if audio and not os.path.exists(audio):
        print("no %s: making a silent video (run sound.py first for sound)" % audio)
        audio = None
    if audio:
        args += ["-i", audio]
    args += ["-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-maxrate", "16M", "-bufsize", "32M", "-r", str(fps),
             "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
             "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv"]
    if audio:
        args += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-af", "apad", "-t", "%.3f" % (n / fps)]
    args += ["-movflags", "+faststart", out]
    run_ff(args)
    print("video: %s (%.1f s, %.1f MB)" % (out, media_duration(out), os.path.getsize(out) / 1e6))
    print("next: python check.py %s   (build/frames can be deleted once you're happy)" % a.folder)


if __name__ == "__main__":
    main()
