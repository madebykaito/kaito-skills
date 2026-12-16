"""prove.py: check that the riddle has EXACTLY ONE answer, by trying every possible world.

  PY prove.py              reads riddle/model.py in the Short's folder -> riddle/proof.md + build/proof.json
  PY prove.py --show       also prints every world, kept or thrown out, and why

riddle/model.py is the riddle written as code (new_short.py makes a starter). It defines:
  TITLE     "the sinking temple riddle"
  QUESTION  "Which door leads out?"
  worlds()  yields every possible world: every combination of the unknowns (where the exit is, who is honest, ...).
            Put EVERY unknown in the world, including who lies, so nothing is decided by hand.
  rules(w)  True when the world obeys everything the riddle says (each speaker's claim is true exactly when that
            speaker is honest, the "exactly one tells the truth" rule, ...). Return a string instead of False to say
            why a world breaks the rules; it goes in the proof.
  answer(w) what the viewer must say for that world ("gold").
  TRAPS     optional: {"wrong answer": "the tempting reasoning that leads there"}, shown in the proof.

PASS needs: at least 2 possible answers before the rules (otherwise there's nothing to solve), and exactly ONE answer
among the worlds that obey the rules (several kept worlds are fine when they all give the same answer, e.g. you know the
exit but not who is honest). Any other result is a FAIL: fix the riddle, never the checker.
"""
import importlib.util, json, os, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import project

P = project()
MODEL = os.path.join(P, "riddle", "model.py")


def load():
    if not os.path.exists(MODEL):
        sys.exit("missing riddle/model.py: new_short.py makes a starter, or copy examples/<example>/riddle/model.py")
    spec = importlib.util.spec_from_file_location("riddle_model", MODEL)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for name in ("worlds", "rules", "answer"):
        if not hasattr(m, name):
            sys.exit("riddle/model.py needs a %s() function (see prove.py's help)" % name)
    return m


def short(w):
    parts = []
    for k, v in w.items():
        if isinstance(v, dict):
            parts.append("%s: %s" % (k, ", ".join(n for n, x in v.items() if x) or "nobody"))
        else:
            parts.append("%s = %s" % (k, v))
    return "; ".join(parts)


def main():
    m = load()
    show = "--show" in sys.argv
    rows, kept, every = [], [], Counter()
    for w in m.worlds():
        a = m.answer(w)
        every[str(a)] += 1
        r = m.rules(w)
        ok = r is True
        why = "" if ok else (r if isinstance(r, str) else "breaks a rule")
        rows.append({"world": short(w), "answer": str(a), "kept": ok, "why": why})
        if ok:
            kept.append(w)
    answers = Counter(str(m.answer(w)) for w in kept)
    fails = []
    if len(rows) < 2:
        fails.append("only %d possible world: list every combination of the unknowns in worlds()" % len(rows))
    if len(every) < 2:
        fails.append("every world gives the same answer before the rules: there is nothing to solve")
    if not kept:
        fails.append("no world obeys the rules: the riddle contradicts itself")
    elif len(answers) > 1:
        fails.append("%d different answers survive (%s): add a clue or change a claim so only one is left"
                     % (len(answers), ", ".join(answers)))
    title = getattr(m, "TITLE", "the riddle")
    q = getattr(m, "QUESTION", "")
    out = ["# Proof: %s" % title, "", q, "",
           "%d possible worlds before the rules, %d possible answers (%s)." % (len(rows), len(every), ", ".join(sorted(every))),
           "%d world%s every rule." % (len(kept), " obeys" if len(kept) == 1 else "s obey"), ""]
    if not fails:
        out.append("**PASS: exactly one answer, %s.**" % next(iter(answers)))
    else:
        out += ["**FAIL**"] + ["- " + f for f in fails]
    traps = getattr(m, "TRAPS", {}) or {}
    if traps:
        out += ["", "## Traps (wrong answers people will give)"] + ["- **%s**: %s" % (k, v) for k, v in traps.items()]
    out += ["", "## Kept worlds"] + ["- %s -> **%s**" % (r["world"], r["answer"]) for r in rows if r["kept"]]
    out += ["", "## Thrown out (%d)" % sum(1 for r in rows if not r["kept"])]
    out += ["- %s -> %s (%s)" % (r["world"], r["answer"], r["why"]) for r in rows if not r["kept"]]
    os.makedirs(os.path.join(P, "build"), exist_ok=True)
    open(os.path.join(P, "riddle", "proof.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump({"title": title, "worlds": len(rows), "kept": len(kept), "answers": dict(answers), "pass": not fails, "fails": fails},
              open(os.path.join(P, "build", "proof.json"), "w", encoding="utf-8"), indent=1)
    print("%s: %d possible worlds, %d %s the rules" % (title, len(rows), len(kept), "obeys" if len(kept) == 1 else "obey"))
    if show:
        for r in rows:
            print("  %-4s %s -> %s %s" % ("KEEP" if r["kept"] else "  no", r["world"], r["answer"], ("(" + r["why"] + ")") if r["why"] else ""))
    if fails:
        for f in fails:
            print("FAIL", f)
        sys.exit(1)
    print("PASS: exactly one answer: %s  -> riddle/proof.md" % next(iter(answers)))


if __name__ == "__main__":
    main()
