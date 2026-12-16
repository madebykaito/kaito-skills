"""setup.py: check and install everything once. Free tools only, no accounts, no keys.

    python kit/setup.py                 find Blender + ffmpeg, install the Python packages, fetch the free sky, font and voice
    python kit/setup.py --blender PATH  if Blender is somewhere unusual
    python kit/setup.py --offline       no downloads: Blender's own sky, your computer's bold font and voice

What it fetches (each once, each optional, each with a fallback):
  - a cloudy-sky picture (HDRI) from Poly Haven, CC0 public domain:  kloofendal_48d_partly_cloudy_puresky, 2k, about 6 MB
      fallback: Blender's built-in sky (no clouds)
  - the Montserrat font from Google Fonts, SIL Open Font License        fallback: a bold font already on your computer
  - Kokoro voice files (kokoro-onnx, Apache-2.0), about 340 MB           fallback: your computer's own voice
Writes kit/env.json.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import urllib.request

KIT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(KIT, "assets")
SKY_URL = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/kloofendal_48d_partly_cloudy_puresky_2k.hdr"
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf"
FONT_LICENSE_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/OFL.txt"
KOKORO_URLS = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
PACKAGES = ["pillow", "numpy", "imageio-ffmpeg", "faster-whisper", "soundfile"]
SYSTEM_FONTS = ["C:/Windows/Fonts/seguibl.ttf", "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/Library/Fonts/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"]


def find_blender(override=None):
    if override and os.path.exists(override):
        return override
    if os.environ.get("BLENDER") and os.path.exists(os.environ["BLENDER"]):
        return os.environ["BLENDER"]
    w = shutil.which("blender")
    if w:
        return w
    cands = []
    for pat in (r"C:\Program Files\Blender Foundation\Blender*\blender.exe", "/Applications/Blender.app/Contents/MacOS/Blender",
                os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender"), "/snap/bin/blender", "/usr/bin/blender"):
        cands += glob.glob(pat)
    return sorted(cands, reverse=True)[0] if cands else None


def fetch(url, dst, what):
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print(f"  have {what}")
        return True
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        print(f"  downloading {what} ...", flush=True)
        req = urllib.request.Request(url, headers={"User-Agent": "military-history-explainers-setup"})
        with urllib.request.urlopen(req, timeout=120) as r, open(dst + ".part", "wb") as f:
            shutil.copyfileobj(r, f)
        os.replace(dst + ".part", dst)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  could not download {what} ({e}); using the fallback")
        if os.path.exists(dst + ".part"):
            os.remove(dst + ".part")
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--no-kokoro", action="store_true", help="skip the 340 MB voice files (your computer's voice is used)")
    ap.add_argument("--sky", help="use this .hdr sky instead of downloading one")
    ap.add_argument("--font", help="use this .ttf instead of downloading Montserrat")
    a = ap.parse_args()
    problems = []
    if sys.version_info < (3, 10):
        problems.append("Python 3.10 or newer is needed")
    print("1/5 Python packages")
    missing = []
    for pkg, mod in (("pillow", "PIL"), ("numpy", "numpy"), ("imageio-ffmpeg", "imageio_ffmpeg"), ("faster-whisper", "faster_whisper"), ("soundfile", "soundfile")):
        try:
            __import__(mod)
        except Exception:
            missing.append(pkg)
    if missing and not a.offline:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet"] + missing)
    print("2/5 Blender")
    blender = find_blender(a.blender)
    ver = None
    if not blender:
        problems.append("Blender not found: install it free from blender.org (4.2 or newer), then run this again")
    else:
        out = subprocess.run([blender, "-b", "--factory-startup", "--version"], capture_output=True, text=True).stdout
        ver = (out.strip().splitlines() or ["?"])[0]
        print("  ", ver)
    print("3/5 ffmpeg")
    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        problems.append("ffmpeg missing: pip install imageio-ffmpeg")
    print("4/5 sky and font")
    sky = a.sky if a.sky and os.path.exists(a.sky) else None
    if not sky and not a.offline and fetch(SKY_URL, os.path.join(ASSETS, "sky_2k.hdr"), "the CC0 cloudy sky (Poly Haven)"):
        sky = os.path.join(ASSETS, "sky_2k.hdr")
    elif not sky and os.path.exists(os.path.join(ASSETS, "sky_2k.hdr")):
        sky = os.path.join(ASSETS, "sky_2k.hdr")
    font = a.font if a.font and os.path.exists(a.font) else None
    if not font and not a.offline:
        if fetch(FONT_URL, os.path.join(ASSETS, "fonts", "Montserrat.ttf"), "the Montserrat font (OFL)"):
            font = os.path.join(ASSETS, "fonts", "Montserrat.ttf")
            fetch(FONT_LICENSE_URL, os.path.join(ASSETS, "fonts", "OFL.txt"), "the font licence")
    if not font:
        font = next((f for f in SYSTEM_FONTS if os.path.exists(f)), None)
    print("   sky:", sky or "Blender's own sky (no clouds)")
    print("   font:", font or "Pillow's default (install any bold font)")
    print("5/5 free voice")
    kmodel = os.path.join(ASSETS, "kokoro", "kokoro-v1.0.onnx")
    kvoices = os.path.join(ASSETS, "kokoro", "voices-v1.0.bin")
    have_k = False
    if not a.offline and not a.no_kokoro:
        try:
            __import__("kokoro_onnx")
        except Exception:
            subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "kokoro-onnx"])
        have_k = all(fetch(u, os.path.join(ASSETS, "kokoro", n), n) for n, u in KOKORO_URLS.items())
    print("   voice:", "Kokoro (free, on your computer)" if have_k or (os.path.exists(kmodel) and os.path.exists(kvoices)) else "your computer's own voice")
    env = {"blender": blender, "blender_version": ver, "ffmpeg": ffmpeg, "sky_hdr": sky, "sky_strength": 1.15, "sky_rotation": 0.0,
           "look": "AgX - Punchy", "exposure": 0.0,
           "font": font, "kokoro_model": kmodel, "kokoro_voices": kvoices}
    json.dump(env, open(os.path.join(KIT, "env.json"), "w", encoding="utf-8"), indent=1)
    if problems:
        print("\nFIX FIRST:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("\nREADY. env.json written.")


if __name__ == "__main__":
    main()
