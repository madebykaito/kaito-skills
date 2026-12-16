"""check_script.py: check script.json against the riddle format before recording the voice.

    PY check_script.py

The format (reference/style.md):
  - 100-170 spoken words: about 40-62 s with the pause beat (Kokoro at speed 0.8 reads about 155 words a minute with it);
  - a title card ("title": "Can you solve the|sinking temple riddle?", 2-3 short lines);
  - line 1 the stakes in 12 words or fewer, said over the title ("You have one minute before this temple fills with water.");
  - one line that tells the viewer to pause ("Pause now ...") with "pause": 3.0-4.5 s of silence after it (the
    ANSWER IN 3-2-1 beat), between a third and two thirds of the way through;
  - the rule the riddle hangs on said out loud ("exactly one", "only one", "always", "never", "at most" ...);
  - "you" 2+ times: the viewer is the one who has to solve it;
  - the last line short (12 words or fewer): the wry punchline, then the video ends;
  - no digits in `say` (the voice misreads them) and one caption word per spoken word in `show`;
  - hand-cut chunks (`|`) of 2-4 words (5 is a judgement call).
It also needs riddle/model.py to PASS prove.py: run that first.
FAIL stops the voice from being worth recording; WARN is a judgement call.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import project

RULE_WORDS = ("exactly one", "only one", "exactly two", "always", "never", "at most", "at least", "every", "none of", "one of them", "one of you")


def main():
    P = project()
    spec = json.load(open(os.path.join(P, "script.json"), encoding="utf-8"))
    lines = spec.get("lines", [])
    rows = []
    add = lambda status, what, detail: rows.append((status, what, detail))
    clean = lambda s: s.replace("|", " ").split()
    words = [w for ln in lines for w in clean(ln["say"])]
    n = len(words)
    pauses = [(i, float(ln.get("pause", 0))) for i, ln in enumerate(lines)]
    secs = n / 175 * 60 + sum(p for _, p in pauses) + 0.22 * max(0, len(lines) - 1)   # Kokoro 0.8 speaks ~175 wpm between pauses
    add("PASS" if 100 <= n <= 170 else "FAIL", "spoken words", "%d (the format: 100-170)" % n)
    add("PASS" if 40 <= secs <= 62 else "WARN", "estimated length", "%.0f s with the pause beat (40-62 s; narrate.py measures it exactly)" % secs)
    title = [t for t in (spec.get("title") or "").split("|") if t.strip()]
    add("PASS" if title and len(title) <= 3 and all(len(t.split()) <= 5 for t in title) else "FAIL", "title card",
        " / ".join(title) if title else 'missing: add "title": "Can you solve the|sinking temple riddle?" to script.json')
    n1 = len(clean(lines[0]["say"])) if lines else 0
    add("PASS" if 0 < n1 <= 12 else "FAIL", "line 1", "%d words: %s (the stakes, said over the title)" % (n1, lines[0]["say"].replace("| ", "")[:80] if lines else ""))
    beat = [i for i, ln in enumerate(lines) if re.search(r"\bpause\b", ln["say"], re.I)]
    if not beat:
        add("FAIL", "pause beat", 'no line says "Pause now ...": the viewer needs the moment to solve it')
    else:
        i = beat[0]; p = float(lines[i].get("pause", 0)); where = sum(len(clean(l["say"])) for l in lines[:i + 1]) / max(1, n)
        ok = 3.0 <= p <= 4.5 and 0.3 <= where <= 0.7
        add("PASS" if ok else "FAIL", "pause beat", 'line %d, "pause": %.1f s, %.0f%% of the way in (3.0-4.5 s of silence, a third to two thirds in)' % (i, p, where * 100))
    text = " ".join(" ".join(clean(ln["say"])) for ln in lines).lower()
    rule = [r for r in RULE_WORDS if r in text]
    add("PASS" if rule else "WARN", "the rule", ("said: " + ", ".join(rule)) if rule else 'no "exactly one / only one / always / never" line: say the rule the riddle hangs on')
    you = sum(1 for w in words if re.sub(r"[^a-z]", "", w.lower()) in ("you", "your", "youre", "yourself"))
    add("PASS" if you >= 2 else "WARN", "talks to the viewer", '%d x "you/your" (2 or more)' % you)
    nl = len(clean(lines[-1]["say"])) if lines else 0
    add("PASS" if nl <= 12 else "WARN", "last line", "%d words (12 or fewer: land the punchline and stop)" % nl)
    todo = [i for i, ln in enumerate(lines) if "TODO" in ln["say"] or "TODO" in ln.get("show", "")] + (["title"] if "TODO" in (spec.get("title") or "") else [])
    add("FAIL" if todo else "PASS", "placeholders", "TODO left on lines %s" % todo if todo else "none")
    digits = [ln["say"] for ln in lines if re.search(r"\d", ln["say"])]
    add("FAIL" if digits else "PASS", "digits in say", "; ".join(d[:50] for d in digits) or "none")
    bad_show = [i for i, ln in enumerate(lines) if ln.get("show") and len(clean(ln["show"])) != len(clean(ln["say"]))]
    add("FAIL" if bad_show else "PASS", "show vs say", "word counts differ on lines %s" % bad_show if bad_show else "one caption word per spoken word")
    chunks = [c.split() for ln in lines if "|" in ln["say"] for c in ln["say"].split("|") if c.strip()]
    odd = [" ".join(c) for c in chunks if not 2 <= len(c) <= 4]
    add("WARN" if odd else "PASS", "hand-cut chunks", ("not 2-4 words: " + " / ".join(odd[:6])) if odd else ("%d chunks of 2-4 words" % len(chunks) if chunks else "none (narrate.py cuts them)"))
    proof = os.path.join(P, "build", "proof.json")
    pj = json.load(open(proof, encoding="utf-8")) if os.path.exists(proof) else None
    add("PASS" if pj and pj.get("pass") else "FAIL", "proof", ("exactly one answer: %s (%d worlds tried)" % (next(iter(pj["answers"])), pj["worlds"])) if pj and pj.get("pass")
        else "riddle/model.py hasn't passed prove.py yet: run it first")
    for st, what, detail in rows:
        print("%-5s %-20s %s" % (st, what, detail))
    if any(r[0] == "FAIL" for r in rows):
        sys.exit(1)


if __name__ == "__main__":
    main()
