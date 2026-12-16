"""common.py: paths and small helpers shared by the scripts."""
import json
import os
import re
import shutil
import subprocess
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.environ.get("DOODLE_STORY_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "doodle-love-story")
ENV_FILE = os.path.join(HOME, "env.json")
WIN, MAC = os.name == "nt", sys.platform == "darwin"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def env():
    if os.path.exists(ENV_FILE):
        try:
            return json.load(open(ENV_FILE, encoding="utf-8"))
        except Exception:
            return {}
    return {}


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
    sys.exit("ffmpeg not found: run setup.py --install (it installs imageio-ffmpeg)")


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
    try:
        return json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit("story.json is not valid JSON: %s" % e)


def build_dir(folder):
    d = os.path.join(folder, "build")
    os.makedirs(d, exist_ok=True)
    return d


def load_compiled(folder):
    p = os.path.join(folder, "build", "story.js")
    if not os.path.exists(p):
        sys.exit("no build/story.js: run plan.py <story> first")
    js = open(p, encoding="utf-8").read()
    return json.loads(js[js.index("=") + 1:].rstrip().rstrip(";"))
