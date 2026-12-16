"""The sinking temple riddle, written as code so prove.py can try every possible world.

Three doors, a guardian at each, exactly one guardian tells the truth.
  Gold:   "The way out is NOT my door."
  Silver: "The way out IS Gold's door."
  Bronze: "Silver is lying."
"""
from itertools import product

TITLE = "the sinking temple riddle"
QUESTION = "Which door leads out?"
GUARDS = ["Gold", "Silver", "Bronze"]
DOORS = ["gold", "silver", "bronze"]
TRAPS = {
    "silver or bronze": "trusting Gold. If Gold is honest, Silver lies, so Bronze is honest too: two truth-tellers, which breaks the rule.",
}


def worlds():
    # every unknown: where the way out is, and who is honest (all 8 combinations, so nothing is decided by hand)
    for way_out in DOORS:
        for honest in product([True, False], repeat=3):
            yield {"way_out": way_out, "honest": dict(zip(GUARDS, honest))}


def rules(w):
    h = w["honest"]
    claims = {
        "Gold": w["way_out"] != "gold",     # "The way out is NOT my door."
        "Silver": w["way_out"] == "gold",   # "The way out IS Gold's door."
        "Bronze": not h["Silver"],          # "Silver is lying."
    }
    for g in GUARDS:
        if claims[g] != h[g]:
            return "%s would be %s but the claim is %s" % (g, "honest" if h[g] else "lying", "true" if claims[g] else "false")
    if sum(h.values()) != 1:
        return "%d honest guardians, the riddle says exactly one" % sum(h.values())
    return True


def answer(w):
    return w["way_out"]
