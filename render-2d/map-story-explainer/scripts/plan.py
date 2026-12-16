"""plan.py: turn story.json + the word timings into the timed plan the renderer draws (build/story.js).

    python plan.py <story folder> [--vertical]

Every beat and item in story.json is cued to a spoken word, so the picture lands on the word:
    "t": "L3"              the start of line L3
    "t": "L3:kilometres"   the moment "kilometres" starts in line L3 (case and punctuation ignored)
    "t": "L3:the#2"        the second "the" in L3
    "t": "wall"            a word in the beat's own line
    "t": "L3:end"          the end of line L3
    "t": "+0.6"            0.6 s after the beat starts ("L3:wall+0.2" and "L4-0.3" work too)
    "t": 0.8               0.8 s after the beat starts (a bare number)
    "t": "@12.4"           12.4 s from the start of the video
An item stays until the camera moves to the next place (the next beat with a "camera"), unless it has
"end" (a cue like above) or "keep": true (to the end of the video).

It prints the beats with their times and writes build/plan.md. Warnings mean a cue word wasn't found.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, build_dir, norm, empty_stretches  # noqa: E402

WARN = []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--vertical", action="store_true", help="plan the 1080x1920 cut")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_story(folder)
    B = build_dir(folder)
    wp = os.path.join(B, "words.json")
    if not os.path.exists(wp):
        sys.exit("no build/words.json yet: run voice.py first")
    words = json.load(open(wp, encoding="utf-8"))
    lines = {ln["id"]: ln for ln in words["lines"]}
    for ln in S["lines"]:
        if ln["id"] not in lines:
            sys.exit("line %s is in story.json but not in words.json: run voice.py again" % ln["id"])

    def line_word_time(lid, word, nth=1, after=None):
        ln = lines[lid]
        want = norm(word)
        hits = [w for w in ln["words"] if norm(w["w"]) == want]
        if not hits:
            hits = [w for w in ln["words"] if norm(w["w"]).startswith(want) and want]
        if after is not None:
            hits = [w for w in hits if w["s"] >= after - 1e-6] or hits
        if len(hits) >= nth:
            return hits[nth - 1]["s"]
        return None

    def cue(spec, beat_t=None, beat_line=None):
        if spec is None:
            return beat_t
        if isinstance(spec, (int, float)):        # a number: seconds after the beat starts (or from the start, outside a beat)
            return (beat_t or 0.0) + float(spec)
        m = re.fullmatch(r"(.*?)([+-]\d*\.?\d+)?", str(spec).strip())
        s, off = m.group(1), float(m.group(2)) if m.group(2) else 0.0
        if re.fullmatch(r"@\d+(\.\d+)?", s):
            return float(s[1:]) + off
        if not s:
            return (beat_t or 0.0) + off
        if s in lines:
            return lines[s]["start"] + off
        lid, word = (s.split(":", 1) if ":" in s else (beat_line, s))
        if lid not in lines:
            WARN.append("cue %r: no line %r" % (spec, lid))
            return (beat_t or 0.0) + off
        if word == "end":
            return lines[lid]["end"] + off
        if word == "start":
            return lines[lid]["start"] + off
        nth = 1
        if "#" in word:
            word, n = word.rsplit("#", 1)
            nth = int(n)
        t = line_word_time(lid, word, nth)
        if t is None:
            WARN.append("cue %r: word %r not heard in %s (%s)" % (spec, word, lid, lines[lid]["text"]))
            return lines[lid]["start"] + off
        return t + off

    lead = S.get("lead", 0.12)
    last_end = max(ln["end"] for ln in lines.values())
    duration = round(max(last_end + S.get("tail", 1.8), words.get("duration", 0)), 3)

    beats = []
    for i, b in enumerate(S["beats"]):
        nb = dict(b)
        line = b.get("line")
        if "t" in b:
            nb["t"] = cue(b["t"], None, line)
        elif line:
            nb["t"] = max(0.0, lines[line]["start"] - lead)
        else:
            sys.exit("beat %d needs a \"line\" or a \"t\"" % (i + 1))
        if i == 0:
            nb["t"] = 0.0
        beats.append(nb)
    for i in range(1, len(beats)):
        if beats[i]["t"] < beats[i - 1]["t"]:
            WARN.append("beat %d starts before beat %d" % (i + 1, i))
    # shots: a new one starts at every beat with a camera
    shot_starts = [b["t"] for i, b in enumerate(beats) if b.get("camera") or i == 0] + [duration]

    def next_shot(t):
        return min(s for s in shot_starts if s > t + 1e-6)

    captions, n = [], 0
    for b in beats:
        line = b.get("line")
        for it in b.get("items", []):
            it["t"] = cue(it.get("t"), b["t"], line)
            for an in (it.get("anim") or {}).values():      # icon animations: "anim": {"open": {"from": 0, "to": 1, "t": "L9:opened"}}
                if "t" in an:
                    an["t"] = cue(an["t"], b["t"], line)
            if it.get("keep"):
                it["end"] = duration
            elif it.get("end") is not None:
                it["end"] = cue(it["end"], b["t"], line)
            elif it["type"] in ("fill", "line"):        # map state: stays until the camera starts its next move, no fade
                it["end"] = next_shot(it["t"]) - 0.001
                it.setdefault("fadeout", 0.001)
            else:
                it["end"] = next_shot(it["t"]) - 0.02
            if it["t"] >= duration:
                WARN.append("item %s %r starts after the end" % (it["type"], it.get("text", it.get("icon", ""))))
        if b.get("caption"):
            n += 1
            segs, prev_t, prev_len = [], b["t"] + 0.1, 0
            cps = b.get("cps", 26)
            for k, seg in enumerate(str(b["caption"]).split("|")):
                first = next((w for w in seg.split() if norm(w)), None)
                st = None
                if k == 0:
                    st = b["t"] + 0.12
                elif first and line:
                    st = line_word_time(line, first, 1, prev_t)
                if st is None:
                    st = prev_t + prev_len / cps
                st = max(st, prev_t + prev_len / cps)
                # *key words* get a marker bar behind them: strip the stars, keep where they were (in the trimmed text)
                hl, clean, pos, on = [], "", 0, None
                for ch in seg.strip():
                    if ch == "*":
                        if on is None:
                            on = len(clean)
                        else:
                            hl.append([on, len(clean)]); on = None
                        continue
                    clean += ch
                seg = clean if seg[:1] != " " else " " + clean
                sd = {"text": seg if k == 0 else seg if seg.startswith(" ") else " " + seg, "t": round(st, 3)}
                if hl:
                    sd["hl"] = hl
                segs.append(sd)
                prev_t, prev_len = st, len(seg)
            cap = {"t": b["t"], "n": b.get("fig", n), "segs": segs, "cps": cps}
            if b.get("caption_note"):
                cap["note"] = b["caption_note"]
                cap["noteT"] = cue(b.get("caption_note_t", "+1.0"), b["t"], line)
            captions.append(cap)
    # every beat needs something that draws on or grows while the voice speaks, so the frame never sits still
    MOVING = ("route", "circle", "measure", "bar", "pulse", "flow", "stream", "strike", "callout")
    def moving(it):
        if it["type"] in MOVING:
            return True
        if it["type"] == "line":
            return (it.get("dur") or 1.2) >= 0.3 or bool(it.get("counter"))
        if it["type"] == "fill":
            return it.get("wipe", "up") != "none"
        return it["type"] == "icon" and bool(it.get("anim"))
    for i, b in enumerate(beats):
        if not any(moving(it) for it in b.get("items", [])):
            WARN.append("beat %d (%s) has nothing that draws on or grows: add a line, route, measure, bar, pulse, flow, "
                        "strike, circle or callout timed to its words" % (i + 1, b.get("line", "")))
    # "clear": true on a beat takes the earlier beats' notes, icons and letters off (map fills and lines stay,
    # and so does any item with "stay": true)
    for i, b in enumerate(beats):
        if not b.get("clear"):
            continue
        for pb in beats[:i]:
            for it in pb.get("items", []):
                if it["type"] in ("fill", "line") or it.get("stay") or it.get("keep"):
                    continue
                if it["t"] < b["t"] < it["end"]:
                    it["end"] = b["t"] + 0.12
    # nothing but bare map for half a second or more (often during a camera move): give that moment a tag, a bar,
    # a sticker or a line that draws on, or keep the last beat's items on until the camera has moved
    for st, en in empty_stretches(beats, duration):
        WARN.append("EMPTY %.1f to %.1f s: only the map and the caption card are on screen" % (st, en))
    labels = []
    for lb in S.get("labels", []):
        nl = dict(lb)
        if "t" in lb:
            nl["t"] = cue(lb["t"])
        if "end" in lb:
            nl["end"] = cue(lb["end"])
        labels.append(nl)

    # sound cues for sound.py: explicit ones + automatic ones per item type
    sounds = []
    for s in S.get("sounds", []):
        sounds.append({"t": round(cue(s["t"]), 3), "sfx": s["sfx"], "gain": s.get("gain", 0)})
    auto = S.get("auto_sfx", {})

    def auto_cue(kind):           # "auto_sfx": {"ransom": "paper_drop"} or {"ransom": {"sfx": "paper_drop", "gain": -3}}
        v = auto.get(kind)
        return (v.get("sfx"), v.get("gain", 0)) if isinstance(v, dict) else (v, 0)
    for b in beats:
        for it in b.get("items", []):
            name, gain = (it["sfx"], 0) if "sfx" in it else auto_cue(it["type"])
            if name:
                sounds.append({"t": round(it["t"], 3), "sfx": name, "gain": it.get("sfx_gain", gain)})
    name, gain = auto_cue("caption")
    if name:
        for c in captions:
            sounds.append({"t": round(c["segs"][0]["t"], 3), "sfx": name, "gain": gain})
    sounds.sort(key=lambda s: s["t"])

    fmt = dict(S.get("format", {"w": 1920, "h": 1080, "fps": 30}))
    if a.vertical:
        fmt.update({"w": 1080, "h": 1920})
        for b in beats:
            if b.get("camera_v"):
                b["camera"] = b["camera_v"]
    out = {"slug": S.get("slug", "story"), "format": fmt, "style": S.get("style", {}), "shapes": S.get("shapes", {}),
           "labels": labels, "beats": beats, "captions": captions, "duration": duration, "caption": S.get("caption", True)}
    name = "story_9x16.js" if a.vertical else "story.js"
    with open(os.path.join(B, name), "w", encoding="utf-8") as f:
        f.write("window.STORY=" + json.dumps(out) + ";\n")
    json.dump(sounds, open(os.path.join(B, "sfx_cues.json"), "w", encoding="utf-8"), indent=1)

    rows = ["# Plan: %s (%.1f s)\n" % (S.get("title", ""), duration), "| t | beat | caption | items |", "|---|---|---|---|"]
    for i, b in enumerate(beats):
        its = "; ".join("%s %s @%.2f" % (it["type"], it.get("text", it.get("icon", it.get("shape", ""))), it["t"]) for it in b.get("items", []))
        rows.append("| %.2f | %d%s | %s | %s |" % (b["t"], i + 1, " cam" if b.get("camera") else "", b.get("caption", ""), its))
    open(os.path.join(B, "plan.md"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
    print("\n".join(rows))
    print("\nduration %.2f s, %d beats, %d shots, %d captions, %d sound cues -> build/%s" % (
        duration, len(beats), len(shot_starts) - 1, len(captions), len(sounds), name))
    for w in WARN:
        print("WARN", w)


if __name__ == "__main__":
    main()
