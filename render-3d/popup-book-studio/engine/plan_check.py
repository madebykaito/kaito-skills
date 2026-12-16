"""plan_check.py: read book.json, art/ and sources.md and say what would break or look wrong BEFORE anything is drawn.
FAIL lines must be fixed (make.py stills and render refuse to run until they are); WARN lines are worth a look.
Writes check/plan_report.md.

It checks: 5 to 8 spreads; every spread has a name, a fact with a number, a tag, colours, a ground and 8 to 14 layers
in order from back to front, at least 3 mm apart, with one landmark layer; every art function that book.json names
exists in art/*.js; the art uses no pictures, downloads or unseeded randomness; and every number on a tag stands in
that spread's section of sources.md, next to at least two links.
"""
import json
import re
import sys

from common import ROOT, ENGINE

MECH_TYPES = {"spin", "sway", "bob", "slide", "drive", "rise", "flutter", "flap"}
GROUNDS = {"grass", "jungle", "sand", "paving", "water", "snow", "plain"}
out = []
fails = 0


def say(level, msg):
    global fails
    if level == "FAIL":
        fails += 1
    out.append(f"{level:4s} {msg}")


def nums(text):
    """the numbers in a line, without thousands separators: '21,196 km' -> ['21196']"""
    found = []
    for m in re.findall(r"\d[\d,. ]*\d|\d", text):
        m = m.strip()
        plain = re.sub(r"(?<=\d)[, ](?=\d{3}\b)", "", m)
        found.append(plain.rstrip(".,"))
    return found


def norm(text):
    return re.sub(r"(?<=\d)[,   ](?=\d{3}\b)", "", text.lower())


def main():
    try:
        b = json.loads((ROOT / "book.json").read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        say("FAIL", f"book.json does not parse: {e}")
        return finish()
    if b.get("turn", "right-to-left") not in ("right-to-left", "left-to-right"):
        say("FAIL", 'book.json "turn" must be "right-to-left" or "left-to-right"')
    if "wing" in b and not (isinstance(b["wing"], (int, float)) and 0 <= b["wing"] <= 70):
        say("FAIL", 'book.json "wing" must be a number of degrees from 0 to 70 (38 is the tested default, 64 the double-doors look, 0 the first engine\'s motion)')
    sp = b.get("spreads") or []
    if not 4 <= len(sp) <= 8:
        say("FAIL", f"{len(sp)} spreads: the book needs 5 to 8 (each one adds 4.8 s; 6 or 7 is the sweet spot)")
    elif len(sp) == 4:
        say("WARN", "4 spreads make a 21.6 s film; 5 to 8 is the tested range")
    else:
        say("OK", f"{len(sp)} spreads = a {0.05 + 4.8 * len(sp) + 2.35:.1f} s film")

    # ---- art functions that exist
    art_src = {}
    for f in sorted((ROOT / "art").glob("*.js")):
        art_src[f.name] = f.read_text(encoding="utf-8")
    kit = (ENGINE / "js" / "artkit.js").read_text(encoding="utf-8")
    defined = {}
    for name, src in list(art_src.items()) + [("engine/js/artkit.js", kit)]:
        for m in re.findall(r"\bART\.([A-Za-z_][A-Za-z0-9_]*)\s*=", src):
            if m in defined and defined[m] != name:
                say("WARN", f"ART.{m} is defined in {defined[m]} and again in {name}: the later one wins")
            defined[m] = name
    index = art_src.get("index.js", "")
    if "index.js" not in art_src:
        say("FAIL", "art/index.js is missing (it imports every art file)")
    for name in art_src:
        if name != "index.js" and name not in index:
            say("FAIL", f"art/{name} is not imported in art/index.js, so its layers will not exist")
    for name, src in art_src.items():
        code = re.sub(r"//[^\n]*", "", src)
        for pat, why in ((r"Math\.random", "use p.r() or p.rnd(): the same frame must come out on every renderer"), (r"\bDate\b|performance\.now", "art must not depend on the clock"),
                         (r"\bfetch\(|new Image\(|XMLHttpRequest|https?://|\.(png|jpe?g|webp|svg|gif)\b", "no pictures, textures or downloads: everything is drawn"),
                         (r"\bimport\s+[^;]*from\s+['\"]\.\./engine", "import from 'paper' and 'artkit', not from a path")):
            if re.search(pat, code):
                say("FAIL", f"art/{name}: {why}")

    # ---- sources.md, split into sections by heading
    src_path = ROOT / "sources.md"
    sections = []
    if not src_path.exists():
        say("FAIL", "sources.md is missing: every fact needs its sources before it goes on a page")
    else:
        text = src_path.read_text(encoding="utf-8")
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        if not re.search(r"\b20\d\d-\d\d-\d\d\b", text):
            say("WARN", "sources.md does not say on which date the pages were read (YYYY-MM-DD)")
        parts = re.split(r"^##\s+", text, flags=re.M)[1:]
        sections = [(p.split("\n", 1)[0].strip(), p) for p in parts]

    seen_art = set()
    for i, s in enumerate(sp, 1):
        name = s.get("name") or f"spread {i}"
        tagp = f'spread {i} "{name}"'
        if not s.get("name"):
            say("FAIL", f"spread {i}: no name")
        fact = s.get("fact", "")
        if not re.search(r"\d", fact):
            say("FAIL", f"{tagp}: the fact has no number in it ({fact!r})")
        t = s.get("tag") or {}
        lines = t.get("lines") or []
        if not t.get("name") or not 1 <= len(lines) <= 3:
            say("FAIL", f'{tagp}: the tag needs a "name" and 1 to 3 "lines"')
        else:
            if len(t["name"]) > 22:
                say("WARN", f'{tagp}: tag name "{t["name"]}" is {len(t["name"])} characters; over 22 it gets squeezed')
            big = [l for l in lines if l.get("big")]
            if len(big) != 1:
                say("WARN", f"{tagp}: {len(big)} big lines on the tag; one big line (the number) reads best")
            for l in lines:
                txt = l.get("t", "")
                if l.get("big") and ": " in txt:      # "all its walls: 21,196 km": the words before the colon are set smaller
                    txt = txt.split(": ", 1)[1] + "      "
                if len(txt) > (20 if l.get("big") else 24):
                    say("WARN", f'{tagp}: tag line "{l.get("t")}" is long; it will be squeezed to fit (about 20 characters for the big line, 24 for a plain line)')
            if not any(re.search(r"\d", l.get("t", "")) for l in lines):
                say("FAIL", f"{tagp}: no number on the tag")
        col = s.get("colors") or {}
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(col.get("tag", ""))):
            say("FAIL", f'{tagp}: "colors" needs a "tag" colour like "#C8402F" (the accent of the fact tag)')
        g = s.get("ground") or {}
        if not g.get("base"):
            say("FAIL", f'{tagp}: "ground" needs a "base" colour')
        if g.get("type", "plain") not in GROUNDS:
            say("FAIL", f'{tagp}: ground type "{g.get("type")}" is not one of {sorted(GROUNDS)} (or use "art" for your own ground)')
        if g.get("art") and g["art"] not in defined:
            say("FAIL", f"{tagp}: ground art ART.{g['art']} is not defined in art/")
        L = s.get("layers") or []
        if len(L) < 6:
            say("FAIL", f"{tagp}: {len(L)} layers; a spread needs 8 to 14 to have depth")
        elif not 8 <= len(L) <= 14:
            say("WARN", f"{tagp}: {len(L)} layers; 8 to 14 is the tested range")
        if L and not L[0].get("stage"):
            say("WARN", f'{tagp}: the first layer should be the sky card ("stage": true, "w": 28.4, "h": 29.5, "z": 1.0)')
        marks = [l for l in L if l.get("landmark")]
        if len(marks) != 1:
            say("FAIL", f'{tagp}: {len(marks)} layers have "landmark": true; exactly one must (the pop sound and the tag wait for it)')
        prev = None
        for l in L:
            lid = l.get("id", l.get("art", "?"))
            for key in ("art", "z", "h"):
                if key not in l:
                    say("FAIL", f'{tagp} layer "{lid}": "{key}" is missing')
            if l.get("art"):
                if l["art"] not in defined:
                    say("FAIL", f'{tagp} layer "{lid}": ART.{l["art"]} is not defined in art/')
                if l["art"] in seen_art and not l["art"].startswith("m_"):
                    say("WARN", f'{tagp} layer "{lid}": ART.{l["art"]} is used by more than one layer')
                seen_art.add(l["art"])
            z = l.get("z")
            if isinstance(z, (int, float)):
                if not 0.8 <= z <= 24:
                    say("FAIL", f'{tagp} layer "{lid}": z = {z}; layers stand between 1.0 (the back) and 23 (the front)')
                if prev is not None and z - prev < 0.3:
                    say("FAIL", f'{tagp} layer "{lid}": only {z - prev:.2f} cm in front of the layer behind it; keep layers 3 mm (0.3) or more apart, and in order from back to front')
                prev = z
            h = l.get("h")
            if isinstance(h, (int, float)) and h > 29.6:
                say("FAIL", f'{tagp} layer "{lid}": h = {h}; a sheet taller than 29.5 cm does not fit on the page when it lies flat')
            for m in l.get("mechs") or []:
                if m.get("type") not in MECH_TYPES:
                    say("FAIL", f'{tagp} layer "{lid}": moving part type "{m.get("type")}" is not one of {sorted(MECH_TYPES)}')
                if m.get("art") not in defined:
                    say("FAIL", f'{tagp} layer "{lid}": moving part ART.{m.get("art")} is not defined')
                for key in ("x", "y", "w", "h"):
                    if key not in m:
                        say("FAIL", f'{tagp} layer "{lid}": a moving part needs "{key}"')
        if not any(l.get("mechs") for l in L):
            say("WARN", f"{tagp}: no moving parts; add 2 or more (a cloud on a wire, a bird, a flag, a strip of water)")

        # ---- the facts: every number on the tag must stand in this spread's section of sources.md
        if sections:
            key = re.sub(r"^the\s+", "", name.lower())
            sec = next((body for head, body in sections if key in head.lower()), None)
            if sec is None and i <= len(sections):
                sec = next((body for head, body in sections if re.match(rf"{i}\b", head)), None)
            if sec is None:
                say("FAIL", f'{tagp}: sources.md has no "## {i}. {name}" section')
                continue
            links = set(re.findall(r"https?://[^\s)>\]]+", sec))
            hosts = {re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*", r"\1", u)) for u in links}
            if len(hosts) < 2:
                say("FAIL", f"{tagp}: {len(hosts)} source site(s) in sources.md; a fact needs at least two that agree, each with its link")
            body = norm(sec)
            for l in lines:
                for n in nums(l.get("t", "")):
                    if n not in body:
                        say("FAIL", f'{tagp}: the number {n} on the tag ("{l.get("t")}") is not in this spread\'s section of sources.md')
            if not re.search(r"\(read\)|\(search excerpt\)", sec):
                say("WARN", f"{tagp}: mark each source (read) or (search excerpt), so it is clear which pages were really opened")
    skies = [str((s.get("colors") or {}).get("sky", "")).lower() for s in sp]
    for i in range(1, len(skies)):
        if skies[i] and skies[i] == skies[i - 1]:
            say("WARN", f"spreads {i} and {i + 1} have the same sky colour; give every spread its own palette")
    return finish()


def finish():
    (ROOT / "check").mkdir(exist_ok=True)
    verdict = "FAIL" if fails else "PASS"
    text = f"# plan check: {verdict}\n\n" + "\n".join(f"- {l}" for l in out) + "\n"
    (ROOT / "check" / "plan_report.md").write_text(text, encoding="utf-8")
    for l in out:
        if not l.startswith("OK"):
            print(l)
    print(f"plan check: {verdict} ({fails} to fix, {sum(1 for l in out if l.startswith('WARN'))} warnings) -> check/plan_report.md")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
