"""The Wonderland riddle, written as code so prove.py can try every possible world.

Three doors out of the hall of doors, one Wonderland character at each, exactly one of them tells the truth.
  The Hatter: "The way out is NOT my door."
  The Cat:    "The way out IS the Hatter's door."
  The Queen:  "The Cat is lying."
(The same logic as the sinking temple riddle, recast: Hatter = Gold, Cat = Silver, Queen = Bronze.)
"""
from itertools import product

TITLE = "the Wonderland riddle"
QUESTION = "Which door leads out?"
GUARDS = ["Hatter", "Cat", "Queen"]
DOORS = ["hatter", "cat", "queen"]
TRAPS = {
    "the Cat's or the Queen's door": "trusting the Hatter. If the Hatter is honest, the Cat lies, so the Queen is honest too: two truth-tellers, which breaks the rule.",
}


def worlds():
    # every unknown: where the way out is, and who is honest (all 8 combinations, so nothing is decided by hand)
    for way_out in DOORS:
        for honest in product([True, False], repeat=3):
            yield {"way_out": way_out, "honest": dict(zip(GUARDS, honest))}


def rules(w):
    h = w["honest"]
    claims = {
        "Hatter": w["way_out"] != "hatter",   # "The way out is NOT my door."
        "Cat": w["way_out"] == "hatter",      # "The way out IS the Hatter's door."
        "Queen": not h["Cat"],                # "The Cat is lying."
    }
    for g in GUARDS:
        if claims[g] != h[g]:
            return "%s would be %s but the claim is %s" % (g, "honest" if h[g] else "lying", "true" if claims[g] else "false")
    if sum(h.values()) != 1:
        return "%d honest guardians, the riddle says exactly one" % sum(h.values())
    return True


def answer(w):
    return w["way_out"]
