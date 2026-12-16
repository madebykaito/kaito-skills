"""encode.py: frames + soundtrack -> the finished MP4 in <story>/out/.

    python encode.py <story folder>                 build/frames + build/mix.wav -> out/<slug>_16x9.mp4
    python encode.py <story folder> --vertical      build/frames_9x16 -> out/<slug>_9x16.mp4
    python encode.py <story folder> --audio build/voice.wav     use another sound file
    python encode.py <story folder> --silent        no sound track

H.264 (capped at 14 Mb/s so the paper grain doesn't blow up the file), yuv420p, 30 fps (from story.json),
AAC 192 kb/s, fast start: plays on X, YouTube and phones.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, build_dir, run_ff, media_duration  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--audio", default=None)
    ap.add_argument("--silent", action="store_true")
    ap.add_argument("--crf", type=int, default=20)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_story(folder)
    B = build_dir(folder)
    sfx = "_9x16" if a.vertical else ""
    js = open(os.path.join(B, "story%s.js" % sfx), encoding="utf-8").read()
    st = json.loads(js[js.index("=") + 1:].rstrip().rstrip(";"))
    fps, dur = st["format"].get("fps", 30), st["duration"]
    frames = os.path.join(B, "frames" + sfx)
    n = int(round(dur * fps))
    miss = [k for k in range(n) if not os.path.exists(os.path.join(frames, "f%05d.jpg" % k))]
    if miss:
        sys.exit("%d of %d frames are missing (first: %d). Run render.py <story> frames%s" % (len(miss), n, miss[0], " --vertical" if a.vertical else ""))
    out_dir = os.path.join(folder, "out")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "%s_%s.mp4" % (S.get("slug", "story"), "9x16" if a.vertical else "16x9"))
    args = ["-framerate", str(fps), "-i", os.path.join(frames, "f%05d.jpg")]
    audio = None if a.silent else (os.path.abspath(a.audio) if a.audio else os.path.join(B, "mix.wav"))
    if audio and not os.path.exists(audio):
        print("no %s: making a silent video (run sound.py first for sound)" % audio)
        audio = None
    if audio:
        args += ["-i", audio]
    args += ["-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-maxrate", "14M", "-bufsize", "28M", "-r", str(fps),
             "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
             "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv"]
    if audio:
        args += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-af", "apad", "-t", "%.3f" % (n / fps)]
    args += ["-movflags", "+faststart", out]
    run_ff(args)
    print("video: %s (%.1f s, %.1f MB)" % (out, media_duration(out), os.path.getsize(out) / 1e6))
    print("build/frames%s can be deleted now if you need the space (render.py frames makes it again)" % sfx)


if __name__ == "__main__":
    main()
