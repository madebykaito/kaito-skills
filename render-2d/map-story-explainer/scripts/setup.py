"""setup.py: check what this computer has, and set up what's missing.

    python setup.py                      check only: prints what works and what's missing (changes nothing)
    python setup.py --install            pip-install the missing Python packages (numpy, pillow, websockets, imageio-ffmpeg,
                                         faster-whisper, kokoro-onnx, soundfile) into the Python you run it with
    python setup.py --get-kokoro         download the free Kokoro voice (about 340 MB) into ~/.cache/map-story/models
    python setup.py --kokoro-dir DIR     use Kokoro files you already have (kokoro-v1.0.onnx + voices-v1.0.bin)
    python setup.py --whisper DIR_OR_NAME  a faster-whisper model folder you already have (default: base.en, fetched on first use)

It writes ~/.cache/map-story/env.json, which the other scripts read. Nothing here needs an account or a key.
"""
import argparse
import importlib
import json
import os
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, ENV_FILE, env, find_browser  # noqa: E402

NEED = [("numpy", "numpy"), ("PIL", "pillow"), ("websockets", "websockets"), ("imageio_ffmpeg", "imageio-ffmpeg")]
NICE = [("faster_whisper", "faster-whisper", "word timings (without it, words are timed by loudness only)"),
        ("kokoro_onnx", "kokoro-onnx", "the free local voice"), ("soundfile", "soundfile", "used by the Kokoro voice")]
KOKORO = ["https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
          "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"]


def has(mod):
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--get-kokoro", action="store_true")
    ap.add_argument("--kokoro-dir", default=None)
    ap.add_argument("--whisper", default=None)
    a = ap.parse_args()
    os.makedirs(HOME, exist_ok=True)
    e = env()
    e["python"] = sys.executable

    missing = [pip for mod, pip in NEED if not has(mod)] + [pip for mod, pip, _ in NICE if not has(mod)]
    if a.install and missing:
        print("installing: " + " ".join(missing))
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade"] + missing, check=True)
        importlib.invalidate_caches()

    if a.kokoro_dir:
        d = os.path.abspath(os.path.expanduser(a.kokoro_dir))
        e["kokoro_model"], e["kokoro_voices"] = os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin")
    if a.get_kokoro:
        d = os.path.join(HOME, "models")
        os.makedirs(d, exist_ok=True)
        for u in KOKORO:
            p = os.path.join(d, u.rsplit("/", 1)[1])
            if not os.path.exists(p):
                print("downloading " + u)
                urllib.request.urlretrieve(u, p + ".part")
                os.replace(p + ".part", p)
        e["kokoro_model"], e["kokoro_voices"] = os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin")
    if a.whisper:
        e["whisper"] = os.path.abspath(os.path.expanduser(a.whisper)) if os.path.exists(os.path.expanduser(a.whisper)) else a.whisper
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
    for mod, pip, why in NICE:
        print("%s %-15s (optional: %s)" % (ok(has(mod)), pip, why))
    print("%s browser         %s" % (ok(chrome), chrome or "install Google Chrome or Microsoft Edge"))
    print("%s ffmpeg          %s" % (ok(e.get("ffmpeg")), e.get("ffmpeg") or "comes with imageio-ffmpeg"))
    kk = e.get("kokoro_model") and os.path.exists(e["kokoro_model"]) and os.path.exists(e.get("kokoro_voices", ""))
    print("%s Kokoro voice    %s" % (ok(kk), e.get("kokoro_model") if kk else "optional: setup.py --get-kokoro (about 340 MB) or --kokoro-dir"))
    wh = e.get("whisper") or "base.en"
    print("%s word timings   faster-whisper model %s%s" % (ok(has("faster_whisper")), wh,
          "" if e.get("whisper") else " (downloaded by faster-whisper the first time, about 140 MB; or --whisper DIR)"))
    print("%s ElevenLabs key  %s" % (ok(bool(os.environ.get("ELEVENLABS_API_KEY"))), "set" if os.environ.get("ELEVENLABS_API_KEY")
                                      else "optional: only for --engine elevenlabs and --make-sfx / --make-music"))
    need_missing = [pip for mod, pip in NEED if not has(mod)]
    print("\nsettings saved to " + ENV_FILE)
    if need_missing or not chrome:
        print("NOT READY: run  python setup.py --install  (and install Chrome or Edge if it's missing)")
    else:
        voices = ["silent", "file"] + (["kokoro"] if kk and has("kokoro_onnx") else []) + (["elevenlabs"] if os.environ.get("ELEVENLABS_API_KEY") else [])
        print("READY. Voice engines you can use now: " + ", ".join(voices))


if __name__ == "__main__":
    main()
