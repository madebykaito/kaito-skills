"""Decode an export, verify delivery specs and flag suspicious frames for review."""
import argparse
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path
import numpy as np

def inspect_frames(path):
    cmd = ["ffmpeg","-v","error","-xerror","-nostdin","-i",path,"-map","0:v:0",
           "-vf","scale=128:72:flags=area,format=gray","-fps_mode","passthrough",
           "-pix_fmt","gray","-f","rawvideo","pipe:1"]
    previous = older = None
    diff = []
    flashes = []
    count = 0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while True:
            frame = proc.stdout.read(128*72)
            if not frame:
                break
            if len(frame)!=128*72:
                raise RuntimeError("Partial frame in decoder output")
            current = np.frombuffer(frame,np.uint8).astype(np.int16)
            if previous is not None:
                diff.append(float(np.abs(previous-current).mean()))
            if older is not None:
                # A flash or dropout often appears and disappears in one frame.
                excursion = np.minimum(abs(previous-current),abs(previous-older))
                mask = (excursion>35) & (abs(older-current)<12)
                if mask.mean()>.032:
                    flashes.append(count-1)
            older, previous = previous, current
            count += 1
    if proc.returncode or count==0:
        raise RuntimeError("Video decode failed")
    return count, flashes, [int(i)+1 for i in np.argsort(diff)[::-1][:6]]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video",type=Path)
    parser.add_argument("--fps",type=int)
    parser.add_argument("--seconds",type=float)
    parser.add_argument("--size",help="Expected dimensions, e.g. 1920x1080")
    parser.add_argument("--audio",choices=["yes","no"])
    args = parser.parse_args()
    path = str(args.video.resolve(strict=True))
    data = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                                              "-of","json",path]))["streams"]
    v = next(item for item in data if item["codec_type"]=="video")
    a = next((item for item in data if item["codec_type"]=="audio"),None)
    fps = float(Fraction(v["avg_frame_rate"]))
    size = f"{v['width']}x{v['height']}"
    n, flashes, cuts = inspect_frames(path)
    duration = float(v.get("duration",n/fps))
    print(f"{size} | {fps:g} fps | {n} frames | {duration:.4f} s | {v['codec_name']}")
    print("Color tags", {k:v.get(k,"unknown") for k in
                         ("pix_fmt","color_range","color_space","color_primaries","color_transfer")})
    print("Inspect isolated changes (zero-based frames)",flashes[:24])
    print("Largest transitions into frames",cuts)
    errors = []
    if args.fps and abs(fps-args.fps)>.001:
        errors.append("Unexpected average frame rate")
    if args.size and args.size.lower()!=size:
        errors.append("Unexpected dimensions")
    if args.seconds and abs(duration-args.seconds)>.5/fps:
        errors.append("Unexpected video duration")
    if args.seconds and args.fps and n!=round(args.seconds*args.fps):
        errors.append("Unexpected frame count")
    if args.audio and (args.audio=="yes")!=(a is not None):
        errors.append("Unexpected audio presence")
    if a:
        print(f"Audio | {a['codec_name']} | {a['sample_rate']} Hz | {a['channels']} channels")
        if "duration" in a and abs(float(a["duration"])-duration)>max(1/fps,.025):
            errors.append("Audio and video duration differ")
        proc = subprocess.run(["ffmpeg","-hide_banner","-nostdin","-nostats","-xerror","-i",path,
             "-map","0:a:0","-af","ebur128=peak=true:framelog=verbose","-f","null","-"],
              stderr=subprocess.PIPE,check=True)
        summary = proc.stderr.decode(errors="replace").split("Summary:")[-1]
        for line in summary.splitlines():
            if re.match(r"^\s*(I|Peak):",line):
                print(line.strip())
    if errors:
        raise SystemExit(", ".join(errors))
    print("Decode and requested specifications passed. Review flagged frames and listen separately.")

if __name__=="__main__":
    main()
