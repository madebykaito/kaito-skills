"""new_loop.py: start a loop folder from the template.

PY new_loop.py <folder> --title "Potion Blob" [--seconds 7]
Writes <folder>/loop.html (the tested blob loop, to be rewritten for your story) and <folder>/loop.json
(title, seconds, fps, sound cues, cover time). Never overwrites an existing loop.html.
"""
import argparse, json, shutil
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("--title", default="My Loop")
ap.add_argument("--seconds", type=float, default=7.0)
a = ap.parse_args()

d = Path(a.folder)
d.mkdir(parents=True, exist_ok=True)
html = d / "loop.html"
if html.exists():
    print("loop.html exists, left as is")
else:
    shutil.copy(SKILL / "template" / "loop.html", html)
    print("wrote", html)
cfg = d / "loop.json"
if not cfg.exists():
    cfg.write_text(json.dumps({
        "title": a.title,
        "seconds": a.seconds,
        "fps": 30,
        "beats": [
            "0.0 already moving: ...",
            "3.5 the big moment: ...",
            "6.7 the reset lands, the exact start pose at 7.0"
        ],
        "sounds": [
            {"kind": "pop", "at": 3.5},
            {"kind": "whoosh", "from": 5.9, "to": 6.65}
        ],
        "cover_at": 3.6
    }, indent=2), encoding="utf-8")
    print("wrote", cfg)
