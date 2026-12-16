"""new_story.py: start a new story folder with an empty story.json and sources.md.

    python new_story.py <folder> --title "The Louisiana Purchase" [--vertical]
"""
import argparse
import json
import os
import re

SOURCES = """# Sources: {title}

Every number, date and name in the script is checked here first, with at least two good sources each
(an encyclopedia, a government or museum page, a university page, a major newspaper). Drop or soften
anything you cannot check twice.

| # | Claim as said in the script | Source 1 | Source 2 | Notes (wording changes, disputes) |
|---|---|---|---|---|
| 1 |  |  |  |  |

## Places drawn on the map

Where each shape and pin comes from (Natural Earth countries, or points you traced by hand, with the source of each point).
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--title", required=True)
    ap.add_argument("--vertical", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", a.title.lower()).strip("_")[:40] or "story"
    p = os.path.join(a.folder, "story.json")
    if os.path.exists(p):
        raise SystemExit("story.json already exists in " + a.folder)
    story = {
        "slug": slug, "title": a.title,
        "format": {"w": 1080, "h": 1920, "fps": 30} if a.vertical else {"w": 1920, "h": 1080, "fps": 30},
        "lines": [{"id": "L1", "text": "First spoken sentence."}],
        "shapes": {}, "labels": [],
        "auto_sfx": {"ransom": "paper_drop", "note": "marker", "clipping": "paper_slide", "circle": "pen_circle",
                     "icon": "sticker", "tag": "sticker", "caption": {"sfx": "typewriter", "gain": -8}},
        "sounds": [],
        "beats": [{"line": "L1", "caption": "Short card text|second line.", "camera": {"fit": "USA"}, "items": []}],
    }
    json.dump(story, open(p, "w", encoding="utf-8"), indent=1)
    open(os.path.join(a.folder, "sources.md"), "w", encoding="utf-8").write(SOURCES.format(title=a.title))
    print("made %s and sources.md: fill them in (see reference/story_format.md)" % p)
    print("the video will be out/%s_%s.mp4 (change \"slug\" in story.json for another name)" % (slug, "9x16" if a.vertical else "16x9"))


if __name__ == "__main__":
    main()
