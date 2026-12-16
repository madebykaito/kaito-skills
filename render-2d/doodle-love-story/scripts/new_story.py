"""new_story.py: start a new story folder with a starter story.json.

    python new_story.py <folder> --title "Wren at the copier" [--number 7]

The starter has the four built-in people and two shots, so render.py works straight away. Replace the shots
with your own (reference/story_format.md), keep the look (reference/look.md).
"""
import argparse
import json
import os
import re


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--title", required=True)
    ap.add_argument("--number", type=int, default=1)
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    p = os.path.join(a.folder, "story.json")
    if os.path.exists(p):
        raise SystemExit("story.json already exists in " + a.folder)
    slug = re.sub(r"[^a-z0-9]+", "_", a.title.lower()).strip("_")[:40] or "story"
    story = {
        "slug": slug, "title": a.title,
        "series": {"number": a.number, "word1": "Coffee", "word2": "Break", "color2": "#f3a6b8"},
        "handle": "",
        "cast": {"ollie": {"type": "lead"}, "wren": {"type": "crush"}, "rex": {"type": "rival"}, "pat": {"type": "extra"}},
        "shots": [
            {"dur": 1.4, "set": "office", "cam": {"size": "wide"},
             "actors": [{"who": "wren", "x": 540, "pose": "arms_crossed"}]},
            {"dur": 1.6, "set": "office", "cam": {"size": "close", "on": "wren"},
             "actors": [{"who": "wren", "x": 540, "pose": "arms_crossed"}],
             "say": [{"who": "wren", "text": "hey", "at": 0.3}]},
        ],
    }
    json.dump(story, open(p, "w", encoding="utf-8"), indent=1)
    print("made %s: write the shots (reference/story_format.md), then run plan.py" % p)


if __name__ == "__main__":
    main()
