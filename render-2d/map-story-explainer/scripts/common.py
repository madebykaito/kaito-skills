"""common.py: paths and small helpers shared by the scripts."""
import json
import os
import re
import shutil
import subprocess
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.environ.get("MAP_STORY_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "map-story")
ENV_FILE = os.path.join(HOME, "env.json")
WIN, MAC = os.name == "nt", sys.platform == "darwin"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def env():
    e = {}
    if os.path.exists(ENV_FILE):
        e = json.load(open(ENV_FILE, encoding="utf-8"))
    return e


def find_browser():
    e = env()
    if e.get("chrome") and os.path.exists(e["chrome"]):
        return e["chrome"]
    cands = []
    if WIN:
        for base in (os.environ.get("PROGRAMFILES", r"C:\Program Files"), os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                     os.environ.get("LOCALAPPDATA", "")):
            cands += [os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"),
                      os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe")]
    elif MAC:
        cands += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        q = shutil.which(n)
        if q:
            cands.append(q)
    return next((c for c in cands if c and os.path.exists(c)), None)


def ffmpeg():
    e = env()
    if e.get("ffmpeg") and os.path.exists(e["ffmpeg"]):
        return e["ffmpeg"]
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        q = shutil.which("ffmpeg")
        if q:
            return q
    sys.exit("ffmpeg not found: run setup.py (it installs imageio-ffmpeg), or install ffmpeg")


def run_ff(args, check=True):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y"] + args, capture_output=True, text=True)
    if check and r.returncode:
        sys.exit("ffmpeg failed: " + r.stderr[-1500:])
    return r


def media_duration(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def load_story(folder):
    p = os.path.join(folder, "story.json")
    if not os.path.exists(p):
        sys.exit("no story.json in %s (make one with new_story.py)" % folder)
    return json.load(open(p, encoding="utf-8"))


def build_dir(folder):
    d = os.path.join(folder, "build")
    os.makedirs(d, exist_ok=True)
    return d


def norm(w):
    """A word as compared when matching script words to heard words."""
    w = w.lower().replace("\u2019", "'")
    w = re.sub(r"[^a-z0-9'%$]", "", w)
    return w.strip("'")


def tokens(text):
    return [t for t in re.split(r"\s+", text.strip()) if t and norm(t)]


# things that count as "something to look at" besides the map itself (its fills, hatch, labels and carried lines)
def empty_stretches(beats, duration, min_len=0.5, step=0.1):
    """Stretches of at least min_len seconds where nothing but the map and the caption card is on screen.
    A line counts only while it draws on (or while its counter shows); fills, night tint and the compass never count."""
    spans = []
    for b in beats:
        for it in b.get("items", []):
            ty, t0, t1 = it["type"], it["t"], it.get("end", duration)
            if ty in ("fill", "night", "compass"):
                continue
            if ty == "line":
                d = it.get("dur") or 1.2
                if d >= 0.3:
                    spans.append((t0, t0 + d + ((it.get("counter") or {}).get("hold", 1.2) if it.get("counter") else 0)))
                continue
            spans.append((t0 + 0.1, t1 - 0.2))
    out, st, n = [], None, int(duration / step)
    for i in range(n + 1):
        t = i * step
        empty = not any(a <= t <= b for a, b in spans)
        if empty and st is None:
            st = t
        if (not empty or i == n) and st is not None:
            if t - st >= min_len - 1e-6:
                out.append((round(st, 2), round(t, 2)))
            st = None
    return out

