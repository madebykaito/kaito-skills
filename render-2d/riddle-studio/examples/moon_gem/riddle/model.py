"""the stolen moon gem riddle, written as code so prove.py can try every possible world.

The moon gem is gone and one of three guardians took it. The thief always lies; the other two always tell the truth.
  Gold:   "Bronze took it."
  Silver: "Gold is telling the truth."
  Bronze: "Silver took it."
Who took the gem?
"""
from itertools import product

TITLE = "the stolen moon gem riddle"
QUESTION = "Who took the moon gem?"
GUARDS = ["Gold", "Silver", "Bronze"]
TRAPS = {
    "Silver": "Bronze accuses Silver. But if Silver lied, Gold would be lying too, and there is only one liar.",
}


def worlds():
    for thief in GUARDS:
        for honest in product([True, False], repeat=3):
            yield {"thief": thief, "honest": dict(zip(GUARDS, honest))}


def rules(w):
    h = w["honest"]
    for g in GUARDS:
        if h[g] != (g != w["thief"]):
            return "the thief lies and only the thief: %s doesn't fit" % g
    claims = {"Gold": w["thief"] == "Bronze", "Silver": h["Gold"], "Bronze": w["thief"] == "Silver"}
    for g in GUARDS:
        if claims[g] != h[g]:
            return "%s's claim would be %s" % (g, "true" if claims[g] else "false")
    return True


def answer(w):
    return w["thief"]
