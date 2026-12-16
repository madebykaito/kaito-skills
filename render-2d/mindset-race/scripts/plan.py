"""plan.py: check story.json, fill in the defaults and write build/story.js (what the renderer reads).

    python plan.py <story folder>

Prints the beat map (every event in time order, all lanes together) and a WARN line for anything that breaks the
format's rhythm (see reference/look.md, "Pacing"). Fix every WARN, then run it again. An ERROR stops it.
It also writes build/beats.json: the moments render.py beats takes a still of.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, build_dir  # noqa: E402

ACTIONS = {"idle", "walk", "run", "sneak", "walk_back", "test", "slide", "balance", "jump", "leap", "stumble", "fall", "lie", "lie_back",
           "knocked", "crawl", "getup", "sit", "sit_back", "dizzy", "kneel", "celebrate", "point", "look", "shiver", "laugh", "yell",
           "stomp", "dig", "punch", "push", "pull", "hang", "hang_tired", "climb", "fall_through", "frozen", "carry", "flex", "carry_friend"}
FX = {"crack", "splash", "poof", "shatter", "dust", "chips", "sparks", "impact", "flash", "rays", "stars", "sweat", "zzz", "exclaim", "question", "bubbles"}
PROPS = {"brick_wall", "pine", "flag", "campfire", "fire", "lamp", "sign", "door", "rock_face", "diamonds", "wall", "crate", "boulder", "bar", "ladder",
         "rope", "pit", "finish", "trophy", "chest", "bench", "fence", "bulb", "text"}
BACKDROPS = {"night_mountains", "cave", "brick", "city", "forest", "room", "factory", "void"}
GROUNDS = {"ice", "snow", "rock", "concrete", "wood", "water", "grass", "sand", "none"}
WEATHER = {"snow", "rain", "embers", "dust", "fog", "none"}
HATS = {"none", "helmet", "beanie", "cap", "headband"}
ITEMS = {"none", "pickaxe", "pole", "torch", "lantern", "hammer", "shovel", "phone"}
RED_NAMES = {"ANGER", "OBSESSION", "RAGE", "MANIA", "FURY", "MADNESS", "INSANITY", "HATE", "REVENGE"}
COLOURS = {"MADNESS": "#a6e22e", "INSANITY": "#a6e22e", "OBSESSION": "#ea3344", "MANIA": "#ea3344", "DISCIPLINE": "#3f86ea",
           "MOTIVATION": "#f2c230", "ANGER": "#ff6a2a", "RAGE": "#ff6a2a", "EGO": "#9a5af0", "FEAR": "#7fb8b0", "HOPE": "#f2a0c8",
           "FOCUS": "#40d0e0", "TALENT": "#d0d0d0", "PATIENCE": "#8fd08f"}
SPARE = ["#f28c28", "#40d0e0", "#c070f0", "#8fd08f", "#f2a0c8"]
ACCENTS = {"gold": "#d8a95b", "orange": "#e8892c", "red": "#d0303f", "ice": "#9fd3f0", "green": "#7ad06a"}

warns, errors = [], []


def warn(msg):
    warns.append(msg)


def err(msg):
    errors.append(msg)


def plain(text):
    return re.sub(r"[*^]", "", text)


def darker(hexcol, k=0.78):
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    folder = os.path.abspath(sys.argv[1])
    S = load_story(folder)
    dur = float(S.get("duration", 34))
    out = {
        "format": {"w": 1080, "h": 1920, "fps": 30},
        "slug": S.get("slug") or os.path.basename(folder),
        "duration": dur,
        "title": S.get("title", "WHO MAKES IT ^OUT?^"),
        "end_title": S.get("end_title", "WHICH ONE ARE ^YOU?^"),
        "end_at": S.get("end_at", round(dur - 2.6, 2)),
        "accent": ACCENTS.get(S.get("accent", "gold"), S.get("accent", "#d8a95b")),
        "palette": S.get("palette", "white"),
        "end_accent": ACCENTS.get(S.get("end_accent", "orange"), S.get("end_accent", "#e8892c")),
        "speech_y": int(S.get("speech_y", 66)),
        "figure_size": float(S.get("figure_size", 0.6)),
        "fade_in": float(S.get("fade_in", 0.3)),
        "fade_out": float(S.get("fade_out", 0)),
        "title_in": float(S.get("title_in", 0.1)),
        "title_style": {"y": 190, "px1": 72, "px2": 84, "weight": 600, "spacing": 7},
        "events": sorted(S.get("events", []), key=lambda e: e.get("t", 0)),
    }
    st = dict(S.get("set", {}))
    st.setdefault("backdrop", "void")
    st.setdefault("ground", "concrete")
    st.setdefault("weather", "none")
    st.setdefault("camera", "follow")
    if st["camera"] == "fixed":
        st.setdefault("length", 1.0)
    st.setdefault("length", 2.4)
    st.setdefault("start", 0.35 if st["camera"] != "fixed" else 0.15)
    st.setdefault("end", 0.5 if st["camera"] != "fixed" else 0.15)
    st.setdefault("follow", 0.42)
    st.setdefault("ground_y", 0.85 if st["ground"] in ("ice", "water") else 0.88)
    st.setdefault("props", [])
    for k, ok in (("backdrop", BACKDROPS), ("ground", GROUNDS), ("weather", WEATHER)):
        if st[k] not in ok:
            err("set.%s '%s' is not one of: %s" % (k, st[k], ", ".join(sorted(ok))))
    for p in st["props"]:
        if p.get("type") not in PROPS:
            err("set prop type '%s' is not one of: %s" % (p.get("type"), ", ".join(sorted(PROPS))))
    out["set"] = st
    if out["palette"] not in ("white", "colour"):
        err("palette must be 'white' or 'colour'")

    lanes = S.get("lanes", [])
    n = len(lanes)
    if not 3 <= n <= 5:
        err("the format has 3 to 5 lanes (4 is the norm); this story has %d" % n)
    gap, top, bottom = 15, 292, 1597
    lane_h = int((bottom - top - gap * (n - 1)) / max(1, n))
    out["layout"] = {"x": 14, "w": 1052, "top": top, "gap": gap, "lane_h": lane_h}
    if not 28 <= dur <= 52:
        warn("duration %.1f s: the hits run 32 to 50 s" % dur)

    out_lanes, timeline, spare = [], [], list(SPARE)
    for i, ln in enumerate(lanes):
        name = ln.get("name", "LANE %d" % (i + 1)).upper()
        col = ln.get("color")
        col = COLOURS.get(col.upper(), col) if col else COLOURS.get(name) or spare.pop(0)
        L = {"name": name, "color": col, "far": darker(col), "label_red": bool(ln.get("red", name in RED_NAMES)), "seed": i * 17 + 5,
             "start": ln.get("start", 0.0), "held": ln.get("held", "none"), "hat": ln.get("hat", "none"), "hat_color": ln.get("hat_color"),
             "hands_at": ln.get("hands_at"), "props": ln.get("props", []), "events": []}
        if L["held"] not in ITEMS:
            err("%s: held '%s' is not one of: %s" % (name, L["held"], ", ".join(sorted(ITEMS))))
        if L["hat"] not in HATS:
            err("%s: hat '%s' is not one of: %s" % (name, L["hat"], ", ".join(sorted(HATS))))
        for p in L["props"]:
            if p.get("type") not in PROPS:
                err("%s: prop type '%s' unknown" % (name, p.get("type")))
        evs = sorted(ln.get("events", []), key=lambda e: e.get("t", 0))
        for e in evs:
            t = e.get("t")
            if t is None:
                err("%s: an event has no t: %s" % (name, json.dumps(e)))
                continue
            if t < 0 or t > dur:
                warn("%s: event at %.2f s is outside the video (0 to %.1f)" % (name, t, dur))
            if "do" in e and e["do"] not in ACTIONS:
                err("%s at %.2f: action '%s' is not one of: %s" % (name, t, e["do"], ", ".join(sorted(ACTIONS))))
            if "fx" in e and e["fx"] not in FX:
                err("%s at %.2f: fx '%s' is not one of: %s" % (name, t, e["fx"], ", ".join(sorted(FX))))
            if e.get("held") is not None and e["held"] not in ITEMS:
                err("%s at %.2f: held '%s' unknown" % (name, t, e["held"]))
            for k in ("to", "at"):
                if e.get(k) is not None and not -0.3 <= e[k] <= 1.3:
                    warn("%s at %.2f: %s=%.2f is far off the course (0 = start, 1 = goal)" % (name, t, k, e[k]))
            if "say" in e:
                words, chars = len(plain(e["say"]).split()), len(plain(e["say"]))
                if words > 7 or chars > 34:
                    warn("%s at %.2f: \"%s\" is long (%d words, %d letters): the hits use 2 to 6 words" % (name, t, plain(e["say"]), words, chars))
            L["events"].append(e)
            timeline.append((t, name, e))
        out_lanes.append(L)
    out["lanes"] = out_lanes

    # ---- rhythm checks
    timeline.sort(key=lambda x: x[0])
    says = [(t, t + len(plain(e["say"])) / e.get("speed", 20), nm) for t, nm, e in timeline if "say" in e]
    for a in range(len(says)):
        for b in range(a + 1, len(says)):
            if says[b][0] < says[a][1] - 0.05 and says[b][2] != says[a][2]:
                warn("two lines type at once: %s at %.2f and %s at %.2f (start the second after %.2f)" % (says[a][2], says[a][0], says[b][2], says[b][0], says[a][1]))
    ts = [0.0] + [t for t, _, e in timeline if not ("do" in e and e["do"] in ("idle",))] + [out["end_at"] if out["end_at"] is not None else dur]
    ts += [t + len(plain(e["say"])) / e.get("speed", 20) for t, _, e in timeline if "say" in e]
    ts += [t + e["dur"] for t, _, e in timeline if "do" in e and e.get("dur") and e.get("to") is not None]
    ts.sort()
    for a, b in zip(ts, ts[1:]):
        if b - a > 2.2 and a < out["end_at"]:
            warn("nothing new from %.1f to %.1f s (%.1f s): add a line, a stumble or an effect in some lane" % (a, b, b - a))
    greys = [t for t, _, e in timeline if e.get("grey")]
    if not greys:
        warn("nobody quits: in the hits the first one (usually MOTIVATION) quits and goes grey between 7 and 11 s")
    elif not 5.5 <= greys[0] <= 12.5:
        warn("the first quit is at %.1f s: the hits put it between 7 and 11 s" % greys[0])
    turns = [t for t, _, e in timeline if e.get("evolve") or e.get("glow")]
    if not any(13 <= t <= 28 for t in turns):
        warn("no one turns extreme (an evolve or a red glow) between 13 and 28 s; the hits all have one")
    ranks = [t for t, _, e in timeline if e.get("rank")]
    if not ranks and not any(e.get("fx") == "flash" for _, _, e in timeline):
        warn("no payoff: give the winner a rank tag and a flash in the last 6 s")
    if out["end_at"] is not None and not (dur - 4.5 <= out["end_at"] <= dur - 1.2):
        warn("the end title starts at %.1f s: the hits show it for the last 2 to 3 s" % out["end_at"])

    # ---- beats: one still per moment worth checking
    beats, last = [{"t": 0.6, "label": "opening"}], 0.6
    for t, nm, e in timeline:
        if "say" in e:
            tt, lb = t + min(len(plain(e["say"])) / e.get("speed", 20), 1.2) + 0.15, "%s: %s" % (nm, plain(e["say"]))
        elif e.get("grey") or e.get("evolve") or e.get("rank") or e.get("fx") in ("crack", "splash", "flash", "shatter", "poof") or e.get("do") in ("fall", "fall_through", "knocked"):
            tt = t + (0.7 if e.get("evolve") else 0.45)
            lb = "%s: %s" % (nm, next(k + "=" + str(v) for k, v in e.items() if k != "t"))
        else:
            continue
        if tt - last >= 1.0 and tt < dur:
            beats.append({"t": round(tt, 2), "label": lb})
            last = tt
    if out["end_at"] is not None:
        beats.append({"t": round(min(dur - 0.1, out["end_at"] + 0.9), 2), "label": "end title"})
    out["beats"] = S.get("beats") or beats

    if errors:
        for e in errors:
            print("ERROR " + e)
        sys.exit(1)
    B = build_dir(folder)
    open(os.path.join(B, "story.js"), "w", encoding="utf-8").write("window.STORY = " + json.dumps(out, ensure_ascii=False) + ";")
    json.dump(out["beats"], open(os.path.join(B, "beats.json"), "w", encoding="utf-8"), indent=1)

    print("%s: %.1f s, %d lanes, set %s/%s/%s, palette %s" % (out["slug"], dur, n, st["backdrop"], st["ground"], st["weather"], out["palette"]))
    print("beat map:")
    for t, nm, e in timeline:
        what = ", ".join("%s=%s" % (k, plain(v) if isinstance(v, str) else v) for k, v in e.items() if k != "t")
        print("  %6.2f  %-11s %s" % (t, nm, what))
    print("  %6.2f  %-11s end title: %s" % (out["end_at"], "", plain(out["end_title"])))
    for w in warns:
        print("WARN " + w)
    print("%d beats for the still check; build/story.js written%s" % (len(out["beats"]), "" if warns else "; no warnings"))


if __name__ == "__main__":
    main()
