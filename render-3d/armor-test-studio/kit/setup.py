"""setup.py: checks the local environment and writes kit/env.json.

Verifies without installing or downloading anything:
  - Python 3 with Pillow, numpy, and imageio_ffmpeg (provides ffmpeg binary)
  - Blender (tested on Blender 5.2.3 LTS)

Run:
  python kit/setup.py
  python kit/setup.py --blender /path/to/blender.exe
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))


def find_blender(override=None):
    if override and os.path.exists(override):
        return os.path.abspath(override)
    env_b = os.environ.get("BLENDER")
    if env_b and os.path.exists(env_b):
        return os.path.abspath(env_b)
    w = shutil.which("blender")
    if w:
        return os.path.abspath(w)
    candidates = []
    for base in (r"C:\Program Files\Blender Foundation", "/Applications/Blender.app/Contents/MacOS"):
        if os.path.isdir(base):
            candidates.extend(sorted(glob.glob(os.path.join(base, "Blender*", "blender.exe")), reverse=True))
            mac_bin = os.path.join(base, "Blender")
            if os.path.exists(mac_bin):
                candidates.append(mac_bin)
    return os.path.abspath(candidates[0]) if candidates else None


def find_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    w = shutil.which("ffmpeg")
    return os.path.abspath(w) if w else None


def get_version(cmd):
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=15)
        return out.strip().splitlines()[0]
    except Exception as exc:
        return f"error: {exc}"


def main():
    ap = argparse.ArgumentParser(description="Verify local armor-test-studio toolchain and write kit/env.json.")
    ap.add_argument("--blender", default=None, help="Path to blender executable")
    args = ap.parse_args()

    errors = []
    for mod in ("PIL", "numpy"):
        try:
            __import__(mod)
        except ImportError:
            errors.append(f"Missing Python module: {mod}")

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        errors.append("Missing ffmpeg (install imageio-ffmpeg or put ffmpeg on PATH)")

    blender = find_blender(args.blender)
    if not blender:
        errors.append("Missing Blender (tested on Blender 5.2.3 LTS; pass --blender or set BLENDER env var)")

    blender_ver = get_version([blender, "--version"]) if blender else None

    env = {
        "python": os.path.abspath(sys.executable),
        "blender": blender,
        "blender_version": blender_ver,
        "ffmpeg": ffmpeg,
    }

    env_path = os.path.join(KIT, "env.json")
    with open(env_path, "w", encoding="utf-8") as fh:
        json.dump(env, fh, indent=2)

    print("armor-test-studio environment:")
    for k, v in env.items():
        print(f"  {k}: {v}")

    if errors:
        print("\nSETUP FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    print(f"\nOK: wrote {env_path}")


if __name__ == "__main__":
    main()
