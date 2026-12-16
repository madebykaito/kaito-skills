"""setup.py: Detect Blender, Python packages, ffmpeg, and optional local TTS for rule-world-studio.

Writes kit/env.json. Never installs packages or downloads anything automatically.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))


def find_blender():
    if os.environ.get("BLENDER") and os.path.exists(os.environ["BLENDER"]):
        return os.environ["BLENDER"]
    w = shutil.which("blender")
    if w:
        return w
    candidates = [
        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def blender_version(exe):
    if not exe:
        return None
    try:
        out = subprocess.check_output([exe, "--version"], text=True, stderr=subprocess.STDOUT, timeout=15)
        return out.splitlines()[0].strip()
    except Exception:
        return None


def find_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    return shutil.which("ffmpeg")


def main():
    bl = find_blender()
    ff = find_ffmpeg()
    pkgs = {}
    for mod in ("PIL", "numpy", "imageio_ffmpeg", "faster_whisper", "kokoro", "kokoro_onnx", "piper", "soundfile"):
        pkgs[mod] = importlib.util.find_spec(mod) is not None

    env = {
        "python": sys.executable,
        "blender": bl,
        "blender_version": blender_version(bl),
        "ffmpeg": ff,
        "packages": pkgs,
    }
    out_p = os.path.join(KIT, "env.json")
    with open(out_p, "w", encoding="utf-8") as fh:
        json.dump(env, fh, indent=2)
    print(json.dumps(env, indent=2))
    if not bl:
        sys.exit("Blender not found. Install Blender 4.2+ LTS (5.2 recommended) or set BLENDER env var.")
    if not ff:
        sys.exit("ffmpeg not found. Install imageio-ffmpeg or add ffmpeg to PATH.")


if __name__ == "__main__":
    main()
