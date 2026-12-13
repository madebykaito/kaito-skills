#!/usr/bin/env python3
"""video-script: validate, measure and transform the files of a Reel project.

  video_script.py init     --project DIR
  video_script.py validate --project DIR [--file brief|research|script|shots|all]
  video_script.py lint     --project DIR
  video_script.py hooks    --project DIR [--record FILE]
  video_script.py lines    --project DIR
  video_script.py retime   --project DIR [--parts FILE]
  video_script.py similar  --project DIR --against DIR [DIR ...]

The host agent writes the words. This script never calls a language model.
The file shapes are in references/contract.md.
Exit codes: 0 ok, 1 error, 2 usage, 5 judged and failed.
Python 3 standard library only.
"""
import argparse
import json
import os
import pathlib
import re
import sys
import tempfile
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
REFS = HERE.parent / "references"

GOALS = {"reach", "sends", "follows", "conversion"}
ANCHORS = {"packshot", "footage", "person", "voice"}
KINDS = {"pain", "desire", "objection", "praise"}
FRAMEWORKS = {"loop", "hook-problem-solution-proof-cta", "pas", "story-spine", "myth-bust"}
HOOK_TYPES = {"result", "contrarian", "question", "story", "number", "visual"}
ROLES = {"hook", "setup", "build", "proof", "payoff", "cta"}
TONES = {"neutral", "warm", "excited", "calm", "serious"}
LINKS = {"but", "therefore"}
VISUAL_TYPES = {"generated_video", "generated_image", "parallax", "kenburns", "footage", "text_card"}
CAMERAS = {"locked", "handheld", "push_in", "pull_out", "pan_left", "pan_right", "tilt_up", "tilt_down", "orbit"}
SHOT_SIZES = {"extreme_close_up", "close_up", "medium", "wide", "detail", "top_down"}
POSITIONS = {"left_third", "right_third", "center", "lower_third", "upper_third"}
ZONES = {"top", "middle", "bottom"}
STAGES = {"planned", "still", "clip", "judged", "approved", "failed"}
JOBS = {"people", "hero", "layout", "editorial", "product"}  # visual.job: a routing hint for keyframes
VERDICTS = {"ship", "hold", "block"}
FILES = ("brief", "research", "script", "shots")
SENTENCE_END = re.compile(r"[.!?।॥]+")
URL = re.compile(r"^https?://\S+$")
NATIVE = {"bn": (0x0980, 0x09FF), "hi": (0x0900, 0x097F), "mr": (0x0900, 0x097F), "ne": (0x0900, 0x097F)}
READ_CPS = 17  # characters a viewer reads per second


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def nfc(s):
    return unicodedata.normalize("NFC", s)


def load(path, what=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Fail(f"{what or path} not found: {path}")
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read {what or path}: {e}")


def write_json(path, data):
    """Contract format: ensure_ascii=False, two-space indent, final newline, temp file then rename."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def project(a):
    p = pathlib.Path(a.project)
    if not p.is_dir():
        raise Fail(f"project folder not found: {p}. Run init first.")
    return p


def words(text):
    return [w for w in (text or "").split() if any(unicodedata.category(c)[0] in "LN" for c in w)]


def sentences(text):
    return [s for s in SENTENCE_END.split(text or "") if s.strip()]


def visible_chars(text):
    return sum(1 for c in (text or "") if not c.isspace() and not unicodedata.category(c).startswith("M"))


def lang_key(language):
    return (language or "en").split("-")[0].lower()


# ---------------------------------------------------------------- validate

class Errors(list):
    def need(self, cond, msg):
        if not cond:
            self.append(msg)
        return cond


def is_str(v, empty=False):
    return isinstance(v, str) and (empty or v.strip() != "")


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check_brief(d, e):
    if not e.need(isinstance(d, dict), "brief: must be an object"):
        return
    e.need(d.get("version") == 1, "brief.version: must be 1")
    e.need(d.get("goal") in GOALS, f"brief.goal: must be one of {', '.join(sorted(GOALS))}")
    e.need(is_str(d.get("platform")), "brief.platform: must be a nonempty string")
    e.need(is_num(d.get("duration_s")) and 0 < d.get("duration_s", 0) <= 600, "brief.duration_s: must be a number of seconds above 0")
    e.need(is_str(d.get("language")) and re.match(r"^[a-z]{2,3}(-[A-Za-z0-9]+)*$", d.get("language", "")), "brief.language: must be a BCP-47 code such as bn-IN")
    e.need(is_str(d.get("code_mix")), "brief.code_mix: must be a string such as none")
    e.need(is_str(d.get("audience")), "brief.audience: must be a nonempty string")
    e.need(is_str(d.get("feel"), True), "brief.feel: must be a string")
    e.need(d.get("offer") is None or is_str(d.get("offer"), True), "brief.offer: must be a string or null")
    e.need(is_str(d.get("cta")), "brief.cta: must be a nonempty string")
    idea = d.get("one_idea")
    if e.need(is_str(idea), "brief.one_idea: must be a nonempty string"):
        e.need(len(sentences(idea)) == 1, "brief.one_idea: must be one sentence")
    ra = d.get("real_anchors")
    if e.need(isinstance(ra, list) and ra, "brief.real_anchors: must not be empty (packshot, footage, person, voice)"):
        bad = [x for x in ra if x not in ANCHORS]
        e.need(not bad, f"brief.real_anchors: unknown {bad}; use packshot, footage, person, voice")
    e.need(d.get("voice_profile") is None or is_str(d.get("voice_profile"), True), "brief.voice_profile: must be a string or null")
    tts = d.get("tts")
    e.need(isinstance(tts, dict) and is_str(tts.get("engine")), "brief.tts: must be an object with an engine")
    tb = d.get("take_budget")
    e.need(isinstance(tb, dict) and all(is_int(tb.get(k)) and tb.get(k) >= 1 for k in ("still", "clip")),
           "brief.take_budget: needs still and clip as whole numbers of at least 1")
    e.need(d.get("owner") is None or is_str(d.get("owner")), "brief.owner: must be a string or null")


def check_research(d, e):
    if not e.need(isinstance(d, dict), "research: must be an object"):
        return
    e.need(d.get("version") == 1, "research.version: must be 1")
    ph = d.get("phrases")
    if e.need(isinstance(ph, list), "research.phrases: must be a list"):
        for i, p in enumerate(ph):
            if not e.need(isinstance(p, dict), f"research.phrases[{i}]: must be an object"):
                continue
            e.need(is_str(p.get("text")), f"research.phrases[{i}].text: must be the phrase, word for word")
            e.need(is_str(p.get("source")) and URL.match(p.get("source", "")), f"research.phrases[{i}].source: must be an http(s) URL")
            e.need(p.get("kind") in KINDS, f"research.phrases[{i}].kind: must be pain, desire, objection or praise")
    facts = d.get("facts")
    if e.need(isinstance(facts, list), "research.facts: must be a list"):
        seen = set()
        for i, f in enumerate(facts):
            if not e.need(isinstance(f, dict), f"research.facts[{i}]: must be an object"):
                continue
            fid = f.get("id")
            e.need(is_str(fid) and fid not in seen, f"research.facts[{i}].id: must be a unique string")
            seen.add(fid)
            e.need(is_str(f.get("text")), f"research.facts[{i}].text: must be a nonempty string")
            e.need(is_str(f.get("source")) and URL.match(f.get("source", "")),
                   f"research.facts[{i}].source: a fact without a source is not a fact; give an http(s) URL")
            e.need(f.get("surprise") is None or is_num(f.get("surprise")), f"research.facts[{i}].surprise: must be a number")
    for k in ("hook_patterns", "category_codes", "misconceptions"):
        v = d.get(k)
        e.need(isinstance(v, list) and all(is_str(x) for x in v), f"research.{k}: must be a list of strings")


def check_script(d, e, research=None):
    if not e.need(isinstance(d, dict), "script: must be an object"):
        return
    e.need(d.get("version") == 1, "script.version: must be 1")
    e.need(d.get("framework") in FRAMEWORKS, f"script.framework: must be one of {', '.join(sorted(FRAMEWORKS))}")
    hooks = d.get("hooks")
    hook_ids = set()
    if e.need(isinstance(hooks, list), "script.hooks: must be a list"):
        for i, h in enumerate(hooks):
            if not e.need(isinstance(h, dict), f"script.hooks[{i}]: must be an object"):
                continue
            hid = h.get("id")
            e.need(is_str(hid) and re.match(r"^h\d{2,3}$", hid) and hid not in hook_ids, f"script.hooks[{i}].id: must be a unique id such as h01")
            hook_ids.add(hid)
            e.need(h.get("type") in HOOK_TYPES, f"script.hooks[{i}].type: must be one of {', '.join(sorted(HOOK_TYPES))}")
            for k in ("visual", "spoken", "text"):
                e.need(is_str(h.get(k), True), f"script.hooks[{i}].{k}: must be a string")
            s = h.get("score")
            e.need(s is None or (is_num(s) and 0 <= s <= 1), f"script.hooks[{i}].score: must be null or 0 to 1")
    ch = d.get("chosen_hook")
    e.need(ch is None or ch in hook_ids, f"script.chosen_hook: {ch!r} is not a hook id")
    th = d.get("top_hooks")
    e.need(th is None or (isinstance(th, list) and all(x in hook_ids for x in th)),
           "script.top_hooks: must be a list of hook ids (written by hooks --record)")
    lines = d.get("lines")
    if e.need(isinstance(lines, list) and lines, "script.lines: must be a nonempty list"):
        seen = set()
        facts = {f.get("id") for f in (research or {}).get("facts", []) if isinstance(f, dict)} if research else None
        for i, ln in enumerate(lines):
            if not e.need(isinstance(ln, dict), f"script.lines[{i}]: must be an object"):
                continue
            lid = ln.get("id")
            e.need(is_str(lid) and re.match(r"^l\d{2,3}$", lid) and lid not in seen, f"script.lines[{i}].id: must be a unique id such as l01")
            seen.add(lid)
            e.need(ln.get("role") in ROLES, f"script.lines[{i}].role: must be one of {', '.join(sorted(ROLES))}")
            e.need(is_str(ln.get("text")), f"script.lines[{i}].text: must be a nonempty string")
            e.need(ln.get("tone") in TONES, f"script.lines[{i}].tone: must be one of {', '.join(sorted(TONES))}")
            pa = ln.get("pause_after")
            e.need(is_num(pa) and 0 <= pa <= 3, f"script.lines[{i}].pause_after: must be 0 to 3 seconds")
            if i == 0:
                e.need(ln.get("link") is None, "script.lines[0].link: the first line has null")
            else:
                e.need(ln.get("link") in LINKS, f"script.lines[{i}].link: must be but or therefore")
            e.need(ln.get("claim") is None or is_str(ln.get("claim")), f"script.lines[{i}].claim: must be a string or null")
            sr = ln.get("source_ref")
            e.need(sr is None or is_str(sr), f"script.lines[{i}].source_ref: must be a string or null")
            if ln.get("claim") is not None:
                e.need(sr is not None, f"script.lines[{i}].source_ref: a line with a claim needs a fact id")
            if sr is not None and facts is not None:
                e.need(sr in facts, f"script.lines[{i}].source_ref: {sr!r} is not a fact id in research.json")
            if "provider_text" in ln:
                e.need(is_str(ln.get("provider_text")), f"script.lines[{i}].provider_text: must be a nonempty string")
    e.need(isinstance(d.get("last_line_written_first"), bool), "script.last_line_written_first: must be true or false")


def check_shots(d, e, script=None):
    if not e.need(isinstance(d, dict), "shots: must be an object"):
        return
    e.need(d.get("version") == 1, "shots.version: must be 1")
    e.need(d.get("aspect") == "9:16", "shots.aspect: must be 9:16")
    e.need(d.get("size") == [1080, 1920], "shots.size: must be [1080, 1920]")
    e.need(is_int(d.get("fps")) and d.get("fps") > 0, "shots.fps: must be a whole number above 0")
    e.need(is_str(d.get("language")), "shots.language: must be a BCP-47 code")
    e.need(is_int(d.get("duration_ms")) and d.get("duration_ms") > 0, "shots.duration_ms: must be a whole number of ms")
    e.need(isinstance(d.get("ai_label"), bool), "shots.ai_label: must be true or false")
    shots = d.get("shots")
    if not e.need(isinstance(shots, list) and shots, "shots.shots: must be a nonempty list"):
        return
    line_ids = {ln.get("id") for ln in (script or {}).get("lines", []) if isinstance(ln, dict)} if script else None
    t = 0
    for i, s in enumerate(shots):
        w = f"shots[{i}]"
        if not e.need(isinstance(s, dict), f"{w}: must be an object"):
            continue
        e.need(s.get("id") == f"s{i + 1:02d}", f"{w}.id: must be s{i + 1:02d} (s and two digits, in order)")
        e.need(s.get("role") in ROLES, f"{w}.role: must be one of {', '.join(sorted(ROLES))}")
        lid = s.get("line_id")
        e.need(lid is None or is_str(lid), f"{w}.line_id: must be a line id or null")
        if lid is not None and line_ids is not None:
            e.need(lid in line_ids, f"{w}.line_id: {lid!r} is not a line in script.json")
        sh = s.get("share")
        e.need(is_num(sh) and 0 < sh <= 1, f"{w}.share: must be above 0 and at most 1")
        st, du = s.get("start_ms"), s.get("duration_ms")
        if e.need(is_int(st) and st >= 0, f"{w}.start_ms: must be a whole number of ms"):
            e.need(st == t, f"{w}.start_ms: is {st}, the shot before ends at {t}")
        if e.need(is_int(du) and du > 0, f"{w}.duration_ms: must be a whole number of ms above 0"):
            t = (st if is_int(st) else t) + du
        vo = s.get("vo")
        if lid is not None or vo is not None:
            if e.need(isinstance(vo, dict), f"{w}.vo: must be an object with text, provider_text, measured_ms"):
                e.need(is_str(vo.get("text"), True), f"{w}.vo.text: must be a string")
                e.need(is_str(vo.get("provider_text"), True), f"{w}.vo.provider_text: must be a string")
                m = vo.get("measured_ms")
                e.need(m is None or (is_num(m) and m >= 0), f"{w}.vo.measured_ms: must be null or ms")
        ost = s.get("on_screen_text")
        if ost is not None and e.need(isinstance(ost, dict), f"{w}.on_screen_text: must be an object or null"):
            e.need(is_str(ost.get("text")), f"{w}.on_screen_text.text: must be a nonempty string")
            e.need(ost.get("zone") in ZONES, f"{w}.on_screen_text.zone: must be top, middle or bottom")
            i_, o_ = ost.get("in_ms"), ost.get("out_ms")
            e.need(is_int(i_) and is_int(o_) and i_ < o_, f"{w}.on_screen_text: in_ms and out_ms must be whole ms with in before out")
        v = s.get("visual")
        if e.need(isinstance(v, dict), f"{w}.visual: must be an object"):
            e.need(v.get("type") in VISUAL_TYPES, f"{w}.visual.type: must be one of {', '.join(sorted(VISUAL_TYPES))}")
            e.need(is_str(v.get("description")), f"{w}.visual.description: must say what the viewer must understand")
            e.need(is_str(v.get("first_frame")), f"{w}.visual.first_frame: must describe a picture at rest")
            e.need(v.get("last_frame") is None or is_str(v.get("last_frame")), f"{w}.visual.last_frame: must be a string or null")
            e.need(is_str(v.get("motion"), True), f"{w}.visual.motion: must be a string")
            e.need(v.get("camera") in CAMERAS, f"{w}.visual.camera: must be one move: {', '.join(sorted(CAMERAS))}")
            e.need(v.get("shot_size") in SHOT_SIZES, f"{w}.visual.shot_size: must be one of {', '.join(sorted(SHOT_SIZES))}")
            e.need(v.get("subject_position") in POSITIONS, f"{w}.visual.subject_position: must be one of {', '.join(sorted(POSITIONS))}")
            e.need(v.get("text_zone") is None or v.get("text_zone") in ZONES, f"{w}.visual.text_zone: must be top, middle, bottom or null")
            for k in ("characters", "references"):
                e.need(isinstance(v.get(k), list) and all(is_str(x) for x in v.get(k, [])), f"{w}.visual.{k}: must be a list of strings")
            for k in ("product", "prompt", "negative_prompt", "model"):
                e.need(v.get(k) is None or is_str(v.get(k), True), f"{w}.visual.{k}: must be a string or null")
            e.need(v.get("seed") is None or is_int(v.get("seed")), f"{w}.visual.seed: must be a whole number or null")
            e.need(v.get("job") is None or v.get("job") in JOBS, f"{w}.visual.job: must be one of {', '.join(sorted(JOBS))} or absent")
            for k in ("stylised", "speaks"):
                e.need(v.get(k) is None or isinstance(v.get(k), bool), f"{w}.visual.{k}: must be true or false")
        au = s.get("audio")
        if e.need(isinstance(au, dict), f"{w}.audio: must be an object"):
            if e.need(isinstance(au.get("sfx"), list), f"{w}.audio.sfx: must be a list"):
                for j, x in enumerate(au["sfx"]):
                    e.need(is_str(x) or (isinstance(x, dict) and is_str(x.get("file"))
                                         and (x.get("at_ms") is None or is_num(x.get("at_ms")))
                                         and (x.get("gain_db") is None or is_num(x.get("gain_db")))),
                           f"{w}.audio.sfx[{j}]: must be a path or {{file, at_ms, gain_db}}")
            e.need(au.get("room_tone") is None or is_str(au.get("room_tone"), True), f"{w}.audio.room_tone: must be a description or null")
            e.need(isinstance(au.get("keep_clip_audio"), bool), f"{w}.audio.keep_clip_audio: must be true or false")
        e.need(is_str(s.get("transition_in")), f"{w}.transition_in: must be a string such as cut")
        cl = s.get("claim")
        e.need(isinstance(cl, dict) and "text" in cl and "source_ref" in cl, f"{w}.claim: must be an object with text and source_ref")
        stt = s.get("status")
        if e.need(isinstance(stt, dict), f"{w}.status: must be an object"):
            e.need(stt.get("stage") in STAGES, f"{w}.status.stage: must be one of {', '.join(sorted(STAGES))}")
            tk = stt.get("takes")
            e.need(isinstance(tk, dict) and isinstance(tk.get("still"), list) and isinstance(tk.get("clip"), list),
                   f"{w}.status.takes: must hold still and clip lists")
            e.need(stt.get("verdict") is None or stt.get("verdict") in VERDICTS, f"{w}.status.verdict: must be ship, hold, block or null")
            sc = stt.get("score")
            e.need(sc is None or (is_num(sc) and 0 <= sc <= 100), f"{w}.status.score: must be null or 0 to 100")
            for k in ("still", "clip", "last_still"):
                e.need(stt.get(k) is None or is_str(stt.get(k)), f"{w}.status.{k}: must be a project path or null")
    if is_int(d.get("duration_ms")):
        e.need(d["duration_ms"] == t, f"shots.duration_ms: is {d['duration_ms']}, the shots add up to {t}")


CHECKERS = {"brief": check_brief, "research": check_research, "script": check_script, "shots": check_shots}


def cmd_validate(a):
    p = project(a)
    which = FILES if a.file == "all" else (a.file,)
    data = {}
    for name in FILES:
        f = p / f"{name}.json"
        if f.exists():
            data[name] = load(f, f"{name}.json")
    if a.file == "all" and "brief" not in data:
        raise Fail("brief.json not found; it comes first")
    errors = Errors()
    for name in which:
        if name not in data:
            if a.file != "all":
                raise Fail(f"{name}.json not found in {p}")
            print(f"skipped={name}")
            continue
        n0 = len(errors)
        if name == "script":
            check_script(data[name], errors, data.get("research"))
        elif name == "shots":
            check_shots(data[name], errors, data.get("script"))
        else:
            CHECKERS[name](data[name], errors)
        print(f"{name}={'ok' if len(errors) == n0 else 'failed'}")
    for msg in errors:
        print(f"error: {msg}", file=sys.stderr)
    if errors:
        raise Fail(f"{len(errors)} problem(s) found", 1)


# ---------------------------------------------------------------- lint

def read_list(path):
    out = []
    for raw in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s and not s.startswith("#"):
            out.append(nfc(s))
    return out


def phrase_hit(phrase, text):
    p, t = nfc(phrase).casefold(), nfc(text).casefold()
    if re.search(r"[A-Za-z]", p):
        return re.search(r"(?<![\w])" + re.escape(p).replace(r"\ ", r"\s+") + r"(?![\w])", t) is not None
    return p in t


NOT_X_ITS_Y = [re.compile(nfc(r), re.I) for r in (
    r"\bnot\b[^.!?।]{0,60}?[,;:]\s*(?:it'?s|it is|this is|that'?s|they'?re|but)\b",
    r"\b(?:isn'?t|aren'?t|wasn'?t)\b[^.!?।]{0,60}?[,;:]\s*(?:it'?s|it is|this is|that'?s|they'?re)\b",
    r"\bit'?s not (?:about|just)\b",
    r"নয়\s*[,،]?\s*(?:বরং|এটা|এটি|আসলে)",
    r"না\s*,\s*বরং",
    r"नहीं\s*,?\s*(?:बल्कि|ये|यह|असल में)",
)]
VAGUE = [nfc(x) for x in (
    "experts say", "experts agree", "studies show", "studies have shown", "research shows", "research says",
    "scientists say", "doctors recommend", "doctors say", "science says", "it is said", "many people say",
    "বিশেষজ্ঞরা বলেন", "বিশেষজ্ঞদের মতে", "গবেষণায় দেখা গেছে", "গবেষণা বলছে",
    "विशेषज्ञ कहते हैं", "विशेषज्ञों के अनुसार", "शोध बताते हैं", "शोध से पता चला", "अध्ययन बताते हैं",
)]
AND_THEN = [nfc(x) for x in ("and then", "আর তারপর", "और फिर")]
CAMERA_WORDS = re.compile(r"\b(?:camera|pans?|panning|tilts?|tilting|zooms?|zooming|dolly|push(?:es)? in|pull(?:s)? out|"
                          r"orbits?|orbiting|tracking shot|crane)\b", re.I)
DIGIT = re.compile(r"\d")  # \d matches Bengali and Devanagari digits too


def rates():
    data = load(REFS / "speech-rates.json", "speech-rates.json")
    return data


def line_measured_ms(shots, line_id):
    vals = [s.get("vo", {}).get("measured_ms") for s in shots if s.get("line_id") == line_id and isinstance(s.get("vo"), dict)]
    if not vals or any(v is None for v in vals):
        return None
    return sum(vals)  # voiceover writes each shot's share of its line


def texts_of(script, shots):
    """Every human-facing text with a label, for the text checks."""
    out = []
    for ln in script.get("lines", []):
        out.append((ln.get("id"), ln.get("text") or ""))
        if ln.get("provider_text"):
            out.append((f"{ln.get('id')}.provider_text", ln["provider_text"]))
    for h in script.get("hooks", []):
        for k in ("spoken", "text", "visual"):
            out.append((f"{h.get('id')}.{k}", h.get(k) or ""))
    for s in (shots or {}).get("shots", []):
        ost = s.get("on_screen_text")
        if isinstance(ost, dict):
            out.append((f"{s.get('id')}.on_screen_text", ost.get("text") or ""))
        vo = s.get("vo")
        if isinstance(vo, dict):
            out.append((f"{s.get('id')}.vo.text", vo.get("text") or ""))
            out.append((f"{s.get('id')}.vo.provider_text", vo.get("provider_text") or ""))
    return out


def lint(p):
    brief = load(p / "brief.json", "brief.json")
    script = load(p / "script.json", "script.json")
    research = load(p / "research.json", "research.json") if (p / "research.json").exists() else None
    shots = load(p / "shots.json", "shots.json") if (p / "shots.json").exists() else None
    look = load(p / "look.json", "look.json") if (p / "look.json").exists() else None
    e = Errors()
    check_brief(brief, e)
    check_script(script, e)
    if shots is not None:
        check_shots(shots, e, script)
    if e:
        for msg in e:
            print(f"error: {msg}", file=sys.stderr)
        raise Fail("fix the schema errors first (see validate)", 1)

    lines = script["lines"]
    shot_list = shots["shots"] if shots else []
    lang = lang_key(brief["language"])
    rt = rates()
    rate = rt["rates"].get(lang, rt["rates"]["default"])
    duration_ms = brief["duration_s"] * 1000
    checks = []

    def add(n, sev, ok, value, note):
        checks.append({"id": f"SCR-{n}", "type": "mechanical", "pass": bool(ok), "severity": sev, "value": value, "note": note})

    # SCR-1 word budget
    measured = {ln["id"]: line_measured_ms(shot_list, ln["id"]) for ln in lines}
    silent_ms = sum(s["duration_ms"] for s in shot_list if s.get("line_id") is None)
    if shot_list and all(v is not None for v in measured.values()):
        total = sum(measured.values()) + silent_ms
        off = abs(total - duration_ms) / duration_ms
        add(1, "critical", off <= 0.05, round(total),
            f"measured audio {total / 1000:.2f} s against {duration_ms / 1000:g} s ({off * 100:.1f}% off, 5% allowed)")
    else:
        n = sum(len(words(ln["text"])) for ln in lines)
        est = n / rate + sum(ln["pause_after"] for ln in lines) + silent_ms / 1000
        over = est > duration_ms / 1000 * 1.05
        thin = est < duration_ms / 1000 * 0.6
        note = f"{n} words at {rate} words/s ({rt.get('status', 'provisional')} rate for {lang}) is about {est:.1f} s for {duration_ms / 1000:g} s"
        if thin:
            note += "; the script is too thin for the length"
        add(1, "critical", not over and not thin, round(est * 1000), note)

    # SCR-2 first line fits 3 s and is the chosen hook
    first = lines[0]
    m = measured.get(first["id"])
    secs = m / 1000 if m is not None else len(words(first["text"])) / rate
    hook = next((h for h in script.get("hooks", []) if h.get("id") == script.get("chosen_hook")), None)
    names = hook is not None and nfc(hook.get("spoken", "")).strip() != "" and nfc(hook["spoken"]).strip() in nfc(first["text"])
    problems = []
    if secs > 3.0:
        problems.append(f"first line takes {secs:.1f} s, at most 3 s")
    if first["role"] != "hook":
        problems.append("first line role is not hook")
    if not names:
        problems.append("first line does not carry the chosen hook's spoken line" if hook else "no chosen_hook set")
    add(2, "critical", not problems, round(secs * 1000), "; ".join(problems) or f"first line {secs:.1f} s and carries the chosen hook")

    # SCR-3 hook triples
    bad = []
    for h in script.get("hooks", []):
        missing = [k for k in ("visual", "spoken", "text") if not (h.get(k) or "").strip()]
        if missing:
            bad.append(f"{h.get('id')} lacks {', '.join(missing)}")
        elif len(words(h["text"])) > 5:
            bad.append(f"{h.get('id')} on-screen text has {len(words(h['text']))} words, at most 5")
    if not script.get("hooks"):
        bad.append("no hooks")
    add(3, "critical", not bad, len(bad), "; ".join(bad) or "every hook has visual, spoken line and text of at most 5 words")

    # SCR-4 sentence length
    long_ = []
    for ln in lines:
        for snt in sentences(ln["text"]):
            if len(words(snt)) > 15:
                long_.append(f"{ln['id']} has a sentence of {len(words(snt))} words")
    add(4, "major", not long_, len(long_), "; ".join(long_) or "no spoken sentence over 15 words")

    # SCR-5 banned phrases
    banned = read_list(REFS / "banned-phrases.txt")
    if look and isinstance(look.get("banned"), list):
        banned += [nfc(x) for x in look["banned"] if isinstance(x, str) and x.strip()]
    hits = []
    for label, text in texts_of(script, shots):
        if label.endswith(".visual"):
            continue
        for b in banned:
            if phrase_hit(b, text):
                hits.append(f"{label}: {b}")
    add(5, "major", not hits, len(hits), "; ".join(hits) or f"none of {len(banned)} banned phrases used")

    # SCR-6 at most one "not X, it's Y"
    nx = [ln["id"] for ln in lines for r in NOT_X_ITS_Y if r.search(nfc(ln["text"]))]
    add(6, "major", len(nx) <= 1, len(nx), f"'not X, it's Y' in {', '.join(nx)}; keep at most one" if len(nx) > 1
        else f"{len(nx)} 'not X, it's Y' construction(s)")

    # SCR-7 claims sourced
    fact_ids = {f.get("id") for f in (research or {}).get("facts", []) if isinstance(f, dict) and f.get("source")}
    unsourced = []
    for ln in lines:
        if ln.get("claim") is not None and ln.get("source_ref") not in fact_ids:
            unsourced.append(f"{ln['id']} claim has no fact in research.json")
        elif ln.get("claim") is None and DIGIT.search(ln["text"]):
            unsourced.append(f"{ln['id']} states a number without a claim and source_ref")
    for s in shot_list:
        cl = s.get("claim") or {}
        if cl.get("text") is not None and cl.get("source_ref") not in fact_ids:
            unsourced.append(f"{s['id']} claim has no fact in research.json")
    add(7, "critical", not unsourced, len(unsourced), "; ".join(unsourced) or "every claim has a source_ref in research.json")

    # SCR-8 one CTA, last
    ctas = [i for i, ln in enumerate(lines) if ln["role"] == "cta"]
    ok = len(ctas) == 1 and ctas[0] == len(lines) - 1
    add(8, "critical", ok, len(ctas), "one CTA line and it is last" if ok else
        f"{len(ctas)} CTA line(s); need exactly one and it must be the last line")

    # SCR-9 vague attribution
    vague = [f"{ln['id']}: {v}" for ln in lines for v in VAGUE
             if phrase_hit(v, ln["text"]) and ln.get("source_ref") not in fact_ids]
    add(9, "critical", not vague, len(vague), "; ".join(vague) or "no vague attribution")

    # SCR-10 em dashes
    dashes = [label for label, text in texts_of(script, shots) if "\u2014" in text]
    add(10, "major", not dashes, len(dashes), f"em dash in {', '.join(dashes)}" if dashes else "no em dashes")

    # SCR-11 Indic integrity
    issues = []
    for label, text in texts_of(script, shots):
        if json.loads(json.dumps(text, ensure_ascii=False)) != text:
            issues.append(f"{label} does not survive a JSON round trip")
        if nfc(text) != text:
            issues.append(f"{label} changes under NFC normalisation")
    if lang in NATIVE:
        lo, hi = NATIVE[lang]
        others = [r for k, r in NATIVE.items() if r != (lo, hi)]
        for ln in lines:
            t = ln["text"]
            if not any(lo <= ord(c) <= hi for c in t):
                issues.append(f"{ln['id']} has no {lang} script; write Indic words in native script")
            # the danda and double danda (U+0964, U+0965) are shared by every Indic script
            if any(a_ <= ord(c) <= b_ and c not in "\u0964\u0965" for c in t for a_, b_ in others):
                issues.append(f"{ln['id']} mixes in another Indic script")
    add(11, "critical", not issues, len(issues), "; ".join(issues) or "text is NFC, round-trips and is in native script")

    # SCR-12 links are but/therefore
    links = []
    for i, ln in enumerate(lines):
        if i and ln.get("link") not in LINKS:
            links.append(f"{ln['id']} link is {ln.get('link')!r}")
        for x in AND_THEN:
            if phrase_hit(x, ln["text"]):
                links.append(f"{ln['id']} says '{x}'")
    add(12, "major", not links, len(links), "; ".join(links) or "every line follows with but or therefore")

    # SCR-13 shares and line coverage
    sh_issues = []
    if shots:
        by_line = {}
        for s in shot_list:
            if s.get("line_id") is not None:
                by_line.setdefault(s["line_id"], []).append(s["share"])
        for ln in lines:
            if ln["id"] not in by_line:
                sh_issues.append(f"{ln['id']} has no shot")
            elif abs(sum(by_line[ln["id"]]) - 1) > 0.001:
                sh_issues.append(f"{ln['id']} shares sum to {sum(by_line[ln['id']]):.3f}")
    add(13, "critical", not sh_issues, len(sh_issues),
        "; ".join(sh_issues) or ("shares of each line sum to 1" if shots else "no shots.json yet"))

    # SCR-14 no shot over 4 s unless footage
    longs = [f"{s['id']} is {s['duration_ms'] / 1000:.1f} s" for s in shot_list
             if s["duration_ms"] > 4000 and s["visual"]["type"] != "footage"]
    add(14, "major", not longs, len(longs), "; ".join(longs) + "; cut within 4 s" if longs else
        ("no shot over 4 s without a cut" if shots else "no shots.json yet"))

    # SCR-15 shot lengths vary
    durs = [s["duration_ms"] for s in shot_list]
    same = len(durs) >= 3 and len(set(durs)) == 1
    add(15, "minor", not same, len(set(durs)), "all shots have the same length; vary them" if same else
        ("shot lengths vary" if shots else "no shots.json yet"))

    # SCR-16 on-screen text readable
    unread = []
    for s in shot_list:
        ost = s.get("on_screen_text")
        if isinstance(ost, dict):
            need = visible_chars(ost["text"]) / READ_CPS * 1000
            if ost["out_ms"] - ost["in_ms"] < need:
                unread.append(f"{s['id']} shows {visible_chars(ost['text'])} characters for "
                              f"{(ost['out_ms'] - ost['in_ms']) / 1000:.1f} s, needs {need / 1000:.1f} s")
    add(16, "major", not unread, len(unread), "; ".join(unread) or "on-screen text is on long enough to read")

    # SCR-17 generated footage share when real anchors exist
    total = sum(durs) or 1
    gen = sum(s["duration_ms"] for s in shot_list if s["visual"]["type"] == "generated_video")
    share = gen / total
    ok = not shots or share <= 0.34 or not brief["real_anchors"]
    add(17, "minor", ok, round(share, 3), f"generated video is {share * 100:.0f}% of runtime" +
        ("; keep it near a third when real anchors exist" if not ok else ""))

    # SCR-18 ai_label
    # a clearly non-photoreal shot (visual.stylised) does not need the label
    people = [s["id"] for s in shot_list if s["visual"]["type"].startswith("generated_") and s["visual"]["characters"]
              and s["visual"].get("stylised") is not True]
    ok = not people or shots.get("ai_label") is True
    add(18, "critical", ok, len(people), f"generated people in {', '.join(people)} but ai_label is false" if not ok
        else "ai_label matches the shots")

    # SCR-19 motion holds only subject movement
    cam = [s["id"] for s in shot_list if CAMERA_WORDS.search(s["visual"].get("motion") or "")]
    add(19, "major", not cam, len(cam), f"camera move written in motion of {', '.join(cam)}; put it in visual.camera" if cam
        else "motion fields hold only subject movement")

    failed_crit = any(not c["pass"] and c["severity"] == "critical" for c in checks)
    score = max(0, 100 - sum({"critical": 30, "major": 10, "minor": 4}[c["severity"]] for c in checks if not c["pass"]))
    verdict = "block" if failed_crit or score < 50 else ("ship" if score >= 75 else "hold")
    return {"version": 1, "rubric": "1", "target": "script.json", "kind": "script", "checks": checks,
            "score": score, "verdict": verdict}


def cmd_lint(a):
    p = project(a)
    judge = lint(p)
    write_json(p / "judge" / "script.json", judge)
    for c in judge["checks"]:
        if not c["pass"]:
            print(f"fail={c['id']} severity={c['severity']} note={c['note']}")
    print(f"score={judge['score']}")
    print(f"verdict={judge['verdict']}")
    print(f"judge={p / 'judge' / 'script.json'}")
    if any(not c["pass"] and c["severity"] == "critical" for c in judge["checks"]):
        raise Fail("a critical script check failed", 5)


# ---------------------------------------------------------------- hooks

def pairs(ids):
    out = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            out.append((ids[i], ids[j]))
            out.append((ids[j], ids[i]))
    return out


def cmd_hooks(a):
    p = project(a)
    sp = p / "script.json"
    script = load(sp, "script.json")
    hooks = script.get("hooks") or []
    ids = [h.get("id") for h in hooks]
    if len(ids) < 2:
        raise Fail("script.json needs at least two hooks to compare")
    if len(set(ids)) != len(ids) or not all(is_str(x) for x in ids):
        raise Fail("hook ids must be unique strings")
    if not a.record:
        if len(ids) < 15:
            print(f"note: {len(ids)} hooks; write 15 to 20 that differ in structure", file=sys.stderr)
        print("n | id | type | text | spoken | visual")
        for n, h in enumerate(hooks, 1):
            print(f"{n} | {h.get('id')} | {h.get('type')} | {h.get('text')} | {h.get('spoken')} | {h.get('visual')}")
        print("")
        for n, (x, y) in enumerate(pairs(ids), 1):
            print(f"match={n} a={x} b={y}")
        print(f"matches={len(pairs(ids))}")
        return
    rec = load(a.record, "record file")
    order = pairs(ids)
    if not isinstance(rec, list) or not rec:
        raise Fail("record file must be a JSON list: winner ids in match order, or {a, b, winner} objects")
    games = []
    for i, r in enumerate(rec):
        if isinstance(r, str):
            if i >= len(order):
                raise Fail(f"record has {len(rec)} winners but there are only {len(order)} matches")
            x, y, w = order[i][0], order[i][1], r
        elif isinstance(r, dict):
            x, y, w = r.get("a"), r.get("b"), r.get("winner")
        else:
            raise Fail(f"record entry {i} must be a hook id or an object with a, b, winner")
        if x not in ids or y not in ids or x == y:
            raise Fail(f"record entry {i}: a and b must be two different hook ids")
        if w not in (x, y):
            raise Fail(f"record entry {i}: winner {w!r} is not {x} or {y}")
        games.append((x, y, w))
    wins = {h: 0 for h in ids}
    played = {h: 0 for h in ids}
    for x, y, w in games:
        played[x] += 1
        played[y] += 1
        wins[w] += 1
    scores = {h: (round(wins[h] / played[h], 3) if played[h] else None) for h in ids}
    for h in hooks:
        h["score"] = scores[h["id"]]
    ranked = sorted([h for h in ids if scores[h] is not None], key=lambda h: (-scores[h], ids.index(h)))
    script["top_hooks"] = ranked[:3]
    write_json(sp, script)
    for h in ids:
        print(f"score {h}={scores[h]}")
    print(f"top={','.join(ranked[:3])}")
    print(f"games={len(games)}")


# ---------------------------------------------------------------- lines and retime

def provider_text(line, shot_list):
    if line.get("provider_text"):
        return line["provider_text"]
    mine = [s["vo"]["provider_text"] for s in shot_list
            if s.get("line_id") == line["id"] and isinstance(s.get("vo"), dict) and (s["vo"].get("provider_text") or "").strip()]
    if not mine:
        return line["text"]
    if len(set(mine)) == 1:
        return mine[0]
    return " ".join(x.strip() for x in mine)


def cmd_lines(a):
    p = project(a)
    brief = load(p / "brief.json", "brief.json")
    script = load(p / "script.json", "script.json")
    shots = load(p / "shots.json", "shots.json") if (p / "shots.json").exists() else {"shots": []}
    e = Errors()
    check_script(script, e)
    if e:
        for msg in e:
            print(f"error: {msg}", file=sys.stderr)
        raise Fail("script.json is not valid")
    # text is what is shown (captions and words.json use it); provider_text is what the engine reads
    out = {"language": brief.get("language"), "lines": []}
    for ln in script["lines"]:
        row = {"id": ln["id"], "text": ln["text"], "tone": ln["tone"], "pause_after": ln["pause_after"]}
        said = provider_text(ln, shots.get("shots", []))
        if said != ln["text"]:
            row["provider_text"] = said
        out["lines"].append(row)
    voice = (brief.get("tts") or {}).get("voice")
    if voice:
        out["voice"] = voice
    dest = p / "lines.json"
    write_json(dest, out)
    print(f"lines={dest}")
    print(f"count={len(out['lines'])}")


def cmd_retime(a):
    p = project(a)
    script = load(p / "script.json", "script.json")
    sp = p / "shots.json"
    shots = load(sp, "shots.json")
    parts = load(a.parts or (p / "voice" / "parts.json"), "parts.json")
    plines = parts.get("lines") if isinstance(parts, dict) else None
    if not isinstance(plines, list) or not plines:
        raise Fail("parts.json has no lines")
    slines = [ln.get("id") for ln in script.get("lines", [])]
    span = {}
    have_ids = all(isinstance(x, dict) and x.get("id") for x in plines)
    if not have_ids and len(plines) != len(slines):
        raise Fail(f"parts.json has {len(plines)} lines without ids and script.json has {len(slines)}; they must match")
    for i, x in enumerate(plines):
        if not isinstance(x, dict):
            raise Fail(f"parts line {i} must be an object")
        lid = x["id"] if have_ids else slines[i]
        try:
            if "clip_start" in x and "clip_end" in x:
                ms = (float(x["clip_end"]) - float(x["clip_start"])) * 1000
            elif "duration" in x:
                ms = float(x["duration"]) * 1000
            else:
                ms = (float(x["end"]) - float(x["start"])) * 1000
        except (KeyError, TypeError, ValueError):
            raise Fail(f"parts line {i} needs clip_start and clip_end, duration, or start and end")
        if ms <= 0:
            raise Fail(f"parts line {i} has no length")
        span[lid] = ms
    used = {s.get("line_id") for s in shots.get("shots", []) if s.get("line_id") is not None}
    missing = sorted(used - set(span))
    if missing:
        raise Fail(f"no timing in parts.json for line(s) {', '.join(missing)}")
    done = {}  # line id -> share used so far
    t = 0
    for s in shots["shots"]:
        lid = s.get("line_id")
        old_start, old_dur = s.get("start_ms", 0), s.get("duration_ms", 0)
        if lid is None:
            d = s["duration_ms"]
        else:
            before = done.get(lid, 0.0)
            done[lid] = before + float(s["share"])
            # cumulative rounding keeps a line's shots summing to the line exactly
            d = round(span[lid] * min(done[lid], 1.0)) - round(span[lid] * min(before, 1.0))
            d = max(d, 1)
        s["start_ms"] = t
        s["duration_ms"] = d
        ost = s.get("on_screen_text")
        if isinstance(ost, dict) and isinstance(ost.get("in_ms"), int) and isinstance(ost.get("out_ms"), int):
            # text keeps its place in the shot; text that ran to the shot's end still does
            rel_in = min(max(0, ost["in_ms"] - old_start), d - 1)
            rel_out = ost["out_ms"] - old_start
            rel_out = d if rel_out >= old_dur else min(max(rel_out, rel_in + 1), d)
            ost["in_ms"], ost["out_ms"] = t + rel_in, t + rel_out
        t += d
    shots["duration_ms"] = t
    write_json(sp, shots)
    for s in shots["shots"]:
        print(f"{s['id']} start_ms={s['start_ms']} duration_ms={s['duration_ms']}")
    print(f"duration_ms={t}")


# ---------------------------------------------------------------- similar and init

def grams(text, n):
    toks = [re.sub(r"[^\w]", "", w, flags=re.UNICODE) for w in nfc(text).casefold().split()]
    toks = [w for w in toks if w]
    if len(toks) < n:
        return {tuple(toks)} if toks else set()
    return {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def script_text(path):
    d = pathlib.Path(path)
    f = d / "script.json" if d.is_dir() else d
    s = load(f, f"script.json in {path}")
    return " ".join(ln.get("text", "") for ln in s.get("lines", []) if isinstance(ln, dict))


def cmd_similar(a):
    p = project(a)
    mine = script_text(p)
    worst = 0.0
    for other in a.against:
        x, y = grams(mine, 3), grams(script_text(other), 3)
        sim = len(x & y) / len(x | y) if x | y else 0.0
        worst = max(worst, sim)
        print(f"similar={other} score={sim:.3f}")
    print(f"max={worst:.3f}")
    if worst > a.limit:
        raise Fail(f"script is {worst:.2f} similar to an earlier one (limit {a.limit}); platforms demote templated series", 5)


def cmd_init(a):
    p = pathlib.Path(a.project)
    for sub in ("sheets", "voice", "takes", "judge", "audio", "captions", "out"):
        (p / sub).mkdir(parents=True, exist_ok=True)
    print(f"project={p.resolve()}")
    for name in ("brief", "research", "script", "look", "shots"):
        print(f"{name}={'exists' if (p / f'{name}.json').exists() else 'missing'}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="video_script.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "validate", "lint", "hooks", "lines", "retime", "similar"):
        sp = sub.add_parser(name)
        sp.add_argument("--project", required=True)
        if name == "validate":
            sp.add_argument("--file", default="all", choices=list(FILES) + ["all"])
        if name == "hooks":
            sp.add_argument("--record", help="JSON list of the judges' winners")
        if name == "retime":
            sp.add_argument("--parts", help="parts.json from voiceover (default: <project>/voice/parts.json)")
        if name == "similar":
            sp.add_argument("--against", nargs="+", required=True, help="earlier project folders or script.json files")
            sp.add_argument("--limit", type=float, default=0.8)
    a = ap.parse_args(argv)
    try:
        {"init": cmd_init, "validate": cmd_validate, "lint": cmd_lint, "hooks": cmd_hooks, "lines": cmd_lines,
         "retime": cmd_retime, "similar": cmd_similar}[a.cmd](a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return e.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
