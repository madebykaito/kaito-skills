"""new_story.py: start a new story folder with a story.json that already renders.

    python new_story.py <folder> --title "WHO CROSSES THE ^BRIDGE?^" [--set cave]

The starter has the four usual mindsets and a plain course; rewrite every lane's events for your challenge
(reference/story_format.md lists every action, effect, prop and set).
"""
import argparse
import json
import os
import re

SETS = {
    "night": {"backdrop": "night_mountains", "ground": "snow", "weather": "snow"},
    "ice": {"backdrop": "night_mountains", "ground": "ice", "weather": "snow"},
    "cave": {"backdrop": "cave", "ground": "rock", "weather": "dust"},
    "city": {"backdrop": "city", "ground": "concrete", "weather": "rain"},
    "forest": {"backdrop": "forest", "ground": "grass", "weather": "none"},
    "factory": {"backdrop": "factory", "ground": "concrete", "weather": "embers"},
    "room": {"backdrop": "room", "ground": "wood", "weather": "none"},
    "brick": {"backdrop": "brick", "ground": "concrete", "weather": "none"},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--title", required=True, help='the question, goal word between ^ ^: "WHO REACHES THE ^TOP?^"')
    ap.add_argument("--set", default="night", choices=sorted(SETS))
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    p = os.path.join(a.folder, "story.json")
    if os.path.exists(p):
        raise SystemExit("story.json already exists in " + a.folder)
    slug = re.sub(r"[^a-z0-9]+", "_", re.sub(r"[*^]", "", a.title).lower()).strip("_")[:40] or "story"
    st = dict(SETS[a.set])
    st["props"] = [{"type": "flag", "x": 1.03}]
    story = {
        "slug": slug, "title": a.title, "end_title": "WHICH ONE ARE ^YOU?^", "duration": 34.0, "end_at": 31.4,
        "accent": "gold", "palette": "white", "set": st,
        "lanes": [
            {"name": "ANGER", "events": [{"t": 0, "do": "run", "to": 0.3, "dur": 4}, {"t": 1.2, "say": "GET OUT OF MY *WAY.*"}]},
            {"name": "OBSESSION", "events": [{"t": 0, "do": "run", "to": 0.25, "dur": 4}, {"t": 3.0, "say": "FASTER."}]},
            {"name": "DISCIPLINE", "events": [{"t": 0, "do": "walk", "to": 0.2, "dur": 4}, {"t": 4.6, "say": "ONE STEP AT A TIME."}]},
            {"name": "MOTIVATION", "events": [{"t": 0, "do": "walk", "to": 0.15, "dur": 3}, {"t": 6.6, "say": "I'LL DO IT *TOMORROW.*"},
                                              {"t": 8.5, "do": "sit"}, {"t": 9.0, "grey": True}]},
        ],
    }
    json.dump(story, open(p, "w", encoding="utf-8"), indent=1)
    print("made %s: write the race in it (reference/story_format.md), then run plan.py on the folder" % p)


if __name__ == "__main__":
    main()
