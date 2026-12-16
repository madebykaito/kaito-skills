"""new_book.py: start a book folder.

  PY new_book.py <folder> --title "EXTREME EARTH" [--slug extreme_earth] [--turn right-to-left]
  PY new_book.py <folder> --starter          the tested 7 Wonders book as it is (to see the whole thing work, or to edit it)

Writes into <folder>:
  engine/        the renderer, sound, encode and check scripts (a copy, so a book folder stays whole on its own)
  example/       the tested 7 Wonders book to copy from: book.json, art/ (one file per spread + cover.js), sources.md
  book.json      your book: title, cover lines, turn direction, and an empty list of spreads to fill
  art/index.js   the list of your art files (empty)
  sources.md     the facts file to fill
Never overwrites book.json, art/ or sources.md that are already there. engine/ and example/ are refreshed.
"""
import argparse
import json
import re
import shutil
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("--title", default="MY POP-UP BOOK")
ap.add_argument("--slug", default="")
ap.add_argument("--turn", default="right-to-left", choices=["right-to-left", "left-to-right"])
ap.add_argument("--starter", action="store_true", help="start from the full 7 Wonders book instead of an empty one")
a = ap.parse_args()

d = Path(a.folder)
d.mkdir(parents=True, exist_ok=True)
ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
for name in ("engine", "example"):
    dst = d / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(SKILL / ("engine" if name == "engine" else "starter"), dst, ignore=ignore)
    print("wrote", dst)

if a.starter:
    for name in ("book.json", "sources.md"):
        if not (d / name).exists():
            shutil.copy(SKILL / "starter" / name, d / name)
            print("wrote", d / name)
    if not (d / "art").exists():
        shutil.copytree(SKILL / "starter" / "art", d / "art")
        print("wrote", d / "art")
else:
    title = a.title.strip()
    slug = re.sub(r"[^a-z0-9]+", "_", (a.slug or title).lower()).strip("_") or "popup_book"
    words = title.split()
    if len(words) > 1 and len(words[0]) <= 3:
        lines = [words[0], " ".join(words[1:])]
    elif len(words) > 1:
        cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        lines = [" ".join(words[:cut]), " ".join(words[cut:])]
    else:
        lines = [title]
    if not (d / "book.json").exists():
        text = (
            "{\n"
            f'  "title": {json.dumps(title)},\n'
            f'  "slug": {json.dumps(slug)},\n'
            f'  "cover": {{"lines": {json.dumps(lines)}}},\n'
            f'  "turn": {json.dumps(a.turn)},\n'
            '  "turn_note": "the one setting for the direction pages turn. right-to-left = spine on the left when shut, the right-hand page turns over to the left, like a book in English. left-to-right mirrors the book, the cover art, the camera, the plane and the sound",\n'
            '  "wing": 38,\n'
            '  "wing_note": "how the scenes stand up: every layer is a folded card glued across the spine that opens sideways with the page. wing = how far its two halves swing back during a page turn, in degrees. 38 = the tested default (the scene opens along the whole turn). 64 = the double-doors look (it arrives folded almost shut and opens late). 0 = the first engine\'s motion (layers lie flat until the page is down, then tilt up from the page)",\n'
            '  "units": "centimetres. z = distance of a layer\'s hinge from the far edge of the open spread, toward the lens (1 = sky card at the back, 22.6 = front layer). x = centre of the layer on a 25.4 wide stage (12.7 = the fold in the middle). h = height of the layer\'s sheet, w = its width (25.4 if left out)",\n'
            '  "spreads": [\n'
            "  ]\n"
            "}\n"
        )
        (d / "book.json").write_text(text, encoding="utf-8", newline="\n")
        print("wrote", d / "book.json")
    (d / "art").mkdir(exist_ok=True)
    if not (d / "art" / "index.js").exists():
        (d / "art" / "index.js").write_text(
            "// index.js : loads this book's art. One file per spread, plus the cover scene. Add a line for every file you write.\n"
            "// import './01_first_place.js';\n"
            "// import './cover.js';\n", encoding="utf-8", newline="\n")
        print("wrote", d / "art" / "index.js")
    if not (d / "sources.md").exists():
        (d / "sources.md").write_text(
            f"# sources: {title} pop-up book\n\n"
            "All pages read on YYYY-MM-DD. \"read\" = the page itself was opened and the sentence is quoted from it.\n"
            "\"search excerpt\" = the page could not be opened and the sentence comes from a search result's excerpt of it.\n\n"
            "<!-- one section per spread, in book order:\n\n"
            "## 1. Name of the place\n\n"
            "**Tag fact:** the sentence, with its number.\n\n"
            "- Source name, page title (read): \"the quoted sentence with the number\"\n"
            "  https://...\n"
            "- A second, independent source (read): \"...\"\n"
            "  https://...\n"
            "- Note: what the number counts, and what was left out because it could not be verified.\n"
            "-->\n", encoding="utf-8", newline="\n")
        print("wrote", d / "sources.md")
for sub in ("stills", "frames", "out", "check"):
    (d / sub).mkdir(exist_ok=True)
print("book folder ready:", d.resolve())
