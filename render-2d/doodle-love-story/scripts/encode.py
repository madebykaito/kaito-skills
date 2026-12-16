"""encode.py: frames + sound -> the finished MP4 in <story folder>/out/.

    python encode.py <story folder>                    build/frames + build/mix.wav -> out/<slug>.mp4
    python encode.py <story folder> --audio song.wav   use another sound file
    python encode.py <story folder> --silent           no sound track

1080x1920, 30 fps, H.264 yuv420p (BT.709), AAC 192 kb/s, fast start: plays on YouTube Shorts, TikTok, Reels, X.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_compiled, build_dir, run_ff, media_duration  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--audio", default=None)
    ap.add_argument("--silent", action="store_true")
    ap.add_argument("--crf", type=int, default=19)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    st = load_compiled(folder)
    B = build_dir(folder)
    fps, dur = st["format"].get("fps", 30), st["duration"]
    frames = os.path.join(B, "frames")
    n = int(round(dur * fps))
    miss = [k for k in range(n) if not os.path.exists(os.path.join(frames, "f%05d.jpg" % k))]
    if miss:
        sys.exit("%d of %d frames are missing (first: %d). Run render.py <story> frames" % (len(miss), n, miss[0]))
    out_dir = os.path.join(folder, "out")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "%s.mp4" % st.get("slug", "story"))
    args = ["-framerate", str(fps), "-i", os.path.join(frames, "f%05d.jpg")]
    audio = None if a.silent else (os.path.abspath(a.audio) if a.audio else os.path.join(B, "mix.wav"))
    if audio and not os.path.exists(audio):
        print("no %s: making a silent video (run sound.py first for sound)" % audio)
        audio = None
    if audio:
        args += ["-i", audio]
    args += ["-frames:v", str(n), "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-maxrate", "12M", "-bufsize", "24M", "-r", str(fps),
             "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
             "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv"]
    if audio:
        args += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-af", "apad", "-t", "%.3f" % (n / fps)]
    args += ["-movflags", "+faststart", out]
    run_ff(args)
    print("video: %s (%.1f s, %.1f MB)" % (out, media_duration(out), os.path.getsize(out) / 1e6))
    print("build/frames can be deleted now if you need the space (render.py frames makes it again)")


if __name__ == "__main__":
    main()
