"""Shared by the engine scripts: where the book is, which browser draws the frames, which ffmpeg encodes them."""
import json
import os
import re
import shutil
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
ROOT = ENGINE.parent                      # the book folder: book.json, sources.md, art/, engine/, stills/, frames/, out/, check/
SIZES = {"9x16": (1080, 1920), "7x8": (1008, 1152)}
FPS = 30
# WebGL on the CPU (SwiftShader): the same picture on every computer, with or without a graphics card
BROWSER_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--mute-audio",
                "--disable-background-timer-throttling", "--disable-renderer-backgrounding"]


def tools_home():
    return Path(os.environ.get("POPUP_BOOK_HOME", Path.home() / ".cache" / "popup-book-studio"))


def tools():
    p = tools_home() / "tools.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def book():
    return json.loads((ROOT / "book.json").read_text(encoding="utf-8"))


def slug(b=None):
    b = b or book()
    s = re.sub(r"[^a-z0-9]+", "_", str(b.get("slug") or b.get("title") or "popup_book").lower()).strip("_")
    return s or "popup_book"


def timeline():
    p = ROOT / "out" / "timeline.json"
    if not p.exists():
        sys.exit("out/timeline.json is missing: run the stills or the render first (render.py writes it)")
    return json.loads(p.read_text(encoding="utf-8"))


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        p = shutil.which("ffmpeg")       # fallback: an ffmpeg that is already on this computer
        if p:
            return p
        sys.exit("no ffmpeg: run the skill's scripts/setup.py (it installs imageio-ffmpeg), or install ffmpeg")


# Playwright's own Chromium lives in the tools folder. Playwright reads this when its driver starts, so it is set here, at import,
# before any script calls sync_playwright().
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(tools_home() / "pw-browsers"))


def launch(pw):
    """Open the browser setup.py chose: an installed Chrome or Edge, or Playwright's own Chromium."""
    t = tools()
    exe = t.get("browser", "")
    if exe and exe != "playwright" and Path(exe).exists():
        return pw.chromium.launch(headless=True, executable_path=exe, args=BROWSER_ARGS)
    return pw.chromium.launch(headless=True, args=BROWSER_ARGS)


def frame_path(fmt, k):
    return ROOT / "frames" / fmt / f"f{k:05d}.png"


def n_frames(fmt):
    d = ROOT / "frames" / fmt
    return len([f for f in os.listdir(d) if f.endswith(".png")]) if d.exists() else 0
