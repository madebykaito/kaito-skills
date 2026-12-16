"""plan.py: check story.json and build the timeline the renderer reads (build/story.js + build/cues.json).

    python plan.py <story folder>

Run it after every edit to story.json. It prints every shot with its start time and its bubbles, then:
  ERROR  something the renderer can't draw (an unknown name, a bubble for someone not in the cast...). Fix these.
  WARN   something that breaks the format's rules (reference/look.md): fix them unless you have a reason.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, build_dir  # noqa: E402

# keep in sync with renderer/cast.js, sets.js and engine.js
TYPES = ["lead", "crush", "rival", "extra"]
POSES = ["stand", "relaxed", "wave", "point", "hand_mouth", "hands_cheeks", "arms_crossed", "hold", "give", "reach", "press",
         "hands_up", "cheer", "shrug", "finger_guns", "chin_hand", "flail", "lean", "phone", "hug_self"]
FACES = {"lead": ["normal", "glance", "look_up", "wide", "happy", "shut", "heart", "dizzy", "sleepy", "sad"],
         "crush": ["stare", "side", "soft", "wide", "shut", "sleepy", "sad", "heart"],
         "rival": ["smug", "grin", "shock", "dizzy", "sad", "normal"],
         "extra": ["normal", "glance", "wide", "happy", "heart", "dizzy", "shut", "sad"]}
FACE_EXTRAS = ["blush", "nervous", "sweat", "smile", "gasp", "frown"]
SETS = {
    "office": [{"type": "window", "x": 540, "w": 760}, {"type": "desk", "x": 200, "y": 560, "s": 0.82},
               {"type": "desk", "x": 880, "y": 560, "s": 0.82, "flip": True}, {"type": "plant", "x": 1020, "y": 575, "s": 0.9}],
    "copy_room": [{"type": "door", "x": 130, "y": 545}, {"type": "sign", "x": 470, "y": 330, "text": "copy room"},
                  {"type": "clock", "x": 850, "y": 250}, {"type": "copier", "x": 640, "y": 600}, {"type": "plant", "x": 1000, "y": 580}],
    "hallway": [{"type": "frame", "x": 200, "y": 300}, {"type": "door", "x": 560, "y": 545}, {"type": "cooler", "x": 860, "y": 560},
                {"type": "frame", "x": 1150, "y": 300, "hue": 1}, {"type": "door", "x": 1450, "y": 545}, {"type": "plant", "x": 1700, "y": 575}],
    "break_room": [{"type": "window", "x": 760, "w": 420, "y": 420}, {"type": "fridge", "x": 140, "y": 575},
                   {"type": "counter", "x": 540, "y": 600, "w": 560}, {"type": "coffee_machine", "x": 400, "y": 450},
                   {"type": "mug", "x": 520, "y": 450, "s": 1.3}, {"type": "plant", "x": 990, "y": 580}],
    "lobby": [{"type": "glass_door", "x": 720, "y": 560}, {"type": "exit_sign", "x": 720, "y": 150}, {"type": "plant", "x": 300, "y": 580, "s": 1.1},
              {"type": "bench", "x": 120, "y": 590}],
    "elevator": [{"type": "elevator", "x": 540, "y": 555}, {"type": "plant", "x": 160, "y": 580}, {"type": "plant", "x": 920, "y": 580, "s": 0.9}],
    "lift": [{"type": "lift_doors", "x": 400, "y": 560}, {"type": "buttons", "x": 640, "y": 430}, {"type": "rail", "x": 840, "y": 420, "w": 420}],
    "street": [{"type": "buildings", "x": 540}, {"type": "lamp", "x": 860, "y": 600}, {"type": "bench", "x": 300, "y": 600}],
    "desk_top": [{"type": "monitor", "x": 330, "y": 440, "s": 1.6}, {"type": "mug", "x": 820, "y": 560, "s": 2.2}],
    "plain": [],
}
PROPS = ["window", "desk", "monitor", "chair", "plant", "clock", "board", "shelf", "copier", "door", "glass_door", "exit_sign", "cooler",
         "counter", "coffee_machine", "fridge", "elevator", "bench", "lamp", "buildings", "frame", "mug", "paper", "paper_stack", "sticky",
         "umbrella", "phone", "flower", "box", "cup", "donut", "table", "sign", "buttons", "rail", "lift_doors"]
ITEMS = ["paper", "mug", "cup", "umbrella", "phone", "flower", "box", "sticky", "paper_stack", "donut"]
CAMS = ["wide", "full", "medium", "close", "xclose", "two"]
ACTIONS = ["walk", "move", "pose", "face", "turn", "back", "hold", "hide", "show", "fly", "fall", "getup", "hop", "shake", "scale",
           "spin", "lean", "slump"]
FX = ["stars", "burst", "hearts", "sparkle", "papers", "throw", "dust", "nervous", "exclaim", "question", "rays", "speed", "rain"]
AUTO_SFX = {"bubble": "pop", "fly": "whoosh", "fall": "thud", "burst": "bonk", "papers": "paper", "sparkle": "sparkle", "hearts": "sparkle",
            "hop": "boing", "throw": "whoosh", "exclaim": "pop", "question": "pop", "stars": None, "walk": "steps"}
DEF_DUR = {"move": 0.5, "pose": 0.16, "fly": 0.6, "fall": 0.42, "hop": 0.34, "shake": 0.6, "hide": 0.3, "show": 0.3, "scale": 0.4, "spin": 0.5}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    folder = os.path.abspath(sys.argv[1])
    S = load_story(folder)
    B = build_dir(folder)
    errs, warns, cues = [], [], []
    cast = S.get("cast") or {}
    if not cast:
        errs.append("no cast: add \"cast\": {\"ollie\": {\"type\": \"lead\"}, ...}")
    for cid, c in cast.items():
        if c.get("type", "extra") not in TYPES:
            errs.append("cast %s: type must be one of %s" % (cid, ", ".join(TYPES)))
    types = {cid: c.get("type", "extra") for cid, c in cast.items()}
    if "lead" not in types.values() or "crush" not in types.values():
        warns.append("the format needs one lead (the shy one) and one crush in the cast")
    shots = S.get("shots") or []
    if not shots:
        errs.append("no shots")
    t = 0.0
    auto = S.get("auto_sfx", True)
    n_bub, rival_hit, payoff = 0, None, None
    print("shot  start   end    set          camera            bubbles")
    for i, sh in enumerate(shots):
        tag = "shot %d" % (i + 1)
        dur = float(sh.get("dur", 0))
        if dur <= 0:
            errs.append("%s: needs \"dur\" (seconds)" % tag)
            dur = 1.0
        sh["dur"], sh["t0"], sh["i"] = dur, round(t, 4), i + 1
        if dur < 0.4 or dur > 4.0:
            warns.append("%s: %.1f s long (shots in this format run 0.5 to 3.5 s)" % (tag, dur))
        st = sh.get("set", "plain")
        if st not in SETS:
            errs.append("%s: set \"%s\" unknown (sets: %s)" % (tag, st, ", ".join(SETS)))
        hide = set(sh.get("hide_props") or [])
        base = [] if sh.get("set_props") is False else [dict(p, from_set=True) for p in SETS.get(st, []) if p["type"] not in hide]
        props = base + list(sh.get("props") or [])
        for p in props:
            if p.get("type") not in PROPS:
                errs.append("%s: prop \"%s\" unknown (props: %s)" % (tag, p.get("type"), ", ".join(PROPS)))
        sh["props_all"] = props
        names = [a.get("who") for a in sh.get("actors") or []]
        for a in sh.get("actors") or []:
            who = a.get("who")
            if who not in cast:
                errs.append("%s: actor \"%s\" is not in the cast" % (tag, who))
                continue
            if "x" not in a:
                errs.append("%s: %s needs an \"x\" (0 to 1080 on a wide shot)" % (tag, who))
            ty = types[who]
            if a.get("pose", "stand") not in POSES:
                errs.append("%s: %s pose \"%s\" unknown (poses: %s)" % (tag, who, a.get("pose"), ", ".join(POSES)))
            check_face(a.get("face"), ty, "%s: %s" % (tag, who), errs)
            if a.get("hold") and (a["hold"] if isinstance(a["hold"], str) else a["hold"].get("type")) not in ITEMS:
                errs.append("%s: %s holds \"%s\" (items: %s)" % (tag, who, a.get("hold"), ", ".join(ITEMS)))
            acts = sorted(a.get("do") or [], key=lambda d: d.get("at", 0))
            a["do"] = acts
            for d in acts:
                k = d.get("do")
                if k not in ACTIONS:
                    errs.append("%s: %s action \"%s\" unknown (actions: %s)" % (tag, who, k, ", ".join(ACTIONS)))
                    continue
                at = float(d.get("at", 0))
                d["at"] = at
                if at < 0 or at >= dur:
                    warns.append("%s: %s %s at %.2f s is outside the shot (0 to %.2f)" % (tag, who, k, at, dur))
                if k == "pose" and d.get("pose") not in POSES:
                    errs.append("%s: %s pose \"%s\" unknown" % (tag, who, d.get("pose")))
                if k == "face":
                    check_face(d.get("face"), ty, "%s: %s" % (tag, who), errs)
                if k == "walk" and "to" not in d:
                    errs.append("%s: %s walk needs \"to\" (an x)" % (tag, who))
                if k == "move" and "to" not in d and "s" not in d:
                    errs.append("%s: %s move needs \"to\": [x, y]" % (tag, who))
                if k == "hold" and d.get("item") and (d["item"] if isinstance(d["item"], str) else d["item"].get("type")) not in ITEMS:
                    errs.append("%s: %s hold item \"%s\" unknown (items: %s)" % (tag, who, d.get("item"), ", ".join(ITEMS)))
                if ty == "rival" and k in ("fly", "fall"):
                    rival_hit = rival_hit if rival_hit is not None else t + at
                if ty == "lead" and k in ("fall", "hop") and t + at:
                    payoff = t + at
                s_name = AUTO_SFX.get(k)
                if auto and s_name and k != "walk":
                    tt = at + (float(d.get("dur", DEF_DUR.get(k, 0.3))) * 0.78 if k == "fall" else 0)
                    cues.append({"t": round(t + tt, 3), "name": s_name, "gain": 0})
        cam = sh.get("cam") or {"size": "wide"}
        sh["cam"] = cam
        if cam.get("size", "wide") not in CAMS and not (cam.get("zoom") and cam.get("at")):
            errs.append("%s: camera size \"%s\" unknown (%s)" % (tag, cam.get("size"), ", ".join(CAMS)))
        ons = cam.get("on")
        for o in (ons if isinstance(ons, list) else [ons] if ons else []):
            if o not in names:
                errs.append("%s: the camera is on \"%s\", who is not in this shot" % (tag, o))
        if cam.get("size") in ("full", "medium", "close", "xclose") and not ons:
            errs.append("%s: a %s shot needs \"on\": \"<who>\"" % (tag, cam.get("size")))
        for f in sh.get("fx") or []:
            if f.get("fx") not in FX:
                errs.append("%s: fx \"%s\" unknown (fx: %s)" % (tag, f.get("fx"), ", ".join(FX)))
                continue
            f["at"] = float(f.get("at", 0))
            if f.get("on") and f["on"] not in names:
                errs.append("%s: fx %s is on \"%s\", who is not in this shot" % (tag, f["fx"], f["on"]))
            if f.get("on") and types.get(f["on"]) == "rival" and f["fx"] in ("burst", "stars"):
                rival_hit = rival_hit if rival_hit is not None else t + f["at"]
            if f.get("on") and types.get(f["on"]) == "lead" and f["fx"] in ("hearts", "sparkle"):
                payoff = max(payoff or 0, t + f["at"])
            s_name = AUTO_SFX.get(f["fx"])
            if auto and s_name:
                cues.append({"t": round(t + f["at"], 3), "name": s_name, "gain": 0})
        texts = []
        for b in sh.get("say") or []:
            who = b.get("who")
            if who not in cast:
                errs.append("%s: bubble for \"%s\", who is not in the cast" % (tag, who))
            elif who not in names and not b.get("pos"):
                print("      note: shot %d, %s talks from off screen (bubble at the %s edge)" % (i + 1, who, b.get("side", "right")))
            txt = str(b.get("text", ""))
            b["at"] = float(b.get("at", 0))
            end = float(b.get("end", dur))
            if len(txt) > 26:
                warns.append("%s: bubble \"%s\" is %d characters (keep bubbles to 1 to 4 words, 26 characters at most)" % (tag, txt, len(txt)))
            if txt != txt.lower() and not b.get("caps_ok"):
                warns.append("%s: bubble \"%s\" has capitals (the format writes bubbles in lowercase)" % (tag, txt))
            if end - b["at"] < 0.8:
                warns.append("%s: bubble \"%s\" is on screen %.1f s (give it 0.8 s or more)" % (tag, txt, end - b["at"]))
            n_bub += 1
            texts.append(txt)
            if auto:
                cues.append({"t": round(t + b["at"], 3), "name": "pop", "gain": -3})
        for s_ in sh.get("sfx") or []:
            cues.append({"t": round(t + float(s_.get("at", 0)), 3), "name": s_["name"], "gain": float(s_.get("gain", 0))})
        camtxt = cam.get("size", "wide") + (" " + (",".join(ons) if isinstance(ons, list) else ons) if ons else "") + (" push" if cam.get("push") else "")
        print("%-5d %6.2f %6.2f  %-12s %-17s %s" % (i + 1, t, t + dur, st, camtxt[:17], " / ".join(texts)))
        t += dur
    total = round(t, 3)
    # the format's spine
    if shots and (shots[0].get("cam") or {}).get("size", "wide") != "wide":
        warns.append("shot 1 should be a wide shot that shows the room and the crush")
    hd = str(S.get("handle") or "")
    if not hd:
        warns.append("no handle: ask the user which @name to show bottom right (or leave it empty on purpose)")
    elif hd.lower().lstrip("@") in ("yourhandle", "yourname", "handle", "name"):
        warns.append("handle \"%s\" is a placeholder: ask the user for their own @name" % hd)
    if total < 20 or total > 40:
        warns.append("the video is %.1f s: the format runs 22 to 36 s" % total)
    if shots and not (1.0 <= total / len(shots) <= 2.4):
        warns.append("%d shots in %.1f s (%.1f s each): the format cuts every 1 to 2.4 s" % (len(shots), total, total / len(shots)))
    if not 3 <= n_bub <= 9:
        warns.append("%d bubbles: the format has 3 to 9 short ones" % n_bub)
    if "rival" in types.values() and (rival_hit is None or rival_hit > total * 0.45):
        warns.append("the rival's slapstick turn-down (fly, fall, burst or stars on the rival) should land in the first 45%")
    if payoff is None or payoff < total * 0.7:
        warns.append("the payoff (the lead faints with \"fall\", hops, or gets hearts) should come in the last 30%")
    for e in errs:
        print("ERROR " + e)
    for w in warns:
        print("WARN  " + w)
    if errs:
        sys.exit("%d errors: fix them and run plan.py again" % len(errs))
    out = {"format": {"w": 1080, "h": 1920, "fps": 30}, "duration": total, "slug": S.get("slug", "story"),
           "series": S.get("series") or {}, "handle": S.get("handle", ""), "cast": cast, "shots": shots,
           "vignette": S.get("vignette")}
    open(os.path.join(B, "story.js"), "w", encoding="utf-8").write("window.STORY = " + json.dumps(out) + ";")
    json.dump(sorted(cues, key=lambda c: c["t"]), open(os.path.join(B, "cues.json"), "w", encoding="utf-8"), indent=0)
    print("\n%.1f s, %d shots, %d bubbles, %d sound cues. %s" % (total, len(shots), n_bub, len(cues),
          "OK" if not warns else "%d warnings" % len(warns)))
    print("wrote build/story.js and build/cues.json")


def check_face(face, ty, where, errs):
    if not face:
        return
    for tok in str(face).split("+"):
        tok = tok.strip()
        if tok and tok not in FACES[ty] and tok not in FACE_EXTRAS:
            errs.append("%s face \"%s\" unknown for a %s (faces: %s; add-ons: %s)" % (where, tok, ty, ", ".join(FACES[ty]), ", ".join(FACE_EXTRAS)))


if __name__ == "__main__":
    main()
