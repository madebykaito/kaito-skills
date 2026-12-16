"""setup.py: install the free tools Pop-up Book Studio needs, once per computer.

  python setup.py                      everything, then prints PY=<python to run the other scripts with>
  python setup.py --browser playwright  force Playwright's own Chromium (about 290 MB) instead of an installed Chrome or Edge
  python setup.py --browser "<path>"   use this Chrome/Chromium/Edge program

What it does:
  1. makes a Python venv in ~/.cache/popup-book-studio (set POPUP_BOOK_HOME to put it somewhere else) and installs
     numpy, Pillow, imageio-ffmpeg (brings its own ffmpeg) and Playwright: about 300 MB;
  2. picks the browser that draws the frames: Google Chrome or Microsoft Edge if one is installed and passes a WebGL test,
     otherwise it downloads Playwright's Chromium (about 290 MB more);
  3. writes tools.json there and ends with PY=<path>.
three.js is not downloaded: it ships inside the skill (engine/vendor). No account, no API key.
If a download fails (offline), it says exactly what is missing and what it can still use.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

HOME = Path(os.environ.get("POPUP_BOOK_HOME", Path.home() / ".cache" / "popup-book-studio"))
VENV = HOME / "venv"
PKGS = ["numpy", "Pillow", "imageio-ffmpeg", "playwright"]
MODS = ["numpy", "PIL", "imageio_ffmpeg", "playwright"]
HERE = Path(__file__).resolve().parent


def py_in_venv():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def find_browsers():
    cands = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    out = [c for c in cands if Path(c).exists()]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        p = shutil.which(name)
        if p and p not in out:
            out.append(p)
    return out


def can_import(py):
    r = subprocess.run([py, "-c", "import " + ", ".join(MODS)], capture_output=True, text=True)
    return r.returncode == 0, r.stderr.strip().splitlines()[-1:] if r.stderr.strip() else []


def webgl_ok(py, browser):
    env = dict(os.environ, POPUP_BOOK_HOME=str(HOME))
    r = subprocess.run([py, str(HERE / "webgl_test.py"), browser], capture_output=True, text=True, env=env)
    msg = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, (msg[-1] if msg else "no output")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--browser", default="", help='"playwright", or the path of a Chrome/Chromium/Edge program')
    a = ap.parse_args()
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or newer is needed (python.org).")
    HOME.mkdir(parents=True, exist_ok=True)
    if not py_in_venv().exists():
        print("making the Python environment in", VENV, flush=True)
        venv.create(VENV, with_pip=True)
    py = str(py_in_venv())
    r = subprocess.run([py, "-m", "pip", "install", "-q", "--upgrade", *PKGS])
    ok, why = can_import(py)
    if not ok:
        print("\nSETUP STOPPED: the Python packages are not all installed:", " ".join(why), flush=True)
        print("They are downloaded once from pypi.org (numpy, Pillow, imageio-ffmpeg, playwright). Connect to the internet and run setup.py again.", flush=True)
        sys.exit(1)
    if r.returncode != 0:
        print("pip could not reach the internet, but the packages are already there: going on", flush=True)

    chosen, tried = "", []
    order = [a.browser] if a.browser else find_browsers() + ["playwright"]
    for b in order:
        if b == "playwright":
            env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(HOME / "pw-browsers"))
            print("installing Playwright's Chromium (about 290 MB) into", HOME / "pw-browsers", flush=True)
            got = subprocess.run([py, "-m", "playwright", "install", "--only-shell", "chromium"], env=env)
            if got.returncode != 0:
                got = subprocess.run([py, "-m", "playwright", "install", "chromium"], env=env)
            if got.returncode != 0:
                tried.append(("playwright", "the download failed"))
                continue
        good, msg = webgl_ok(py, b)
        tried.append((b, msg))
        if good:
            chosen = b
            break
    for b, msg in tried:
        print(f"browser test: {b}: {msg}", flush=True)
    if not chosen:
        print("\nSETUP STOPPED: no browser passed the WebGL test. Install Google Chrome (google.com/chrome), or connect to the internet", flush=True)
        print("so Playwright's Chromium can be downloaded, and run setup.py again.", flush=True)
        sys.exit(1)
    (HOME / "tools.json").write_text(json.dumps({"browser": chosen, "python": py}, indent=1), encoding="utf-8")
    print("browser:", chosen, flush=True)
    print("setup done", flush=True)
    if "POPUP_BOOK_HOME" in os.environ:
        print("POPUP_BOOK_HOME is set: keep it set when you run the other scripts (they read tools.json from there)", flush=True)
    print("PY=" + py)


if __name__ == "__main__":
    main()
