#!/usr/bin/env python3
"""Captions: a transparent PNG caption track from timed parts, and transcripts of existing video.

  captions.py render --parts parts.json --out-dir DIR [--y 1380] [--height 360] [--font-size 64]
                     [--font-family CSS] [--color #fff] [--stroke #000] [--max-words N] [--lead 0]
                     [--first-input 1] [--base-label 0:v] [--test-text TEXT]
                     [--words words.json] [--look look.json] [--highlight] [--cps 17] [--min-dur 0.8] [--gap 0.08]
  captions.py render --project DIR [--highlight] [--redo]
  captions.py transcribe --video FILE --out-dir DIR [--model PATH] [--lang auto]

With --words (the voiceover's words.json) captions are phrases built from aligned word times: line breaks at
the look's max_chars_per_line and max_lines, bottom-heavy, never inside a word, a reading speed cap and a minimum
time on screen. --highlight adds one PNG per word with the spoken word in the brand accent colour.
render draws one 1080-wide PNG per caption through headless Chrome, so Bengali and other Indic
conjuncts are shaped by a real text engine. It writes DIR/cap00.png ..., DIR/blank.png, DIR/captions.json
(start, end, file), DIR/concat.txt (an ffconcat list of the whole track, gaps are blank.png),
DIR/overlay.filter and DIR/overlay.args (an ffmpeg overlay chain and its -i inputs).
Env: CHROME (browser binary), WHISPER_CPP (whisper-cli path or its folder), WHISPER_MODEL (ggml model).
Exit codes: 0 ok, 1 error, 2 usage, 3 refused (output exists), 4 Chrome or whisper.cpp not found.
Python 3 standard library and ffmpeg only.
"""
import argparse
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

WIDTH = 1080
MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONTS = ("'Noto Sans Bengali','Noto Sans Devanagari','Noto Sans Tamil','Noto Sans Telugu','Kohinoor Bangla',"
         "'Bangla Sangam MN','Kohinoor Devanagari','Kohinoor Tamil','Kohinoor Telugu','Helvetica Neue',Arial,sans-serif")


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def find_chrome():
    c = os.environ.get("CHROME")
    if c:
        if os.path.exists(c) or shutil.which(c):
            return c
        raise Fail(f"CHROME={c} does not exist. Point CHROME at a Chrome or Chromium binary.", 4)
    # A headless shell first: it is made for screenshots. Full Brave hangs in headless screenshot mode on macOS.
    home = pathlib.Path.home()
    for pat in (".cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell",
                "Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"):
        found = sorted(home.glob(pat))
        if found:
            return str(found[-1])
    for p in (MAC_CHROME, "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
        if os.path.exists(p):
            return p
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        if shutil.which(n):
            return shutil.which(n)
    raise Fail("Chrome not found. Install Google Chrome or Chromium, or set CHROME to its binary.", 4)


PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:transparent;width:%(w)dpx;height:%(h)dpx;overflow:hidden}
body{display:flex;align-items:center;justify-content:center}
p{margin:0;padding:0 %(pad)dpx;width:100%%;box-sizing:border-box;text-align:center;color:%(color)s;
font-family:%(family)s;font-weight:700;font-size:%(size)dpx;line-height:1.35;
-webkit-text-stroke:%(sw)dpx %(stroke)s;paint-order:stroke fill;
text-shadow:0 4px 18px rgba(0,0,0,.45)}
.l{display:block;white-space:nowrap}.on{color:%(accent)s}
</style></head><body><p>%(text)s</p></body></html>"""


STYLE_OK = re.compile(r"^[^<>{};\\]*$")


def render_png(chrome, text, out, a, tmp, body=None):
    """body, when given, is already-escaped HTML (line spans); otherwise text is escaped here."""
    page = pathlib.Path(tmp) / (out.stem + ".html")
    page.write_text(PAGE % {"w": WIDTH, "h": a.height, "color": a.color, "family": a.font_family, "size": a.font_size,
                            "stroke": a.stroke, "sw": a.stroke_width, "pad": getattr(a, "pad", None) or 48,
                            "accent": getattr(a, "accent", None) or a.color,
                            "text": body if body is not None else html.escape(text)}, encoding="utf-8")
    shot = pathlib.Path(tmp) / (out.stem + ".shot.png")
    cmd = [chrome, "--headless", "--disable-gpu", "--no-sandbox", "--no-first-run", "--disable-background-networking",
           "--disable-component-update", "--hide-scrollbars", "--force-device-scale-factor=1",
           "--default-background-color=00000000", f"--window-size={WIDTH},{a.height}", f"--user-data-dir={tmp}/profile",
           "--virtual-time-budget=3000", f"--screenshot={shot}", page.as_uri()]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired as e:
        raise Fail(f"Chrome timed out after {e.timeout} seconds rendering {out.name}", 124) from e
    if not shot.exists() or shot.stat().st_size == 0:
        raise Fail(f"Chrome made no screenshot: {(r.stderr or r.stdout).strip()[-300:]}")
    shutil.move(str(shot), str(out))  # only a fresh render replaces the old file


def load_parts(path):
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read parts file: {e}", 2)
    lines = data.get("lines") if isinstance(data, dict) else data
    total = data.get("duration") if isinstance(data, dict) else None
    if not isinstance(lines, list) or not lines:
        raise Fail("parts file has no \"lines\"", 2)
    out = []
    for i, ln in enumerate(lines):
        if not isinstance(ln, dict):
            raise Fail(f"line {i} must be an object with text, start and end", 2)
        try:
            if not isinstance(ln.get("caption") or ln["text"], str):
                raise ValueError("text")
            out.append({"text": (ln.get("caption") or ln["text"]).strip(), "start": float(ln["start"]),
                        "end": float(ln["end"])})
        except (KeyError, TypeError, ValueError):
            raise Fail(f"line {i} needs text, start and end", 2)
    return out, (float(total) if isinstance(total, (int, float)) else None)


def split_words(caps, n):
    """Split each caption into chunks of at most n words; time is shared by character count."""
    if n <= 0:
        return caps
    out = []
    for c in caps:
        w = c["text"].split()
        chunks = [" ".join(w[i:i + n]) for i in range(0, len(w), n)] or [c["text"]]
        total = sum(len(x) for x in chunks) or 1
        t = c["start"]
        for x in chunks:
            d = (c["end"] - c["start"]) * len(x) / total
            out.append({"text": x, "start": round(t, 3), "end": round(t + d, 3)})
            t += d
    return out


# ---- phrases from aligned words ----

VIRAMA = {"्", "্", "੍", "્", "୍", "்", "్", "್", "്", "්"}
JOINERS = {"‌", "‍"}


def clusters(text):
    """Split text into user-perceived clusters. An Indic conjunct (consonant, virama, consonant) is one cluster."""
    out = []
    for ch in text:
        glue = out and (unicodedata.category(ch).startswith("M") or ch in JOINERS
                        or out[-1][-1] in VIRAMA or out[-1][-1] == "‍")
        if glue and not ch.isspace():
            out[-1] += ch
        else:
            out.append(ch)
    return out


def width(words):
    return len(clusters(" ".join(words)))


def break_lines(words, max_chars, max_lines):
    """Lines of whole words, each within max_chars clusters, at most max_lines, bottom-heavy (an upper line is
    never longer than the line below when such a split exists). None when the words do not fit."""
    n = len(words)
    if width(words) <= max_chars:
        return [words]
    for count in range(2, max_lines + 1):  # fewest lines first
        best = None

        def walk(start, acc):
            nonlocal best
            if len(acc) == count - 1:
                rest = words[start:]
                if not rest or width(rest) > max_chars:
                    return
                lines = acc + [rest]
                w = [width(x) for x in lines]
                up = sum(max(0, w[i] - w[i + 1]) for i in range(len(w) - 1))  # how top-heavy
                score = (up > 0, max(w) - min(w), up)
                if best is None or score < best[0]:
                    best = (score, lines)
                return
            for k in range(start + 1, n):
                if width(words[start:k]) > max_chars:
                    break
                walk(k, acc + [words[start:k]])

        walk(0, [])
        if best:
            return best[1]
    return None


SENTENCE = ("।", "॥", ".", "?", "!")


def load_words(path):
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        out = [{"text": str(w["text"]), "start": float(w["start"]), "end": float(w["end"]), "line_id": w.get("line_id")}
               for w in data["words"] if str(w["text"]).strip()]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Fail(f"cannot read words file: {e}", 2)
    if not out:
        raise Fail("words file has no words", 2)
    return out, bool(data.get("aligned", True))


def build_phrases(words, a):
    """Group aligned words into caption phrases and time them."""
    groups, cur = [], []
    for w in words:
        if cur:
            cand = [x["text"] for x in cur + [w]]
            if (w["line_id"] != cur[-1]["line_id"] or w["start"] - cur[-1]["end"] > a.pause_split
                    or break_lines(cand, a.max_chars, a.max_lines) is None):
                groups.append(cur)
                cur = []
        cur.append(w)
        last = w["text"].rstrip()
        n = width([x["text"] for x in cur])
        if last.endswith(SENTENCE) or (last.endswith((",", ";", ":")) and n >= a.max_chars * 0.6):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    phrases = []
    for g in groups:
        texts = [x["text"] for x in g]
        lines = break_lines(texts, a.max_chars, a.max_lines) or [texts]  # one over-long word stays whole
        phrases.append({"words": g, "lines": lines, "text": " ".join(texts),
                        "start": g[0]["start"], "spoken_end": g[-1]["end"]})
    over = 0
    for i, p in enumerate(phrases):
        chars = len(clusters(p["text"].replace(" ", "")))
        end = max(p["spoken_end"], p["start"] + a.min_dur, p["start"] + chars / a.cps)
        if i + 1 < len(phrases):
            nxt = phrases[i + 1]["start"]
            end = min(end, nxt - a.gap if nxt - a.gap >= p["spoken_end"] else nxt)
        elif a.total is not None:
            end = min(end, max(a.total, p["spoken_end"]))
        p["end"] = end
        if chars / max(end - p["start"], 0.001) > a.cps + 1e-6:
            over += 1
    return phrases, over


def phrase_body(p, active=None):
    """HTML for one phrase: one span per line, the active word (an index into the phrase) in the accent colour."""
    out, k = [], 0
    for line in p["lines"]:
        ws = []
        for w in line:
            e = html.escape(w)
            ws.append(f'<span class="on">{e}</span>' if k == active else e)
            k += 1
        out.append('<span class="l">' + " ".join(ws) + "</span>")
    return "".join(out)


HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
FONT_NAME = re.compile(r"^[A-Za-z0-9 _-]{1,64}$")


def luminance(hexcol):
    r, g, b = (int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def look_style(path):
    """Caption style from look.json: brand typeface, size, position, palette colours, safe-zone side margin."""
    try:
        look = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read look file: {e}", 2)
    if not isinstance(look, dict):
        raise Fail("look file must be a JSON object", 2)
    cap = look.get("caption") or {}
    pal = look.get("palette") or {}
    safe = look.get("safe_zone") or {}
    st = {"safe_zone": safe}
    font = cap.get("font") or (look.get("type") or {}).get("family")
    if font:
        if not FONT_NAME.match(str(font)):
            raise Fail("look caption.font must be a plain font name", 2)
        st["font_family"] = f"'{font}',{FONTS}"
    for k, src in (("font_size", "size_px"), ("y", "y"), ("max_chars", "max_chars_per_line"), ("max_lines", "max_lines")):
        if isinstance(cap.get(src), (int, float)) and cap[src] > 0:
            st[k] = int(cap[src])
    colours = [c for c in [pal.get("dominant"), pal.get("secondary"), *(pal.get("neutrals") or [])]
               if isinstance(c, str) and HEX.match(c)]
    light = [c for c in colours if luminance(c) > 0.6]
    dark = [c for c in colours if luminance(c) < 0.25]
    st["color"] = max(light, key=luminance) if light else "#ffffff"
    st["stroke"] = min(dark, key=luminance) if dark else "#000000"
    if isinstance(pal.get("accent"), str) and HEX.match(pal["accent"]):
        st["accent"] = pal["accent"]
    if isinstance(safe.get("side"), (int, float)) and 0 <= safe["side"] < WIDTH / 2:
        st["pad"] = int(safe["side"])
    return st


def set_aside(folder):
    """Never overwrite: an earlier output folder moves to <name>.prev-<n>."""
    n = 1
    while folder.with_name(f"{folder.name}.prev-{n}").exists():
        n += 1
    dest = folder.with_name(f"{folder.name}.prev-{n}")
    folder.rename(dest)
    return dest


DEFAULTS = {"y": 1380, "height": 360, "font_size": 64, "font_family": FONTS, "color": "#ffffff", "stroke": "#000000",
            "max_chars": 42, "max_lines": 2, "pad": 48, "accent": None}


def resolve_style(a):
    """Flags win, then the look, then the old defaults (so a run without a look looks as before)."""
    st = look_style(a.look) if a.look else {}
    height_given = a.height is not None
    for k, v in DEFAULTS.items():
        if getattr(a, k, None) is None:
            setattr(a, k, st.get(k, v))
    if a.look and not height_given:
        a.height = int(a.font_size * 1.35 * a.max_lines + 48 + 1) // 2 * 2
    if a.highlight and not a.accent:
        a.accent = "#ffd400"
    safe = st.get("safe_zone") or {}
    # safe_zone.top..bottom is the band for faces and on-screen text; captions sit below it, at caption.y
    if isinstance(safe.get("bottom"), (int, float)) and a.y < safe["bottom"]:
        print(f"note: the caption box starts at y {a.y}, above the look's safe_zone.bottom ({safe['bottom']}), "
              "so it can cover faces or on-screen text; caption.y is used as given", file=sys.stderr)
    if a.y + a.height > 1920:
        print(f"note: the caption box ({a.y}-{a.y + a.height}) runs past the bottom of the 1920 px frame", file=sys.stderr)


def cmd_render(a):
    total, out = None, None
    if a.project:
        proj = pathlib.Path(a.project).resolve()
        if not (proj / "voice" / "parts.json").is_file():
            raise Fail(f"{proj} has no voice/parts.json; run voiceover --project first", 2)
        a.parts = a.parts or str(proj / "voice" / "parts.json")
        if not a.words and (proj / "voice" / "words.json").is_file():
            a.words = str(proj / "voice" / "words.json")
        if not a.look and (proj / "look.json").is_file():
            a.look = str(proj / "look.json")
        out = pathlib.Path(a.out_dir).resolve() if a.out_dir else proj / "captions"
        if (out / "captions.json").exists() and not a.redo:
            raise Fail(f"{out} already holds a caption track; pass --redo to move it aside and render again", 3)
    elif not a.out_dir:
        raise Fail("render needs --out-dir or --project", 2)
    resolve_style(a)
    phrases, over, aligned = None, 0, None
    if a.test_text:
        caps = [{"text": a.test_text, "start": 0.0, "end": 2.0}]
    else:
        if not a.parts and not a.words:
            raise Fail("render needs --parts, --words or --test-text", 2)
        if a.parts:
            caps, total = load_parts(a.parts)
        if a.words:
            words, aligned = load_words(a.words)
            a.total = total
            phrases, over = build_phrases(words, a)
            caps = []
            for i, p in enumerate(phrases):
                if not a.highlight:
                    caps.append({"text": p["text"], "start": p["start"], "end": p["end"], "body": phrase_body(p),
                                 "phrase": i})
                    continue
                ws = p["words"]
                for j, w in enumerate(ws):
                    s0 = p["start"] if j == 0 else w["start"]
                    e0 = p["end"] if j == len(ws) - 1 else ws[j + 1]["start"]
                    caps.append({"text": p["text"], "start": s0, "end": e0, "body": phrase_body(p, j),
                                 "phrase": i, "word": j})
        else:
            caps = split_words(caps, a.max_words)
    for name in ("font_family", "color", "stroke") + (("accent",) if a.accent else ()):
        if not STYLE_OK.match(getattr(a, name)):
            raise Fail(f"--{name.replace('_', '-')} must be a plain CSS value (no < > {{ }} ; or backslash)", 2)
    chrome = find_chrome()
    out = out or pathlib.Path(a.out_dir).resolve()
    if a.project and out.exists() and any(out.iterdir()):
        print(f"previous={set_aside(out)}")
    out.mkdir(parents=True, exist_ok=True)
    items = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, c in enumerate(caps):
            f = out / f"cap{i:02d}.png"
            render_png(chrome, c["text"], f, a, tmp, c.get("body"))
            it = {"index": i, "text": c["text"], "start": round(c["start"] + a.lead, 3),
                  "end": round(c["end"] + a.lead, 3), "file": f.name}
            for k in ("phrase", "word"):
                if k in c:
                    it[k] = c[k]
            items.append(it)
        render_png(chrome, " ", out / "blank.png", a, tmp)
    # ffconcat list of the whole track: captions at their times, blank.png in the gaps
    rows, t = ["ffconcat version 1.0"], 0.0
    for it in items:
        if it["end"] <= 0:  # shifted entirely before the video
            continue
        a0 = max(it["start"], t, 0.0)
        b0 = max(it["end"], a0 + 0.04)  # a frame at least, so the list never runs ahead of the times
        if a0 > t + 0.0005:
            rows += ["file blank.png", f"duration {a0 - t:.3f}"]
        rows += [f"file {it['file']}", f"duration {b0 - a0:.3f}"]
        t = b0
    end = total if total is not None else t
    if end > t + 0.0005:
        rows += ["file blank.png", f"duration {end - t:.3f}"]  # the voice's trailing pause
    rows += ["file blank.png"]  # ffconcat ignores the last duration unless the file repeats
    (out / "concat.txt").write_text("\n".join(rows) + "\n")
    # overlay chain: inputs are the PNGs, appended after the base input(s) the other skill already has
    flt, prev = [], a.base_label if a.base_label.startswith("[") else f"[{a.base_label}]"
    args = []
    for j, it in enumerate(items):
        args += ["-i", str((out / it["file"]))]
        last = j == len(items) - 1
        lab = "[vout]" if last else f"[c{j}]"
        flt.append(f"{prev}[{a.first_input + j}:v]overlay=0:{a.y}:enable='gte(t,{it['start']:.3f})*lt(t,{it['end']:.3f})'{lab}")
        prev = lab
    (out / "overlay.filter").write_text(";\n".join(flt) + "\n")
    (out / "overlay.args").write_text("\n".join(args) + "\n")
    doc = {"version": 1, "width": WIDTH, "height": a.height, "y": a.y, "captions": items}
    if phrases is not None:
        doc.update({"source": "words", "aligned": aligned, "max_chars_per_line": a.max_chars, "max_lines": a.max_lines,
                    "cps": a.cps, "highlight": bool(a.highlight),
                    "phrases": [{"text": p["text"], "lines": [" ".join(l) for l in p["lines"]],
                                 "start": round(p["start"] + a.lead, 3), "end": round(p["end"] + a.lead, 3)}
                                for p in phrases]})
    (out / "captions.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"captions={out / 'captions.json'}")
    print(f"count={len(items)}")
    if phrases is not None:
        print(f"phrases={len(phrases)}")
        print(f"aligned={'true' if aligned else 'false'}")
        print(f"cps_over={over}")
    return 0


def find_whisper():
    w = os.environ.get("WHISPER_CPP")
    if w:
        p = pathlib.Path(w)
        if p.is_dir():
            for n in ("whisper-cli", "main"):
                if (p / n).is_file() or (p / "build/bin" / n).is_file():
                    return str(p / n) if (p / n).is_file() else str(p / "build/bin" / n)
        elif p.is_file():
            return str(p)
        raise Fail(f"WHISPER_CPP={w} is not a whisper-cli binary or a folder holding one.", 4)
    return shutil.which("whisper-cli")


INSTALL = ("whisper.cpp is not installed. Install it: brew install whisper-cpp (gives whisper-cli), or build it from "
           "github.com/ggml-org/whisper.cpp and set WHISPER_CPP to the whisper-cli binary. Then download a model, "
           "for example ggml-small.bin from huggingface.co/ggerganov/whisper.cpp, and set WHISPER_MODEL to its path.")


def cmd_transcribe(a):
    exe = find_whisper()
    if not exe:
        raise Fail(INSTALL, 4)
    model = a.model or os.environ.get("WHISPER_MODEL")
    if not model or not os.path.isfile(model):
        raise Fail("whisper model not found. Pass --model or set WHISPER_MODEL to a ggml model file "
                   "(for example ggml-small.bin from huggingface.co/ggerganov/whisper.cpp).", 4)
    if not os.path.isfile(a.video):
        raise Fail(f"video not found: {a.video}", 2)
    if not shutil.which("ffmpeg"):
        raise Fail("ffmpeg not found. Install ffmpeg (brew install ffmpeg).", 4)
    out = pathlib.Path(a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for old in ("whisper.json", "whisper.srt", "transcript.json"):
        (out / old).unlink(missing_ok=True)  # never report an older run's files as this run's
    with tempfile.TemporaryDirectory(prefix="captions-") as scratch:
        wav = pathlib.Path(scratch) / "audio16k.wav"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", str(wav)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise Fail(f"ffmpeg could not read the audio: {r.stderr.strip()[-300:]}")
        prefix = pathlib.Path(scratch) / "whisper"
        r = subprocess.run([exe, "-m", model, "-f", str(wav), "-l", a.lang, "-oj", "-osrt", "-of", str(prefix)],
                           capture_output=True, text=True)
        jf = pathlib.Path(str(prefix) + ".json")
        if r.returncode != 0 or not jf.exists():
            raise Fail(f"whisper-cli failed: {(r.stderr or r.stdout).strip()[-300:]}")
        try:
            segs = json.loads(jf.read_text(encoding="utf-8")).get("transcription", [])
        except ValueError:
            raise Fail("whisper-cli wrote JSON that could not be read")
        srt = pathlib.Path(str(prefix) + ".srt")
        if srt.exists():
            shutil.copyfile(srt, out / "whisper.srt")
    lines = []
    for s_ in segs:
        text = s_.get("text", "").strip()
        if not text:
            continue
        lines.append({"index": len(lines), "text": text, "start": round(s_["offsets"]["from"] / 1000, 3),
                      "end": round(s_["offsets"]["to"] / 1000, 3), "file": None})
    parts = out / "transcript.json"
    parts.write_text(json.dumps({"version": 1, "engine": "whisper.cpp", "source": os.path.basename(a.video),
                                 "lines": lines}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"transcript={parts}")
    if (out / "whisper.srt").exists():
        print(f"srt={out / 'whisper.srt'}")
    print(f"count={len(lines)}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("--parts")
    r.add_argument("--out-dir")
    r.add_argument("--project")
    r.add_argument("--words", help="words.json from voiceover: phrase captions from aligned word times")
    r.add_argument("--look", help="look.json: brand typeface, size, position, colours, safe zone")
    r.add_argument("--highlight", action="store_true", help="one PNG per word, the spoken word in the accent colour")
    r.add_argument("--accent", help="highlight colour (default: the look's accent)")
    r.add_argument("--max-chars", type=int, help="clusters per caption line (default 42, or the look's)")
    r.add_argument("--max-lines", type=int, help="lines per caption (default 2, or the look's)")
    r.add_argument("--cps", type=float, default=17.0, help="reading speed cap in characters per second")
    r.add_argument("--min-dur", type=float, default=0.8, help="shortest time a caption stays on screen")
    r.add_argument("--gap", type=float, default=0.08, help="blank time between two captions when there is room")
    r.add_argument("--pause-split", type=float, default=0.6, help="a pause this long starts a new caption")
    r.add_argument("--redo", action="store_true", help="with --project: move the earlier captions/ aside")
    r.add_argument("--test-text")
    r.add_argument("--y", type=int, help="top of the caption box in the video frame (default 1380)")
    r.add_argument("--height", type=int, help="caption box height (default 360)")
    r.add_argument("--font-size", type=int)
    r.add_argument("--font-family")
    r.add_argument("--color")
    r.add_argument("--stroke")
    r.add_argument("--stroke-width", type=int, default=6)
    r.add_argument("--max-words", type=int, default=0)
    r.add_argument("--lead", type=float, default=0.0, help="seconds added to every start and end")
    r.add_argument("--first-input", type=int, default=1, help="ffmpeg input index of the first PNG in overlay.filter")
    r.add_argument("--base-label", default="0:v")
    t = sub.add_parser("transcribe")
    t.add_argument("--video", required=True)
    t.add_argument("--out-dir", required=True)
    t.add_argument("--model")
    t.add_argument("--lang", default="auto")
    a = ap.parse_args(argv)
    try:
        return cmd_render(a) if a.cmd == "render" else cmd_transcribe(a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
