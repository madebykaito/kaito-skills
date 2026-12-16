"""new_short.py: start a folder for a new riddle Short, so day one is the riddle, not plumbing.

    python new_short.py <folder> --slug dragon_vault [--title "Can you solve the|dragon vault riddle?"] [--world wonderland|temple]

Makes <folder>/ with build/, out/, qa/ and:
  riddle/model.py    the riddle as code, to fill in: every unknown in worlds(), every rule in rules(), the answer.
                     prove.py FAILs until it is filled and has exactly one answer.
  riddle/notes.md    the 3 candidate riddles, the one you picked, its insight and its trap
  script.json        the voice script skeleton in the format's shape (hook, setup, rule, clues, question, pause beat,
                     solution steps, payoff, punchline): every TODO line gets replaced
  scenes/scenes.js   the chosen world's scenes as the starting point (--world, default wonderland: the Hatter, the
                     Cheshire Cat and the Queen of Hearts in the hall of doors; temple: three metal guardians in a
                     flooded temple). Keep the structure (room / finish / one function per shot), change CLAIM, RULE and
                     QUESTION, and redraw what your riddle needs. Casts are public domain only: reference/casts.md.
shots.json comes after the voice (narrate.py), when the words have times: copy the shape of
examples/sinking_temple/shots.json.
"""
import argparse, json, os, shutil

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORLDS = {"wonderland": "wonderland", "temple": "sinking_temple"}   # world -> the example whose scenes start a new riddle

MODEL = '''"""{title}, written as code so prove.py can try every possible world.

Write the riddle here in plain words first (the setting, who says what, the rule), then:
  worlds()  yield EVERY combination of the unknowns, including who lies (itertools.product helps)
  rules(w)  True when the world obeys everything the riddle says; return a short reason string when it doesn't
  answer(w) what the viewer has to say for that world
prove.py must PASS: exactly one answer among the worlds that obey the rules.
"""
from itertools import product

TITLE = "TODO: the ___ riddle"
QUESTION = "TODO: which door leads out?"
TRAPS = {{
    # "the wrong answer": "the tempting reasoning that leads there",
}}


def worlds():
    return
    yield  # TODO: yield one dict per possible world, e.g. {{"exit": "gold", "honest": {{"Gold": True, ...}}}}


def rules(w):
    return "TODO: write the rules"


def answer(w):
    return None
'''

NOTES = """# {slug}: the riddle

## Three candidates (one line each)
1.
2.
3.

## The pick and why
-

## The insight (the one step that cracks it)
-

## The trap (the wrong answer people will give, and why)
-
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", default="Can you solve the|TODO riddle?")
    ap.add_argument("--world", default="wonderland", choices=sorted(WORLDS))
    a = ap.parse_args()
    P = os.path.abspath(a.folder)
    for d in ("build", "out", "qa", "riddle", "scenes"):
        os.makedirs(os.path.join(P, d), exist_ok=True)

    def put(rel, text):
        p = os.path.join(P, rel)
        if os.path.exists(p):
            print("kept   ", rel, "(already there)")
            return
        open(p, "w", encoding="utf-8").write(text)
        print("wrote  ", rel)

    put(os.path.join("riddle", "model.py"), MODEL.format(title=a.title.replace("|", " ")))
    put(os.path.join("riddle", "notes.md"), NOTES.format(slug=a.slug))
    script = {
        "slug": a.slug, "title": a.title, "world": a.world,
        "voice": "am_liam+am_puck", "speed": 0.8,
        "gap": 0.22, "max_pause": 0.3, "tail": 1.7,
        "lines": [
            {"say": "TODO the stakes, 12 words or fewer: You have one minute | before this temple | fills with water."},
            {"say": "TODO the place and the choice: Three doors. | Only one | leads outside."},
            {"say": "TODO the rule: Exactly one | tells the truth.", "pause": 0.15},
            {"say": "TODO clue one, under 10 words"},
            {"say": "TODO clue two"},
            {"say": "TODO clue three", "pause": 0.15},
            {"say": "TODO the question: So which door | do you take?"},
            {"say": "Pause now | and solve it yourself.", "pause": 3.6},
            {"say": "TODO solution step one: Look at | Silver and Bronze."},
            {"say": "TODO solution step two"},
            {"say": "TODO solution step three"},
            {"say": "TODO the answer, said plainly", "pause": 0.2},
            {"say": "TODO the payoff: Silver told the truth | all along."},
            {"say": "TODO the wry punchline, 12 words or fewer"},
        ],
    }
    put("script.json", json.dumps(script, indent=1, ensure_ascii=False) + "\n")
    src = os.path.join(SKILL, "examples", WORLDS[a.world], "scenes", "scenes.js")
    dst = os.path.join(P, "scenes", "scenes.js")
    if not os.path.exists(dst):
        head = ("/* STARTER: these are the worked example's scenes (world: " + a.world + "). Keep the structure: room() draws the\n"
                "   world, finish() the light pools and the clock, one function per shot. Redraw the place, the characters and\n"
                "   the clue lettering for YOUR riddle, rename the shots to match shots.json, and delete what you don't use. */\n")
        open(dst, "w", encoding="utf-8").write(head + open(src, encoding="utf-8").read())
        print("wrote   scenes/scenes.js (the %s world's scenes, to adapt)" % a.world)
    print("\nnext: fill riddle/notes.md and riddle/model.py, then run prove.py in %s" % P)


if __name__ == "__main__":
    main()
