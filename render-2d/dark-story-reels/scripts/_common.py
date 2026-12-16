"""Shared bits: where the free tools live (DARK_STORY_HOME, default ~/.cache/dark-story-reels) and small helpers."""
import json, os, shutil, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.normpath(os.environ.get("DARK_STORY_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "dark-story-reels"))
ENV_FILE = os.path.join(HOME, "env.json")


def env():
    if not os.path.exists(ENV_FILE):
        sys.exit("The free tools aren't set up yet. Run:  python %s" % os.path.join(SKILL, "scripts", "setup.py"))
    return json.load(open(ENV_FILE, encoding="utf-8"))


def ffmpeg():
    p = env().get("ffmpeg") if os.path.exists(ENV_FILE) else None
    if p and os.path.exists(p):
        return p
    p = shutil.which("ffmpeg")
    if p:
        return p
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
