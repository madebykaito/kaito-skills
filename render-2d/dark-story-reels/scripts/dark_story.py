"""dark_story.py: a dark story reel (greyscale sketches, fast cuts, a narrator, word-by-word captions) from one story.json.

  PY dark_story.py new     STORY [--title "He ..."]   a new story folder with story.json + scenes.js to fill in
  PY dark_story.py check_script STORY            word count, length at 200 wpm, quotes, numbers, banned phrases
  PY dark_story.py draw    STORY [--only d03,d07]  route (a): Claude's SVG scenes -> drawings/ (headless browser, CPU)
  PY dark_story.py prompts STORY                 route (b): out/prompts.md, one full image prompt per drawing, for any
                                                 image tool the person already has; their files go in drawings/<id>.png
  PY dark_story.py prep    STORY                 greyscale (the accent colour kept where asked), focus points
  PY dark_story.py focus   STORY                 out/focus_check.jpg: the focus points on every drawing
  PY dark_story.py voice   STORY                 the free local narrator (Kokoro), quotes in a second voice, word times
  PY dark_story.py plan    STORY                 the cuts (2-3 framings per drawing, on word starts) + caption chunks
  PY dark_story.py music   STORY                 a quiet dark bed made in code: drone, pad, heartbeat, hits, effects
  PY dark_story.py render  STORY [--only 9x16|x] frames -> build/video_*.mp4 (silent)
  PY dark_story.py encode  STORY                 -> out/<slug>_9x16.mp4 and out/<slug>_x_7x8.mp4 (-14 LUFS, X cut < 10 MB)
  PY dark_story.py sheet   STORY                 contact sheets of both cuts and of the drawings
  PY dark_story.py check   STORY                 loudness, true peak, size, length, cuts and words per minute
  PY dark_story.py build   STORY                 prep -> focus -> voice -> plan -> music -> render -> encode -> sheet -> check

PY = the Python that setup.py printed (DARK_STORY_HOME/venv). Everything runs on the computer: no accounts, no keys.
"""
import difflib, glob, hashlib, json, math, os, random, re, shutil, subprocess, sys, time, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _common import SKILL, env, ffmpeg  # noqa: E402

try:                                  # emoji titles on a Windows console
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CAP_Y = 0.58                      # caption centre, share of the frame height (55-62 % reads best)
FPS, SR = 30, 48000
SIZES = {"9x16": (1080, 1920), "x": (1008, 1152)}
X_MAX_MB = 9.5
EXTS = (".png", ".jpg", ".jpeg", ".webp")

# route (b): the style block that goes into every image prompt, word for word
STYLE = ("Greyscale digital sketch illustration. Loose black ink linework with visible rough construction strokes. Flat grey "
         "fills in 3 to 4 tones, minimal cel shading, no gradients, no texture. Slightly ugly, exaggerated, expressive cartoon "
         "faces: bulging eyes with small pupils, heavy eye bags, sweat drops, clenched teeth, hatch-line blush marks. Dramatic "
         "close-up camera angle. Plain grey background. Vertical 9:16. No text, no letters, no watermark, {colour}.")
BANNED = ["little did he know", "but that's not all", "what happened next", "follow for part", "—", "–"]


# ---------------- story ----------------
def load(sd):
    st = json.load(open(os.path.join(sd, "story.json"), encoding="utf-8"))
    shots = []
    for li, line in enumerate(st["lines"]):
        segs = [s.strip() for s in line["say"].split("|")]
        if len(segs) != len(line["shots"]):
            sys.exit("line %d has %d '|' parts but %d shots" % (li + 1, len(segs), len(line["shots"])))
        for k, sh in enumerate(line["shots"]):
            shots.append(dict(sh, line=li, seg=k, text=segs[k]))
    return st, shots


def chars_for(st, item):
    names = item.get("chars")
    if names is None:                                   # every character the prompt names, longest name first
        text, names = item.get("draw", "").lower(), []
        for n in sorted(st.get("characters", {}), key=len, reverse=True):
            if n in text and not any(n in m for m in names):
                names.append(n)
    return [st["characters"][n] for n in names]


def has_accent(st, item):
    return item.get("accent", bool(st.get("accent")) and st["accent"] in item.get("draw", ""))


def prompt_for(st, item):
    colour = ("no colour except the %s, which is the only colour" % st["accent"]) if has_accent(st, item) else "no colour"
    parts = [STYLE.format(colour=colour)]
    cs = chars_for(st, item)
    if cs:
        parts.append("Characters: " + " / ".join(cs) + ".")
    parts.append("Shot: " + item.get("draw", ""))
    return " ".join(parts)


def drawing(sd, sid):
    for e in EXTS:
        p = os.path.join(sd, "drawings", sid + e)
        if os.path.exists(p):
            return p
    return None


def words_of(st):
    return re.sub(r"\s+", " ", " ".join(l["say"].replace("|", " ") for l in st["lines"])).strip().split()


# ---------------- new / check_script / draw / prompts ----------------
def cmd_new(sd, args):
    if os.path.exists(os.path.join(sd, "story.json")):
        sys.exit("%s already has a story.json" % sd)
    os.makedirs(os.path.join(sd, "drawings"), exist_ok=True)
    t = os.path.join(SKILL, "templates")
    st = json.load(open(os.path.join(t, "story.json"), encoding="utf-8"))
    st["slug"] = re.sub(r"[^a-z0-9]+", "_", os.path.basename(os.path.normpath(sd)).lower()).strip("_") or "story"
    if "--title" in args:
        st["title"] = args[args.index("--title") + 1]
    json.dump(st, open(os.path.join(sd, "story.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    shutil.copy(os.path.join(t, "scenes.js"), os.path.join(sd, "scenes.js"))
    print("new story in", sd, "(story.json + scenes.js; see SKILL.md for the rules)")


def cmd_check_script(sd, args):
    """The story rules that can be counted. Prints PASS / LOOK / FAIL lines."""
    st, shots = load(sd)
    text = " ".join(l["say"].replace("|", " ") for l in st["lines"])
    ws = words_of(st)
    rep = []

    def say(level, msg):
        rep.append("%-4s %s" % (level, msg))
    n = len(ws)
    say("PASS" if 210 <= n <= 260 else ("LOOK" if 180 <= n <= 280 else "FAIL"), "%d words = about %.0f s at 200 wpm (210-260 words)" % (n, n / 200 * 60))
    t = st.get("title", "")
    tw = len(re.findall(r"[A-Za-z']+", t))
    emoji = len([c for c in t if ord(c) > 0x2100])
    say("PASS" if t.startswith("He ") or t.startswith("She ") else "LOOK", "title starts 'He ...': %s" % t)
    say("PASS" if 4 <= tw <= 8 and emoji >= 1 else "FAIL", "title: %d words (4-8) + one emoji" % tw)
    first = re.split(r"(?<=[.!?])\s", re.sub(r"\s+", " ", st["lines"][0]["say"].replace("|", " ")).strip())[0]
    say("PASS" if re.match(r"(He|She) \w+", first) else "LOOK", "sentence 1 is the act itself: %s" % first)
    quotes = re.findall(r'"([^"]+)"', text)
    say("PASS" if 1 <= len(quotes) <= 3 else "LOOK", "%d quoted lines (1-3, short): %s" % (len(quotes), " / ".join(quotes)))
    long_q = [q for q in quotes if len(q.split()) > 6]
    if long_q:
        say("LOOK", "long quotes (keep them under 6 words): %s" % long_q)
    nums = re.findall(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|hundred|thousand|\d+)\b", text, re.I)
    say("PASS" if len(nums) >= 3 else "LOOK", "%d specific numbers (3+ make it concrete)" % len(nums))
    say("PASS" if re.search(r"\bwould\b", text) else "LOOK", "a 'He would...' habit")
    digits = re.findall(r"\d", text)
    if digits:
        say("FAIL", "digits in the script: write numbers as words (the voice reads '1986' badly)")
    for b in BANNED:
        if b in text.lower():
            say("FAIL", "banned phrase or long dash: %r" % b)
    if "?" in st["lines"][-1]["say"]:
        say("FAIL", "the last sentence is a question: end on the twist instead")
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text.replace('"', "")) if s.strip()]
    long_s = [s for s in sents if len(s.split()) > 18]
    if long_s:
        say("LOOK", "%d sentences over 18 words (6-15 reads best): %s" % (len(long_s), long_s[0][:80]))
    per = n / max(1, len(shots))
    say("PASS" if 3 <= per <= 6.5 else "LOOK", "%d drawings = one per %.1f words (3-6, so a new picture every 1-2 s)" % (len(shots), per))
    print("\n".join(rep))


def cmd_draw(sd, args):
    subprocess.run([sys.executable, os.path.join(HERE, "draw.py"), sd, *args, "--sheet"], check=True)


def cmd_prompts(sd, args):
    st, shots = load(sd)
    os.makedirs(os.path.join(sd, "out"), exist_ok=True)
    os.makedirs(os.path.join(sd, "drawings"), exist_ok=True)
    out = ["# Image prompts: %s" % st.get("title", st["slug"]), "",
           "Make one picture per prompt in any image tool you already have, portrait (9:16 or 2:3). Save each one into "
           "`drawings/` named by its id (`d01.png`, `d02.jpg`, ...). If your tool takes a reference image, give it your first "
           "good picture of each character every time, so they look the same in every shot.", "",
           "## Characters", ""]
    for k, v in st.get("characters", {}).items():
        out.append("- **%s**: %s" % (k, v))
    out += ["", "## Shots", ""]
    for s in shots:
        have = drawing(sd, s["id"])
        out += ["### %s%s" % (s["id"], "  (done)" if have else ""), "", "Words: \"%s\"" % s["text"], "", "```", prompt_for(st, s), "```", ""]
    p = os.path.join(sd, "out", "prompts.md")
    open(p, "w", encoding="utf-8").write("\n".join(out))
    miss = [s["id"] for s in shots if not drawing(sd, s["id"])]
    print("prompts:", p)
    print("%d of %d drawings are in drawings/%s" % (len(shots) - len(miss), len(shots), (": missing " + ", ".join(miss)) if miss else ""))


# ---------------- helpers ----------------
def bdir(sd, *p):
    d = os.path.join(sd, "build")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, *p)


def jload(path):
    return json.load(open(path, encoding="utf-8"))


def jsave(path, obj):
    json.dump(obj, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def read_wav(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()), w.getframerate()


def write_wav(path, x, sr):
    x = np.asarray(x, np.float32)
    x = x[:, None] if x.ndim == 1 else x
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


# ---------------- prep: greyscale + accent, focus points ----------------
def hue_deg(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(2), a.min(2)
    d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4))
    return h * 60, (mx - mn) / (mx + 1e-6)


def saliency(lum):
    """Where the drawing is busiest (faces: eyes, teeth, hair) -> up to two focus points, normalised (x, y)."""
    from PIL import Image, ImageFilter
    h, w = lum.shape
    sm = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).resize((256, int(256 * h / w)), Image.BILINEAR), np.float32) / 255
    e = np.zeros_like(sm)
    e[:, 1:] += np.abs(np.diff(sm, axis=1)); e[1:, :] += np.abs(np.diff(sm, axis=0))
    e += 0.15 * (sm < 0.18)
    e = np.asarray(Image.fromarray(np.uint8(255 * e / max(e.max(), 1e-6))).filter(ImageFilter.GaussianBlur(14)), np.float32)
    H, W = e.shape
    yy, xx = np.mgrid[0:H, 0:W]
    e *= ((xx > 0.1 * W) & (xx < 0.9 * W) & (yy > 0.08 * H) & (yy < 0.9 * H))
    pts = []
    for _ in range(2):
        k = int(e.argmax()); y, x = divmod(k, W)
        if pts and e[y, x] < 0.55 * pts[0][2]:
            break
        pts.append((x / W, y / H, e[y, x]))
        e *= ((xx - x) ** 2 + (yy - y) ** 2 > (0.28 * W) ** 2)
    return [[round(p[0], 3), round(p[1], 3)] for p in pts]


def cmd_prep(sd, args):
    from PIL import Image, ImageFilter
    st, shots = load(sd)
    os.makedirs(bdir(sd, "img"), exist_ok=True)
    miss = [s["id"] for s in shots if not drawing(sd, s["id"])]
    if miss:
        sys.exit("drawings missing in drawings/: " + ", ".join(miss) + "  (route a: draw; route b: prompts, then save the pictures there)")
    ah = st.get("accent_hue", 120)
    focus = {}
    for s in shots:
        a = np.asarray(Image.open(drawing(sd, s["id"])).convert("RGB"), np.float32) / 255
        lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
        lo, hi = np.percentile(lum, 0.3), np.percentile(lum, 99.7)
        if hi - lo < 0.9:                                   # stretch washed-out drawings a little
            k = min(1.25, 0.95 / max(hi - lo, 1e-3)); lum = np.clip((lum - lo) * k + lo * 0.6, 0, 1); a = np.clip((a - lo) * k + lo * 0.6, 0, 1)
        out = np.repeat(lum[..., None], 3, 2)
        if has_accent(st, s):                               # keep the accent colour, nothing else
            h, sat = hue_deg(a)
            dh = np.abs(((h - ah) + 180) % 360 - 180)
            m = np.clip((sat - 0.22) / 0.2, 0, 1) * np.clip((55 - dh) / 20, 0, 1) * (a.max(2) > 0.2)
            m = np.asarray(Image.fromarray(np.uint8(m * 255)).filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
            boosted = np.clip(lum[..., None] + (a - lum[..., None]) * 1.25, 0, 1)
            out = out * (1 - m) + boosted * m
        Image.fromarray(np.uint8(np.clip(out, 0, 1) * 255)).save(bdir(sd, "img", s["id"] + ".png"))
        focus[s["id"]] = s.get("focus") or saliency(lum)
    jsave(bdir(sd, "focus.json"), focus)
    print("prepped %d drawings" % len(shots))


# ---------------- voice: Kokoro, free and local ----------------
_kok = None


def kokoro(text, voice, speed):
    """One phrase -> (float32 audio, sample rate). voice = a Kokoro voice, or a blend "a+b" / "a:0.7+b:0.3"."""
    global _kok
    from kokoro_onnx import Kokoro
    if _kok is None:
        e = env()
        _kok = Kokoro(e["kokoro_model"], e["kokoro_voices"])
    style = voice
    if "+" in voice or ":" in voice:
        parts = [(p.split(":")[0], float(p.split(":")[1]) if ":" in p else 1.0) for p in voice.split("+")]
        tot = sum(w for _, w in parts)
        style = sum(_kok.get_voice_style(n) * (w / tot) for n, w in parts)
    a, sr = _kok.create(text, voice=style, speed=max(0.5, min(2.0, speed)), lang="en-us")
    return np.asarray(a, np.float32), sr


def trim(a, sr, thr=0.01, keep=0.02):
    loud = np.where(np.abs(a) > thr)[0]
    if not len(loud):
        return a
    return a[max(0, loud[0] - int(keep * sr)): min(len(a), loud[-1] + int(keep * sr * 2))]


def squeeze(a, sr, max_pause, thr=0.01):
    """Shorten every pause inside a phrase to max_pause (the voice can hold a full stop for most of a second)."""
    win = int(0.02 * sr); n = len(a) // win
    if n < 3:
        return a
    loud = np.array([np.abs(a[i * win:(i + 1) * win]).max() > thr for i in range(n)])
    keep, i = [], 0
    while i < n:
        if not loud[i]:
            j = i
            while j < n and not loud[j]:
                j += 1
            k = int(max_pause * sr / win)
            if 0 < i and j < n and j - i > k:
                keep += [a[i * win:(i + k // 2) * win], a[(j - (k - k // 2)) * win:j * win]]
            else:
                keep.append(a[i * win:j * win])
            i = j
        else:
            keep.append(a[i * win:(i + 1) * win]); i += 1
    keep.append(a[n * win:])
    return np.concatenate(keep)


def speak(st, factor):
    """The whole script: each line in one go, quoted words in the quote voice, short gaps between lines."""
    v = st.get("voice", {})
    narr, quote = v.get("narrator", "am_liam+am_puck"), v.get("quote", "am_puck:0.7+am_liam:0.3")
    sp, qsp, gap, mp = v.get("speed", 1.0) * factor, v.get("quote_speed", 0.92) * factor, v.get("gap", 0.14), v.get("max_pause", 0.3)
    out, sr = [], 24000
    for line in st["lines"]:
        text = re.sub(r"\s+", " ", line["say"].replace("|", " ")).strip()
        parts = [p for p in re.split(r'("[^"]+")', text) if p.strip()]
        for k, p in enumerate(parts):
            q = p.strip().startswith('"')
            a, sr = kokoro(p.strip().strip('"').strip(), quote if q else narr, qsp if q else sp)
            a = squeeze(trim(a, sr), sr, mp)
            out.append(a)
            if k + 1 < len(parts):
                out.append(np.zeros(int(0.08 * sr), np.float32))
        out.append(np.zeros(int(gap * sr), np.float32))
    return np.concatenate(out[:-1]), sr


def cmd_voice(sd, args):
    st, shots = load(sd)
    v = st.get("voice", {})
    ws = words_of(st)
    target = v.get("target_wpm", 200)
    key = hashlib.sha1(json.dumps([[l["say"] for l in st["lines"]], v], sort_keys=True).encode()).hexdigest()[:12]
    tp = bdir(sd, "timing.json")
    if "--redo" not in args and os.path.exists(tp) and jload(tp).get("key") == key and os.path.exists(bdir(sd, "vo.wav")):
        print("voice is up to date (the lines and voice settings didn't change; --redo to record again)")
        return
    factor, t0 = 1.0, time.time()
    for attempt in range(3):                                # Kokoro is free and local: re-read until the pace is right
        y, sr = speak(st, factor)
        wpm = len(ws) / (len(y) / sr) * 60
        print("voice take %d: %.1f s, %.0f wpm (speed x%.3f)" % (attempt + 1, len(y) / sr, wpm, factor), flush=True)
        if not target or abs(wpm - target) / target < 0.03:
            break
        factor *= max(0.85, min(1.2, target / wpm))
    raw = bdir(sd, "vo_24k.wav"); write_wav(raw, y * 0.95 / max(1e-6, np.abs(y).max()), sr)
    vo = bdir(sd, "vo.wav")
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-af", "aresample=%d,adelay=50" % SR, "-ac", "1", vo], check=True)
    y, _ = read_wav(vo); y = y[:, 0]
    # word times: faster-whisper, matched back to the script's own words
    from faster_whisper import WhisperModel
    wm = env().get("whisper", "base.en")
    model = WhisperModel(wm if os.path.exists(os.path.join(wm, "model.bin")) else "base.en", device="cpu", compute_type="int8")
    x16 = np.interp(np.arange(int(len(y) * 16000 / SR)) * SR / 16000, np.arange(len(y)), y).astype(np.float32)
    sw = []
    for si, s in enumerate(shots):
        for w in s["text"].split():
            sw.append({"w": w, "shot": si, "line": s["line"]})
    text = " ".join(w["w"] for w in sw)
    best, best_n, blocks = None, -1, []
    for prompt in (text[-800:], None):
        segs, _ = model.transcribe(x16, language="en", word_timestamps=True, beam_size=5, initial_prompt=prompt)
        heard = [(q.word.strip(), q.start, q.end) for sg in segs for q in sg.words]
        sm = difflib.SequenceMatcher(a=[norm(w["w"]) for w in sw], b=[norm(h[0]) for h in heard], autojunk=False)
        got = sum(b.size for b in sm.get_matching_blocks())
        if got > best_n:
            best, best_n, blocks = heard, got, sm.get_matching_blocks()
    times = [None] * len(sw)
    for b in blocks:
        for k in range(b.size):
            times[b.a + k] = (best[b.b + k][1], best[b.b + k][2])
    end = len(y) / SR
    i = 0
    while i < len(sw):                                      # unmatched words share the gap between their neighbours by length
        if times[i] is None:
            j = i
            while j < len(sw) and times[j] is None:
                j += 1
            t0_ = times[i - 1][1] if i > 0 else 0.05
            t1_ = times[j][0] if j < len(sw) else min(end, t0_ + 0.3 * (j - i))
            ks = [len(w["w"]) + 2 for w in sw[i:j]]; tot, tt = sum(ks), t0_
            for m, kk in zip(range(i, j), ks):
                d = (t1_ - t0_) * kk / tot; times[m] = (tt, tt + d); tt += d
            i = j
        else:
            i += 1
    last = 0.0
    for w, (s, e) in zip(sw, times):
        s = max(s, last); w["s"], w["e"] = round(s, 3), round(min(max(e, s + 0.05), end), 3); last = s + 0.02
    jsave(tp, {"words": sw, "end": round(end, 3), "matched": best_n, "of": len(sw), "key": key})
    print("voice: %.1f s, %d words, %.0f wpm; timed %d words (%d heard and matched) in %.0f s" % (
        end, len(sw), len(sw) / (end - 0.05) * 60, len(sw), best_n, time.time() - t0))


# ---------------- plan: cuts + caption chunks ----------------
LEAD = 0.04                       # pictures and captions change this long before the word starts, on the same frame
WEAK = set("a an the of to in into onto on at by for from with about over under and but or so as than his her its their our your my".split())


def cap_text(w):
    return re.sub(r"[.,;:]+(?=\"?$)", "", w.replace("“", '"').replace("”", '"'))


def chunks_of(words):
    """Caption chunks of 1-3 words, cheapest cut per phrase: 2 words best, never end on a weak word (the, his, was...),
    a lone short word or 3 long ones cost extra. Phrases end at punctuation and where the drawing changes."""
    phrases, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or re.search(r"[.,!?;:]\"?$", w["w"]) or nxt["shot"] != w["shot"]:
            phrases.append(cur); cur = []

    def cost(ix):
        ws = [cap_text(words[j]["w"]) for j in ix]
        n, chars = len(ws), len(" ".join(ws))
        c = {1: 0.6 if len(ws[0]) >= 6 else 1.6, 2: 0.0, 3: 0.9}[n] + max(0, chars - 15) * 0.8
        if norm(ws[-1]) in WEAK:
            c += 3.0
        return c
    out = []
    for ph in phrases:
        best = [0.0] + [1e9] * len(ph); back = [0] * (len(ph) + 1)
        for j in range(1, len(ph) + 1):
            for k in (1, 2, 3):
                if j - k >= 0 and best[j - k] + cost(ph[j - k:j]) < best[j]:
                    best[j], back[j] = best[j - k] + cost(ph[j - k:j]), j - k
        cuts, j = [], len(ph)
        while j > 0:
            cuts.append(ph[back[j]:j]); j = back[j]
        out += cuts[::-1]
    res = []
    for k, c in enumerate(out):
        s = max(0.0, words[c[0]]["s"] - LEAD)
        e = words[out[k + 1][0]]["s"] - LEAD if k + 1 < len(out) else words[c[-1]]["e"] + 0.35
        if e - words[c[-1]]["e"] > 0.7:
            e = words[c[-1]]["e"] + 0.35
        res.append({"text": " ".join(cap_text(words[j]["w"]) for j in c), "s": round(s, 3), "e": round(e, 3)})
    return res


FRAMINGS = {"wide": (1.0, 1.08), "mid": (1.35, 1.43), "close": (1.75, 1.86)}
PATTERNS = {1: [["wide"]], 2: [["wide", "close"], ["close", "wide"], ["mid", "close"]],
            3: [["wide", "mid", "close"], ["close", "wide", "mid"], ["wide", "close", "mid"]],
            4: [["wide", "close", "mid", "close"], ["close", "wide", "close", "mid"]]}


def cmd_plan(sd, args):
    st, shots = load(sd)
    tm, focus = jload(bdir(sd, "timing.json")), jload(bdir(sd, "focus.json"))
    words = tm["words"]
    total = round(words[-1]["e"] + st.get("tail", 0.5), 3)           # hold the last picture half a second, no outro
    cut_len = st.get("cut_seconds", 0.75)
    starts = []
    for si in range(len(shots)):
        ws = [w for w in words if w["shot"] == si]
        starts.append(0.0 if si == 0 else ws[0]["s"] - LEAD)
    caps, cuts = chunks_of(words), []
    for si, s in enumerate(shots):
        rng = random.Random("%s-%s" % (st.get("seed", 3), s["id"]))      # one per shot: fixing a shot never reshuffles the others
        t0, t1 = starts[si], (starts[si + 1] if si + 1 < len(shots) else total)
        n = len(s["pattern"]) if s.get("pattern") else max(1, min(4, int(round((t1 - t0) / cut_len))))
        ws = [w["s"] - LEAD for w in words if w["shot"] == si][1:]
        cs = [c["s"] for c in caps if t0 < c["s"] < t1]               # cut where the caption changes when one fits
        bounds = [t0]
        for k in range(1, n):
            want = t0 + k * (t1 - t0) / n
            ok = [t for t in cs if t >= bounds[-1] + 0.42 and t <= t1 - 0.42 and abs(t - want) < 0.3] or                  [t for t in ws if t >= bounds[-1] + 0.42 and t <= t1 - 0.42]
            if ok:
                bounds.append(min(ok, key=lambda t: abs(t - want)))
        bounds.append(t1)
        pat = list(rng.choice(PATTERNS[len(bounds) - 1]))
        if s.get("pattern"):
            pat = (list(s["pattern"]) + pat)[:len(bounds) - 1]
        if si + 1 == len(shots):
            pat[-1] = "close"                                 # the last picture ends tight
        f = focus[s["id"]]
        for k, kind in enumerate(pat):
            z0, z1 = FRAMINGS[kind]
            p = f[0] if kind == "close" or len(f) < 2 else (f[1] if kind == "mid" else f[0])
            if kind == "wide":
                c = [0.5 + (f[0][0] - 0.5) * 0.5, 0.5 + (f[0][1] - 0.5) * 0.5]
            else:
                c = list(p)
            drift = [rng.uniform(-0.03, 0.03), rng.uniform(-0.02, 0.02)]
            if rng.random() < 0.3 and kind != "close":       # some cuts pan instead of pushing in
                z0 = z1 = (z0 + z1) / 2 + 0.06; drift = [rng.choice([-1, 1]) * 0.07, 0]
            cuts.append({"shot": s["id"], "t0": round(bounds[k], 3), "t1": round(bounds[k + 1], 3), "kind": kind,
                         "z": [z0, z1], "c0": [c[0] - drift[0] / 2, c[1] - drift[1] / 2], "c1": [c[0] + drift[0] / 2, c[1] + drift[1] / 2],
                         "drips": rng.random() < st.get("drip_share", 0.6), "seed": rng.randrange(1 << 30),
                         "keep": f[0] if kind != "close" else None})
    line_starts = [next(w["s"] for w in words if w["line"] == li) for li in range(len(st["lines"]))]
    plan = {"slug": st["slug"], "total": total, "fps": FPS, "font": st.get("caption_font", "sans"), "cuts": cuts, "captions": caps, "line_starts": line_starts,
            "voice_end": words[-1]["e"]}
    jsave(bdir(sd, "plan.json"), plan)
    print("%d drawings -> %d cuts over %.1f s = %.0f cuts/min, %d caption chunks" % (len(shots), len(cuts), total, len(cuts) / total * 60, len(plan["captions"])))


# ---------------- music: a quiet dark bed, made here ----------------
NOTES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def fft_band(x, lo, hi, sr=SR):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi:
        g *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, len(x)).astype(np.float32)


def _sfx_taps(rng):                                       # three knocks on glass
    out = np.zeros(int(0.75 * SR), np.float32)
    for k in range(3):
        t = np.arange(int(0.16 * SR)) / SR
        tap = (np.sin(2 * np.pi * 2300 * t) + 0.6 * np.sin(2 * np.pi * 3420 * t) + 0.35 * np.sin(2 * np.pi * 5150 * t)) * np.exp(-t * 48)
        tap += fft_band(rng.standard_normal(len(t)).astype(np.float32), 1200, 7000) * np.exp(-t * 260) * 0.8
        i0 = int(k * 0.24 * SR); out[i0:i0 + len(t)] += tap * (1 - 0.15 * k)
    return out


def _sfx_scrape(rng):                                     # nails dragged down glass
    t = np.arange(int(1.3 * SR)) / SR
    x = fft_band(rng.standard_normal(len(t)).astype(np.float32), 900, 3800) * (0.55 + 0.45 * np.sin(2 * np.pi * 21 * t + 3 * np.sin(2 * np.pi * 2 * t)))
    x += 0.25 * np.sin(2 * np.pi * (1900 - 380 * t) * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t))
    return x * np.sin(np.pi * t / t[-1]) ** 0.6


def _sfx_whoosh(rng):
    t = np.arange(int(0.65 * SR)) / SR
    return fft_band(rng.standard_normal(len(t)).astype(np.float32), 180, 2400) * np.sin(np.pi * t / t[-1]) ** 2


def _sfx_thud(rng):
    t = np.arange(int(0.6 * SR)) / SR
    return np.sin(2 * np.pi * (72 - 30 * t) * t) * np.exp(-t * 9) + fft_band(rng.standard_normal(len(t)).astype(np.float32), 60, 700) * np.exp(-t * 28) * 0.6


SFX = {"taps": _sfx_taps, "scrape": _sfx_scrape, "whoosh": _sfx_whoosh, "thud": _sfx_thud}


def cmd_music(sd, args):
    st, _ = load(sd)
    plan = jload(bdir(sd, "plan.json"))
    m = st.get("music", {})
    rng = np.random.default_rng(m.get("seed", 7))
    total = plan["total"]; n = int(total * SR); t = np.arange(n) / SR
    root = 440 * 2 ** ((NOTES[m.get("key", "D")] - 9) / 12 - 3)          # octave 2
    L, R = np.zeros(n, np.float32), np.zeros(n, np.float32)
    # drone: root + fifth, a few harmonics, slowly breathing
    for mul, amp in ((1, 1.0), (1.5, 0.45), (2, 0.3)):
        for det, side in ((-0.12, 0), (0.12, 1)):
            ph = rng.uniform(0, 6.28)
            w = sum(np.sin(2 * np.pi * root * mul * h * t + ph + det * t) / h ** 1.6 for h in (1, 2, 3, 4))
            (L if side == 0 else R)[:] += (amp * w * (0.75 + 0.25 * np.sin(2 * np.pi * t / 9.0 + ph))).astype(np.float32)
    # pad: i - VI - iv - V in minor, 8 s each, soft sines an octave up
    prog = [(0, 3, 7), (-4, 0, 3), (5, 8, 12), (7, 11, 14)]
    seg = 8.0
    for k in range(int(total // seg) + 1):
        env = np.clip(np.minimum((t - k * seg + 1.5) / 3.0, (k * seg + seg + 1.5 - t) / 3.0), 0, 1) ** 2
        for semi in prog[k % 4]:
            f = root * 2 * 2 ** (semi / 12)
            L += (0.16 * env * np.sin(2 * np.pi * f * 0.998 * t)).astype(np.float32)
            R += (0.16 * env * np.sin(2 * np.pi * f * 1.002 * t + 1.0)).astype(np.float32)
    # eerie high tone with vibrato, fading in and out
    hi_env = np.clip(np.sin(2 * np.pi * t / 23.0 - 1.2), 0, 1) ** 3
    hi = 0.05 * hi_env * np.sin(2 * np.pi * root * 8 * t + 4 * np.sin(2 * np.pi * 5.2 * t) / 5.2)
    L += hi.astype(np.float32); R += (hi * 0.8).astype(np.float32)
    bed = fft_band(L, 40, 1800), fft_band(R, 40, 1800)
    # heartbeat pulse in the second half, rising
    ls = plan["line_starts"]
    p0 = ls[min(len(ls) - 1, m.get("pulse_from_line", len(ls) // 2) - 1)]
    pulse = np.zeros(n, np.float32)
    bpm, tt = 66.0, p0
    while tt < plan["voice_end"]:
        for off, a in ((0, 1.0), (0.24, 0.6)):
            i0 = int((tt + off) * SR); k = np.arange(min(int(0.35 * SR), n - i0)) / SR
            if i0 < n:
                pulse[i0:i0 + len(k)] += a * (np.sin(2 * np.pi * (78 - 30 * k) * k) + 0.4 * np.sin(2 * np.pi * (156 - 60 * k) * k)) * np.exp(-k * 14)
        tt += 60 / bpm; bpm = min(84, bpm + 0.35)
    ramp = np.clip((t - p0) / max(1.0, plan["voice_end"] - p0), 0, 1)
    pulse *= 0.55 + 0.45 * ramp
    # low hits on the turns
    hits = np.zeros(n, np.float32)
    for li in m.get("hits", []):
        if 1 <= li <= len(ls):
            i0 = int(max(0, ls[li - 1] - 0.03) * SR); k = np.arange(min(int(2.6 * SR), n - i0)) / SR
            boom = (np.sin(2 * np.pi * (42 + 60 * np.exp(-k * 5)) * k) + 0.5 * np.sin(2 * np.pi * (84 + 120 * np.exp(-k * 5)) * k)) * np.exp(-k * 1.9)
            noise = fft_band(rng.standard_normal(len(k)).astype(np.float32), 80, 1400) * np.exp(-k * 6) * 0.6
            hits[i0:i0 + len(k)] += (boom + noise).astype(np.float32)
    # sound effects on words ("sfx": [{"word": "taps,", "type": "taps"}, ...]): their own stem, mixed in mix_audio
    sfx = np.zeros(n, np.float32)
    words = jload(bdir(sd, "timing.json"))["words"]
    for fx in m.get("sfx", []):
        w = next((w for w in words if norm(w["w"]) == norm(fx["word"])), None)
        if not w or fx.get("type") not in SFX:
            print("sfx skipped: %s (no such word in the script, or type not one of %s)" % (fx, ", ".join(SFX)))
            continue
        snd = SFX[fx["type"]](rng); i0 = int(max(0, w["s"] + fx.get("offset", 0)) * SR)
        sfx[i0:i0 + len(snd)] += snd[:max(0, n - i0)]
    write_wav(bdir(sd, "sfx.wav"), sfx * 0.5 / max(np.abs(sfx).max(), 1e-6), SR)
    # a breath at the end, after the last word
    breath = np.zeros(n, np.float32)
    be = plan["voice_end"] + 0.25
    for k, (dur, lo, hi_f, a) in enumerate(((0.9, 500, 2600, 0.9), (1.05, 300, 1800, 0.75))):
        i0 = int((be + k * 0.95) * SR); ln = min(int(dur * SR), n - i0)
        if ln > 0:
            kk = np.arange(ln) / ln
            breath[i0:i0 + ln] += a * fft_band(rng.standard_normal(ln).astype(np.float32), lo, hi_f) * np.sin(np.pi * kk) ** 2
    # mix, a little room, fade the bed out under the last line
    fade = np.clip((plan["voice_end"] + 0.1 - t) / 2.5, 0, 1) ** 1.5
    out = np.stack([bed[0] / max(np.abs(bed[0]).max(), 1e-6) * 0.5 * fade + pulse * 0.42,
                    bed[1] / max(np.abs(bed[1]).max(), 1e-6) * 0.5 * fade + pulse * 0.42], 1)
    ir_n = int(2.2 * SR); ir = rng.standard_normal((ir_n, 2)).astype(np.float32) * np.exp(-np.arange(ir_n) / SR * 3.2)[:, None]
    ir[:, 0] = fft_band(ir[:, 0], 0, 5000); ir[:, 1] = fft_band(ir[:, 1], 0, 5000)
    size = 1 << int(np.ceil(np.log2(n + ir_n)))
    wet = np.stack([np.fft.irfft(np.fft.rfft(out[:, c], size) * np.fft.rfft(ir[:, c], size), size)[:n] for c in (0, 1)], 1)
    wet *= np.abs(out).max() / max(np.abs(wet).max(), 1e-6)
    mix = out * 0.8 + wet * 0.35
    mix *= 0.5 / np.abs(mix).max()
    write_wav(bdir(sd, "music.wav"), mix, SR)
    # the hits get a tail of the same room; hits and breath are mixed against the voice on their own (mix_audio)
    hw = np.fft.irfft(np.fft.rfft(hits, size) * np.fft.rfft(ir[:, 0], size), size)[:n]
    hits = hits + 0.25 * hw * np.abs(hits).max() / max(np.abs(hw).max(), 1e-6)
    write_wav(bdir(sd, "hits.wav"), hits * 0.5 / max(np.abs(hits).max(), 1e-6), SR)
    if m.get("outro_breath"):                               # off by default: the reference has no outro
        write_wav(bdir(sd, "breath.wav"), breath * 0.5 / max(np.abs(breath).max(), 1e-6), SR)
    elif os.path.exists(bdir(sd, "breath.wav")):
        os.remove(bdir(sd, "breath.wav"))
    print("music bed %.1f s, %d hits%s" % (total, len(m.get("hits", [])), ", a breath at %.1f s" % be if m.get("outro_breath") else ""))


def mix_audio(sd, st):
    plan = jload(bdir(sd, "plan.json"))
    vo, _ = read_wav(bdir(sd, "vo.wav")); mu, _ = read_wav(bdir(sd, "music.wav"))
    n = int(plan["total"] * SR)
    v = np.zeros(n, np.float32); v[:min(n, len(vo))] = vo[:n, 0]
    mu = np.pad(mu, ((0, max(0, n - len(mu))), (0, 0)))[:n]
    rms = lambda x: float(np.sqrt(np.mean(x ** 2) + 1e-12))
    voiced = v[np.abs(v) > 0.02]
    gain = 10 ** ((20 * np.log10(rms(voiced)) - st.get("music", {}).get("under_db", 19) - 20 * np.log10(rms(mu[:, 0]) + 1e-9)) / 20)
    mix = mu * gain + v[:, None]
    m = st.get("music", {})
    for name, mode, db in (("hits.wav", "peak", m.get("hits_db", -8)), ("sfx.wav", "peak", m.get("sfx_db", -9)), ("breath.wav", "rms", m.get("breath_db", -9))):
        if os.path.exists(bdir(sd, name)):                  # hits: peak vs the voice's peak; breath: loudness vs the voice's
            fx, _ = read_wav(bdir(sd, name)); fx = np.pad(fx[:n, 0], (0, max(0, n - len(fx))))
            ref, cur = (np.abs(v).max(), np.abs(fx).max()) if mode == "peak" else (rms(voiced), rms(fx[np.abs(fx) > 0.1 * np.abs(fx).max()]))
            mix += (fx * ref * 10 ** (db / 20) / max(cur, 1e-9))[:, None]
    write_wav(bdir(sd, "mix.wav"), mix * (0.9 / max(1e-6, np.abs(mix).max())), SR)
    return bdir(sd, "mix.wav")


# ---------------- render ----------------
def caption_tile(text, W, font="sans"):
    """White words with a soft black drop shadow (no outline), like the reference."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    k = W / 1080
    path = env().get("fonts", {}).get(font, font)
    size, sw = int(round((100 if font == "serif" else 92) * k)), 0
    while True:
        f = ImageFont.truetype(path, size)
        try:                                                # variable fonts: Open Sans Bold 700, EB Garamond SemiBold 600
            f.set_variation_by_axes([(600 if font == "serif" else 700) if "eight" in str(ax.get("name", "")) else ax.get("default", 100)
                                     for ax in f.get_variation_axes()])
        except Exception:
            pass
        if f.getlength(text) <= 0.86 * W or size < 50 * k:
            break
        size -= 4
    pad = int(36 * k)
    x0, y0, x1, y1 = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=f, stroke_width=sw)
    tw, th = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    txt = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(txt).text((pad - x0, pad - y0), text, font=f, fill=(255, 255, 255, 255))
    a = txt.getchannel("A")
    wide = Image.new("L", (tw, th), 0); wide.paste(a, (0, int(5 * k)))
    wide = wide.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(10 * k))
    near = Image.new("L", (tw, th), 0); near.paste(a, (0, int(2 * k)))
    near = near.filter(ImageFilter.GaussianBlur(3 * k))
    from PIL import ImageChops
    sh = ImageChops.lighter(wide.point(lambda q: min(255, int(q * 1.6))), near.point(lambda q: int(q * 0.8)))
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); tile.putalpha(sh)
    tile.alpha_composite(txt)
    return tile


def drips_tile(W, H, seed):
    """The grey goo dripping from the top edge: a dark grey band with 2-5 drips, black outline, a light streak in each."""
    from PIL import Image, ImageDraw, ImageFilter
    rng = random.Random(seed)
    S = 2
    w, h = W * S, int(H * 0.24) * S
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    base = rng.uniform(0.008, 0.024) * H * S
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    pts = [(0, -5)] + [(x, base + 0.006 * H * S * (math.sin(x / (W * S) * 9 + ph[0]) + 0.6 * math.sin(x / (W * S) * 23 + ph[1])))
                       for x in range(0, w + 8 * S, 8 * S)] + [(w, -5)]
    d.polygon(pts, fill=255)
    hl = Image.new("L", (w, h), 0); dh = ImageDraw.Draw(hl)
    for _ in range(rng.randint(2, 4)):                      # short stubs along the band
        x, r = rng.uniform(0, w), rng.uniform(0.018, 0.03) * W * S
        ln = max(base + rng.uniform(0.012, 0.03) * H * S, 2.2 * r)
        d.ellipse([x - r, ln - 2 * r, x + r, ln], fill=255); d.rectangle([x - r, 0, x + r, ln - r], fill=255)
    nd = rng.randint(2, 4)
    xs = [(k + rng.uniform(0.15, 0.85)) / nd for k in range(nd)]
    for x in xs:
        x *= w
        dw = rng.uniform(0.04, 0.07) * W * S
        ln = rng.uniform(0.045, 0.15) * H * S
        neck, wob = rng.uniform(0.1, 0.3), rng.uniform(0, 6.28)
        ys = np.linspace(0, ln, 24)
        hw = [dw / 2 * (1 - neck * math.sin(math.pi * y / ln) + 0.08 * math.sin(y / ln * 7 + wob)) for y in ys]
        dx = [0.012 * W * S * math.sin(y / ln * 3 + wob) for y in ys]
        d.polygon([(x + o - q, y) for y, q, o in zip(ys, hw, dx)] + [(x + o + q, y) for y, q, o in zip(ys[::-1], hw[::-1], dx[::-1])], fill=255)
        r = dw * rng.uniform(0.55, 0.68); bx = x + dx[-1]
        d.ellipse([bx - r, ln - 1.4 * r, bx + r, ln + 0.6 * r], fill=255)
        dh.line([(x - dw * 0.2 + dx[6], ln * 0.22), (x - dw * 0.2 + dx[16], ln * 0.66)], fill=255, width=int(3 * S))
    m = m.filter(ImageFilter.GaussianBlur(2.5 * S)).point(lambda q: 255 if q > 120 else 0)
    ring = m.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda q: 255 if q > 18 else 0)
    grey = rng.randint(78, 104)
    tile = Image.new("RGBA", (w, h), (12, 12, 12, 0))
    tile.putalpha(ring)
    body = Image.new("RGBA", (w, h), (grey, grey, grey, 255)); body.putalpha(m)
    tile.alpha_composite(body)
    shine = Image.new("RGBA", (w, h), (grey + 55,) * 3 + (255,))
    from PIL import ImageChops
    shine.putalpha(ImageChops.multiply(hl.filter(ImageFilter.GaussianBlur(1.2 * S)), m.filter(ImageFilter.MinFilter(9))))
    tile.alpha_composite(shine)
    return tile.resize((W, h // S), Image.LANCZOS)


_W = {}


def _init(sd, key):
    from PIL import Image
    plan = jload(bdir(sd, "plan.json"))
    W, H = SIZES[key]
    _W.update(sd=sd, key=key, plan=plan, W=W, H=H, img={}, cap={}, drip={}, starts=[c["t0"] for c in plan["cuts"]],
              cstarts=[c["s"] for c in plan["captions"]])


def _img(sid):
    from PIL import Image
    if sid not in _W["img"]:
        if len(_W["img"]) > 3:
            _W["img"].pop(next(iter(_W["img"])))
        _W["img"][sid] = Image.open(bdir(_W["sd"], "img", sid + ".png")).convert("RGB")
    return _W["img"][sid]


def rect_for(iw, ih, aspect, zoom, c, keep=None):
    bw, bh = (ih * aspect, ih) if iw / ih > aspect else (iw, iw / aspect)
    w, h = bw / zoom, bh / zoom
    x0, y0 = c[0] * iw - w / 2, c[1] * ih - h / 2
    if keep:                                                # the main face stays inside (the 7:8 frame is short)
        kx, ky = keep[0] * iw, keep[1] * ih
        y0 = min(y0, ky - 0.14 * h); y0 = max(y0, ky - 0.86 * h)
        x0 = min(x0, kx - 0.12 * w); x0 = max(x0, kx - 0.88 * w)
    x0 = min(max(x0, 0), iw - w); y0 = min(max(y0, 0), ih - h)
    return (x0, y0, x0 + w, y0 + h)


def _frame(fi):
    import bisect
    from PIL import Image
    W, H, plan = _W["W"], _W["H"], _W["plan"]
    t = fi / FPS
    ci = max(0, bisect.bisect_right(_W["starts"], t) - 1)
    c = plan["cuts"][ci]
    u = min(1.0, max(0.0, (t - c["t0"]) / max(1e-3, c["t1"] - c["t0"])))
    u = u * u * (3 - 2 * u) * 0.35 + u * 0.65                     # mostly steady drift, softened ends
    z = c["z"][0] + (c["z"][1] - c["z"][0]) * u
    cc = [c["c0"][0] + (c["c1"][0] - c["c0"][0]) * u, c["c0"][1] + (c["c1"][1] - c["c0"][1]) * u]
    src = _img(c["shot"])
    im = src.resize((W, H), Image.LANCZOS, box=rect_for(src.width, src.height, W / H, z, cc, c.get("keep"))).convert("RGBA")
    if c["drips"]:
        if ci not in _W["drip"]:
            _W["drip"] = {ci: drips_tile(W, H, c["seed"])}
        im.alpha_composite(_W["drip"][ci])
    k = bisect.bisect_right(_W["cstarts"], t) - 1
    if k >= 0 and t < plan["captions"][k]["e"]:
        cap = _W["cap"].get(k)
        if cap is None:
            cap = _W["cap"][k] = caption_tile(plan["captions"][k]["text"], W, plan.get("font", "sans"))
        cy = int(H * CAP_Y)
        im.alpha_composite(cap, (int(W / 2 - cap.width / 2), int(cy - cap.height / 2)))
    return im.convert("RGB").tobytes()


def cmd_render(sd, args):
    import multiprocessing as mp
    plan = jload(bdir(sd, "plan.json"))
    only = args[args.index("--only") + 1] if "--only" in args else None
    nfr = int(round(plan["total"] * FPS))
    for key in SIZES:
        if only and key != only:
            continue
        W, H = SIZES[key]
        out = bdir(sd, "video_%s.mp4" % key)
        t0 = time.time()
        p = subprocess.Popen([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
        with mp.Pool(int(os.environ.get("DARK_STORY_WORKERS", 6)), initializer=_init, initargs=(sd, key)) as pool:
            for k, buf in enumerate(pool.imap(_frame, range(nfr), chunksize=6)):
                p.stdin.write(buf)
                if k % 300 == 0:
                    print("  %s frame %d/%d" % (key, k, nfr), flush=True)
        p.stdin.close(); p.wait()
        print("rendered %s: %d frames in %.0f s" % (key, nfr, time.time() - t0), flush=True)


# ---------------- encode ----------------
def loudnorm_chain(wav, target):
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", wav, "-af", "loudnorm=I=%g:TP=-1.5:LRA=11:print_format=json" % target, "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S).group(0))
    return ("loudnorm=I=%g:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:"
            "measured_thresh={input_thresh}:offset={target_offset}:linear=true,lowpass=f=15500,aresample=192000,"
            "alimiter=limit=0.8:attack=1:release=60:level=false,aresample=48000" % target).format(**m)


def cmd_encode(sd, args):
    st, _ = load(sd)
    plan = jload(bdir(sd, "plan.json"))
    os.makedirs(os.path.join(sd, "out"), exist_ok=True)
    wav = mix_audio(sd, st)
    af = loudnorm_chain(wav, st.get("lufs", -14))
    slug, total, ff = plan["slug"], plan["total"], ffmpeg()
    master = os.path.join(sd, "out", slug + "_9x16.mp4")
    subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-i", bdir(sd, "video_9x16.mp4"), "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", "%.3f" % total, "-movflags", "+faststart", master], check=True)
    xcut, abr, log = os.path.join(sd, "out", slug + "_x_7x8.mp4"), 160, bdir(sd, "x2pass")
    for attempt in range(3):
        vbr = int(X_MAX_MB * 8 * 1024 / total * (1 - 0.06 * attempt) - abr - 40)
        common = ["-i", bdir(sd, "video_x.mp4"), "-i", wav, "-map", "0:v", "-c:v", "libx264", "-preset", "slow", "-b:v", "%dk" % vbr,
                  "-maxrate", "%dk" % int(vbr * 1.6), "-bufsize", "%dk" % int(vbr * 2), "-pix_fmt", "yuv420p", "-passlogfile", log, "-t", "%.3f" % total]
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", *common, "-pass", "1", "-an", "-f", "mp4", os.devnull], check=True)
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", *common, "-pass", "2", "-map", "1:a", "-af", af, "-c:a", "aac", "-b:a", "%dk" % abr,
                        "-ar", "48000", "-movflags", "+faststart", xcut], check=True)
        if os.path.getsize(xcut) < 10 * 1024 * 1024 * 0.985:
            break
    for f in glob.glob(log + "*"):
        os.remove(f)
    for f in (master, xcut):
        print(os.path.basename(f), "%.2f MB" % (os.path.getsize(f) / 1048576))


# ---------------- contact sheets + check ----------------
def frames_at(video, times, tw):
    ff = ffmpeg()
    info = subprocess.run([ff, "-hide_banner", "-i", video], capture_output=True, text=True).stderr
    w, h = map(int, re.search(r"Video:.*?(\d{3,4})x(\d{3,4})", info).groups())
    th = int(round(tw * h / w / 2) * 2)
    want = sorted(set(int(t * FPS) for t in times))
    raw = subprocess.run([ff, "-v", "error", "-i", video, "-vf", "scale=%d:%d" % (tw, th), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fs = tw * th * 3
    from PIL import Image
    return [Image.frombytes("RGB", (tw, th), raw[i * fs:(i + 1) * fs]) for i in want if (i + 1) * fs <= len(raw)]


def grid(ims, cols, path, label=None):
    from PIL import Image, ImageDraw
    tw, th = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    g = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    for i, im in enumerate(ims):
        g.paste(im, ((i % cols) * tw, (i // cols) * th))
        if label:
            ImageDraw.Draw(g).text(((i % cols) * tw + 4, (i // cols) * th + 2), label[i], fill=(255, 60, 60))
    g.save(path, quality=88)


def cmd_sheet(sd, args):
    st, shots = load(sd)
    plan = jload(bdir(sd, "plan.json"))
    slug, out = plan["slug"], os.path.join(sd, "out")
    mids = [(c["t0"] + c["t1"]) / 2 for c in plan["cuts"]]
    step = max(1, len(mids) // 60 + (1 if len(mids) % 60 else 0)) if len(mids) > 60 else 1
    mids = mids[::step]
    for key, tw in (("9x16", 160), ("x_7x8", 180)):
        v = os.path.join(out, "%s_%s.mp4" % (slug, key))
        if os.path.exists(v):
            grid(frames_at(v, mids, tw), 12, os.path.join(out, "sheet_%s_%s.jpg" % (slug, key)))
    from PIL import Image
    ims = [Image.open(bdir(sd, "img", s["id"] + ".png")).convert("RGB").resize((200, 300)) for s in shots]
    grid(ims, 9, os.path.join(out, "sheet_%s_drawings.jpg" % slug), [s["id"] for s in shots])
    print("sheets in", out)


def cmd_check(sd, args):
    st, shots = load(sd)
    plan = jload(bdir(sd, "plan.json"))
    rep = []
    for key in ("9x16", "x_7x8"):
        v = os.path.join(sd, "out", "%s_%s.mp4" % (plan["slug"], key))
        if not os.path.exists(v):
            continue
        err = subprocess.run([ffmpeg(), "-hide_banner", "-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        tail = err[err.rfind("Summary:"):]
        I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1)); tp = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
        mb = os.path.getsize(v) / 1048576
        flag = [] if (abs(I - st.get("lufs", -14)) <= 1 and tp < -1 and (key != "x_7x8" or mb < 10)) else ["FAIL"]
        rep.append("%s: %.2f MB, %.1f s, %.1f LUFS, true peak %.1f dBTP %s" % (key, mb, plan["total"], I, tp, " ".join(flag)))
    tm = jload(bdir(sd, "timing.json"))
    rep.append("drawings %d, cuts %d (%.0f per min), caption chunks %d, words %d (%.0f wpm), whisper matched %d/%d" % (
        len(shots), len(plan["cuts"]), len(plan["cuts"]) / plan["total"] * 60, len(plan["captions"]), len(tm["words"]),
        len(tm["words"]) / plan["voice_end"] * 60, tm["matched"], tm["of"]))
    short = [c for c in plan["cuts"] if c["t1"] - c["t0"] < 0.4]; long_ = [c for c in plan["cuts"] if c["t1"] - c["t0"] > 1.6]
    rep.append("cuts under 0.4 s: %d, over 1.6 s: %s" % (len(short), ", ".join("%s %.1fs" % (c["shot"], c["t1"] - c["t0"]) for c in long_) or "none"))
    print("\n".join(rep))


def cmd_focus(sd, args):
    """out/focus_check.jpg: every prepped drawing with its focus points (red = close-ups, blue = mid shots) and a 10 % grid,
    to read off "focus" overrides for story.json."""
    from PIL import Image, ImageDraw
    st, shots = load(sd)
    f = jload(bdir(sd, "focus.json"))
    tw, th, ims = 320, 480, []
    for s in shots:
        im = Image.open(bdir(sd, "img", s["id"] + ".png")).convert("RGB").resize((tw, th)); d = ImageDraw.Draw(im)
        for k in range(1, 10):
            d.line([(k * tw / 10, 0), (k * tw / 10, th)], fill=(90, 90, 0)); d.line([(0, k * th / 10), (tw, k * th / 10)], fill=(90, 90, 0))
        for j, (x, y) in enumerate(f[s["id"]]):
            d.ellipse([x * tw - 10, y * th - 10, x * tw + 10, y * th + 10], outline=(255, 0, 0) if j == 0 else (0, 160, 255), width=4)
        ims.append(im)
    os.makedirs(os.path.join(sd, "out"), exist_ok=True)
    grid(ims, 9, os.path.join(sd, "out", "focus_check.jpg"), [s["id"] + (" (set)" if s.get("focus") else " (auto)") for s in shots])
    print("focus sheet:", os.path.join(sd, "out", "focus_check.jpg"))


def cmd_build(sd, args):
    for c in (cmd_prep, cmd_focus, cmd_voice, cmd_plan, cmd_music, cmd_render, cmd_encode, cmd_sheet, cmd_check):
        print("== " + c.__name__[4:], flush=True)
        c(sd, args)


COMMANDS = {"new": cmd_new, "check_script": cmd_check_script, "draw": cmd_draw, "prompts": cmd_prompts, "prep": cmd_prep,
            "focus": cmd_focus, "voice": cmd_voice, "plan": cmd_plan, "music": cmd_music, "render": cmd_render, "encode": cmd_encode,
            "sheet": cmd_sheet, "check": cmd_check, "build": cmd_build}

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]](os.path.abspath(sys.argv[2]), sys.argv[3:])
