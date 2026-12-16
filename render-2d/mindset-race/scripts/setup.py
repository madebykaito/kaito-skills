"""setup.py: check what this computer has, and set up what's missing.

    python setup.py              check only: prints what works and what's missing (changes nothing)
    python setup.py --install    pip-install the missing Python packages (numpy, pillow, websockets, imageio-ffmpeg)
                                 into the Python you run it with

The pictures are drawn by Google Chrome or Microsoft Edge running headless (no window opens). ffmpeg comes
inside the imageio-ffmpeg package. It writes ~/.cache/mindset-race/env.json, which the other scripts read.
Nothing here needs an account, a key or a paid tool.
"""
import argparse
import importlib
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, ENV_FILE, SKILL, env, find_browser  # noqa: E402

NEED = [("numpy", "numpy"), ("PIL", "pillow"), ("websockets", "websockets"), ("imageio_ffmpeg", "imageio-ffmpeg")]


def has(mod):
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args()
    os.makedirs(HOME, exist_ok=True)
    e = env()
    e["python"] = sys.executable
    missing = [pip for mod, pip in NEED if not has(mod)]
    if a.install and missing:
        print("installing: " + " ".join(missing))
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade"] + missing, check=True)
        importlib.invalidate_caches()
    chrome = find_browser()
    if chrome:
        e["chrome"] = chrome
    try:
        import imageio_ffmpeg
        e["ffmpeg"] = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    json.dump(e, open(ENV_FILE, "w", encoding="utf-8"), indent=1)
    ok = lambda b: "ok     " if b else "MISSING"  # noqa: E731
    print("Python      %s" % sys.executable)
    for mod, pip in NEED:
        print("%s %-15s (needed)" % (ok(has(mod)), pip))
    print("%s browser         %s" % (ok(chrome), chrome or "install Google Chrome or Microsoft Edge"))
    print("%s ffmpeg          %s" % (ok(e.get("ffmpeg")), e.get("ffmpeg") or "comes with imageio-ffmpeg"))
    font = os.path.exists(os.path.join(SKILL, "fonts", "Oswald.ttf"))
    print("%s font            %s" % (ok(font), "fonts/Oswald.ttf" if font else "fonts/Oswald.ttf is missing from the kit"))
    print("\nsettings saved to " + ENV_FILE)
    if [pip for mod, pip in NEED if not has(mod)] or not chrome or not font:
        print("NOT READY: run  python setup.py --install  (and install Chrome or Edge if it's missing)")
    else:
        print("READY. Music and sound effects are optional files you bring (see sounds/README.md).")


if __name__ == "__main__":
    main()
