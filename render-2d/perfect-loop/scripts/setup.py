"""setup.py: install the free tools perfect-loop needs, once per computer.

python setup.py
Makes a Python venv in ~/.cache/perfect-loop with numpy, Pillow, imageio-ffmpeg (a bundled ffmpeg) and
Playwright. Uses Google Chrome or Microsoft Edge if one is installed, else downloads Playwright's free
Chromium. Prints PY=<python> at the end: run every other script with that Python.
"""
import os, shutil, subprocess, sys, venv
from pathlib import Path

HOME = Path(os.environ.get("PERFECT_LOOP_HOME", Path.home() / ".cache" / "perfect-loop"))
VENV = HOME / "venv"
PKGS = ["numpy", "Pillow", "imageio-ffmpeg", "playwright"]


def py_in_venv():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def find_browser():
    cands = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in cands:
        if Path(c).exists():
            return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        p = shutil.which(name)
        if p:
            return p
    return ""


def main():
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10+ is needed (python.org).")
    HOME.mkdir(parents=True, exist_ok=True)
    if not py_in_venv().exists():
        print("making the venv in", VENV, flush=True)
        venv.create(VENV, with_pip=True)
    py = str(py_in_venv())
    subprocess.run([py, "-m", "pip", "install", "-q", "--upgrade", *PKGS], check=True)
    browser = find_browser()
    if browser:
        print("browser:", browser, flush=True)
    else:
        print("no Chrome or Edge found, installing Playwright's free Chromium", flush=True)
        subprocess.run([py, "-m", "playwright", "install", "chromium"], check=True)
    (HOME / "browser.txt").write_text(browser, encoding="utf-8")
    print("setup done", flush=True)
    if "PERFECT_LOOP_HOME" in os.environ:
        print("PERFECT_LOOP_HOME is set: keep it set for make.py too (it reads browser.txt from there)", flush=True)
    print("PY=" + py)


if __name__ == "__main__":
    main()
