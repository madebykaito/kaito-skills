"""voice.py: make the narration and time every word (build/voice.wav + build/words.json).

    python voice.py <story folder> --engine kokoro [--voice bm_george] [--speed 1.0]     free, local (setup.py installs it)
    python voice.py <story folder> --engine elevenlabs --voice <voice id>                optional: needs ELEVENLABS_API_KEY set
    python voice.py <story folder> --engine piper --model <voice.onnx>                   free, local, if you have Piper
    python voice.py <story folder> --engine file --file my_take.wav                      your own recording (or any TTS file)
    python voice.py <story folder> --engine silent [--wpm 150]                           no voice: a timing track only
    common options: --gap 0.5 (pause between lines)  --max-gap 0.7 (shorten longer pauses in a recording)

The lines come from story.json ("lines": [{"id": "L1", "text": "..."}]). Every engine ends the same way:
faster-whisper listens to the audio, each word of the script is matched to the word it heard, and the
times go into build/words.json. plan.py cues the picture to those words.

Numbers: ElevenLabs and your own voice read digits well. For kokoro, piper and silent, digits are turned
into words before reading ("1961" is read "nineteen sixty-one"); cues still use the digits you wrote.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_story, build_dir, norm, tokens, env, ffmpeg  # noqa: E402

import numpy as np  # noqa: E402

SR = 24000

# ------------------------------------------------------------------ numbers to words (for local voices)
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}


def n2w(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    if n < 1000:
        return ONES[n // 100] + " hundred" + (" and " + n2w(n % 100) if n % 100 else "")
    for div, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= div:
            return n2w(n // div) + " " + name + ((" and " if n % div < 100 else " ") + n2w(n % div) if n % div else "")
    return str(n)


def year(n):
    if 1100 <= n <= 1999 or 2010 <= n <= 2099:
        hi, lo = divmod(n, 100)
        return n2w(hi) + " " + ("hundred" if lo == 0 else ("oh " + ONES[lo] if lo < 10 else n2w(lo)))
    return n2w(n)


def ordinal(w):
    last = w.split("-")[-1].split(" ")[-1]
    if last in ORD:
        new = ORD[last]
    elif last.endswith("y"):
        new = last[:-1] + "ieth"
    else:
        new = last + "th"
    return w[: len(w) - len(last)] + new


def speak_token(tok):
    """A written token as it should be read by a local voice."""
    m = re.fullmatch(r"([^\w$]*)(\$?)(\d[\d,.:]*\d|\d)(st|nd|rd|th|s|%|km|m)?([^\w]*)", tok)
    if not m:
        return tok
    pre, dollar, num, suf, post = m.groups()
    suf = suf or ""
    if ":" in num:                          # a time, 11:30
        h, mi = num.split(":")[:2]
        words = n2w(int(h)) + (" " + ("oh " + ONES[int(mi)] if 0 < int(mi) < 10 else n2w(int(mi))) if int(mi) else " o'clock")
    elif re.fullmatch(r"\d+\.\d+", num):
        a, b = num.split(".")
        words = n2w(int(a)) + " point " + " ".join(ONES[int(c)] for c in b)
    else:
        digits = num.replace(",", "")
        if not digits.isdigit():
            return tok
        n = int(digits)
        words = year(n) if (len(digits) == 4 and "," not in num and not dollar and suf != "%") else n2w(n)
        if suf in ("st", "nd", "rd", "th"):
            words, suf = ordinal(words), ""
        elif suf == "s" and len(digits) == 4:
            words, suf = words + "s", ""
    tail = {"%": " percent", "km": " kilometres", "m": " metres", "s": "s"}.get(suf, "")
    if dollar:
        tail += " dollars"
    return pre + words + tail + post


# ------------------------------------------------------------------ audio helpers
def write_wav(path, x, sr):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def read_any(path, sr=SR):
    """Any audio file -> mono float32 at sr, through ffmpeg."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                       capture_output=True)
    if r.returncode:
        sys.exit("could not read %s: %s" % (path, r.stderr.decode(errors="ignore")[-500:]))
    return np.frombuffer(r.stdout, "<i2").astype(np.float32) / 32768


def trim(x, sr, thr=0.012):
    a = np.abs(x)
    idx = np.where(a > thr)[0]
    if not len(idx):
        return x
    s, e = max(0, idx[0] - int(0.03 * sr)), min(len(x), idx[-1] + int(0.06 * sr))
    return x[s:e]


def resample(x, sr_in, sr_out):
    if sr_in == sr_out:
        return x.astype(np.float32)
    n = int(len(x) * sr_out / sr_in)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


# ------------------------------------------------------------------ engines (each returns mono float32 at SR)
def tts_kokoro(texts, voice, speed):
    e = env()
    model = e.get("kokoro_model")
    voices = e.get("kokoro_voices")
    if not (model and os.path.exists(model) and voices and os.path.exists(voices)):
        sys.exit("Kokoro isn't set up: run setup.py (or setup.py --kokoro-dir <folder with kokoro-v1.0.onnx and voices-v1.0.bin>)")
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        sys.exit("this Python has no kokoro-onnx: run the scripts with the Python setup.py printed (PY=...)")
    k = Kokoro(model, voices)
    lang = "en-gb" if voice.startswith("b") else "en-us"
    outs = []
    for t in texts:
        a, sr = k.create(t, voice=voice, speed=speed, lang=lang)
        outs.append(trim(resample(np.asarray(a, np.float32), sr, SR), SR))
    return outs


def tts_piper(texts, model):
    import shutil
    import tempfile
    exe = shutil.which("piper") or env().get("piper")
    if not exe:
        sys.exit("piper not found: install it (github.com/rhasspy/piper) or use --engine kokoro / silent")
    outs = []
    for t in texts:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.wav")
            subprocess.run([exe, "--model", model, "--output_file", p], input=t.encode("utf-8"), check=True, capture_output=True)
            outs.append(trim(read_any(p), SR))
    return outs


def tts_elevenlabs(texts, voice, model, speed):
    import urllib.request
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY isn't set. Set it in your shell for this run, or use --engine kokoro (free).")
    outs = []
    for i, t in enumerate(texts):
        body = {"text": t, "model_id": model, "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}
        if speed and model != "eleven_v3":
            body["voice_settings"]["speed"] = max(0.7, min(1.2, speed))
        if i > 0:
            body["previous_text"] = texts[i - 1]
        if i + 1 < len(texts):
            body["next_text"] = texts[i + 1]
        req = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=pcm_24000" % voice,
                                     data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            pcm = r.read()
        outs.append(trim(np.frombuffer(pcm, "<i2").astype(np.float32) / 32768, SR))
        print("  line %d: %d characters" % (i + 1, len(t)))
    print("ElevenLabs characters used: %d" % sum(len(t) for t in texts))
    return outs


# ------------------------------------------------------------------ word timing
def whisper_words(x):
    """Heard words with times, from faster-whisper (or None if it isn't installed)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    m = env().get("whisper") or "base.en"
    model = WhisperModel(m, device="cpu", compute_type="int8")
    x16 = resample(x, SR, 16000)
    segs, _ = model.transcribe(x16, word_timestamps=True, language="en", vad_filter=False)
    out = []
    for s in segs:
        for w in (s.words or []):
            for part in w.word.strip().split():
                out.append({"w": part, "s": float(w.start), "e": float(w.end)})
    return out


def energy_words(x, toks):
    """No whisper: spread the words over the parts of the audio that have sound, by length."""
    hop = int(0.02 * SR)
    env_ = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) for i in range(0, len(x) - hop, hop)])
    voiced = env_ > max(0.01, env_.max() * 0.08)
    times = np.where(voiced)[0] * 0.02
    if not len(times):
        times = np.array([0.0, len(x) / SR])
    total = sum(len(t) + 1 for t in toks)
    out, acc = [], 0
    for t in toks:
        a = acc / total
        acc += len(t) + 1
        b = acc / total
        s = float(times[min(len(times) - 1, int(a * (len(times) - 1)))])
        e = float(times[min(len(times) - 1, int(b * (len(times) - 1)))])
        out.append({"w": t, "s": s, "e": max(e, s + 0.05)})
    return out


def align(script, heard):
    """script: list of (line_id, display, spoken_tokens). heard: list of {w,s,e}.
    Returns per script token (display) start/end times."""
    flat = []          # (index of display token, spoken token)
    for i, (_, disp, sp) in enumerate(script):
        for t in sp:
            flat.append((i, t))
    A = [norm(t) for _, t in flat]
    Bn = [norm(h["w"]) for h in heard]
    times = [None] * len(flat)
    sm = difflib.SequenceMatcher(None, A, Bn, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k]["s"], heard[j1 + k]["e"])
        elif op == "replace":
            s0, e0 = heard[j1]["s"], heard[j2 - 1]["e"]
            L = [len(A[k]) + 1 for k in range(i1, i2)]
            tot, acc = sum(L), 0
            for k in range(i1, i2):
                a = s0 + (e0 - s0) * acc / tot
                acc += L[k - i1]
                times[k] = (a, s0 + (e0 - s0) * acc / tot)
    # fill tokens nobody heard by interpolation
    for k in range(len(times)):
        if times[k] is None:
            prev = next((times[j][1] for j in range(k - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(k + 1, len(times)) if times[j]), prev + 0.3)
            times[k] = (prev, max(prev + 0.05, min(nxt, prev + 0.3)))
    out = []
    for i, (lid, disp, sp) in enumerate(script):
        ks = [k for k, (j, _) in enumerate(flat) if j == i]
        out.append((lid, disp, times[ks[0]][0], times[ks[-1]][1]))
    return out


def squeeze(x, words, max_gap):
    """Shorten every pause longer than max_gap seconds (between words) to max_gap. Returns new audio + words."""
    cuts = []
    for a, b in zip(words, words[1:]):
        gap = b["s"] - a["e"]
        if gap > max_gap:
            mid = (a["e"] + b["s"]) / 2
            cut = gap - max_gap
            cuts.append((mid - cut / 2, mid + cut / 2))
    if not cuts:
        return x, words
    keep, last = [], 0
    for s, e in cuts:
        keep.append(x[int(last * SR):int(s * SR)])
        last = e
    keep.append(x[int(last * SR):])
    fade = int(0.01 * SR)
    for seg in keep:
        if len(seg) > 2 * fade:
            seg[:fade] *= np.linspace(0, 1, fade)
            seg[-fade:] *= np.linspace(1, 0, fade)
    y = np.concatenate(keep)

    def shift(t):
        return t - sum(min(e, max(s, t)) - s for s, e in cuts)
    nw = [dict(w, s=shift(w["s"]), e=shift(w["e"])) for w in words]
    return y, nw


def snap(x, aligned):
    """Whisper's word times can be off by a few tenths at line edges. Move each line's start and end to the
    nearest real pause (the longest quiet run near the boundary). Returns new aligned list."""
    hop = int(0.01 * SR)
    env = np.sqrt(np.convolve(x[: len(x) // hop * hop].reshape(-1, hop).__pow__(2).mean(1), np.ones(3) / 3, "same"))
    quiet = env < max(0.004, env.max() * 0.05)
    al = [list(a) for a in aligned]
    idx = [k for k in range(1, len(al)) if al[k][0] != al[k - 1][0]]
    for k in idx:
        e0, s1 = al[k - 1][3], al[k][2]
        i0, i1 = max(0, int((min(e0, s1) - 0.45) * 100)), min(len(quiet), int((max(e0, s1) + 0.45) * 100))
        best, run = None, None
        for i in range(i0, i1):
            if quiet[i]:
                run = (run[0], i) if run else (i, i)
                if not best or run[1] - run[0] > best[1] - best[0]:
                    best = run
            else:
                run = None
        if best and best[1] - best[0] >= 8:
            a_, b_ = best[0] / 100 + 0.02, best[1] / 100
            ks = [j for j in range(len(al)) if al[j][0] == al[k - 1][0]]
            al[ks[-1]][3] = a_
            for j in ks:
                al[j][3] = min(al[j][3], a_)
                al[j][2] = min(al[j][2], a_ - 0.05)
            ks2 = [j for j in range(len(al)) if al[j][0] == al[k][0]]
            al[ks2[0]][2] = b_
            for j in ks2:
                al[j][2] = max(al[j][2], b_)
                al[j][3] = max(al[j][3], al[j][2] + 0.05)
    on = np.where(~quiet)[0]
    if len(on):
        first = al[0][0]
        for j in range(len(al)):
            if al[j][0] == first:
                al[j][2] = max(al[j][2], on[0] / 100)
                al[j][3] = max(al[j][3], al[j][2] + 0.05)
    return [tuple(a) for a in al]


def regap(x, aligned, target):
    """Make every pause between two lines `target` seconds long (adds or removes silence in the middle of the pause)."""
    edits = []
    for k in range(1, len(aligned)):
        if aligned[k][0] != aligned[k - 1][0]:
            e0, s1 = aligned[k - 1][3], aligned[k][2]
            edits.append(((e0 + s1) / 2, target - max(0.0, s1 - e0)))
    out, last, fade = [], 0, int(0.012 * SR)
    for mid, d in edits:
        i = int(mid * SR)
        if d >= 0:
            seg = x[last:i].copy()
            out += [seg, np.zeros(int(d * SR), np.float32)]
            last = i
        else:
            c = int(-d * SR / 2)
            out.append(x[last:max(last, i - c)].copy())
            last = i + c
    out.append(x[last:].copy())
    for seg in out:
        if len(seg) > 2 * fade:
            seg[:fade] *= np.linspace(0, 1, fade)
            seg[-fade:] *= np.linspace(1, 0, fade)
    y = np.concatenate(out)

    def shift(t):
        sh = 0.0
        for mid, d in edits:
            if t > mid:
                sh += d
        return t + sh
    return y, [(lid, dd, shift(s0), shift(e0)) for lid, dd, s0, e0 in aligned]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--engine", choices=["kokoro", "elevenlabs", "piper", "file", "silent"], default="kokoro")
    ap.add_argument("--voice", default=None, help="kokoro: bm_george (default), am_michael ...; elevenlabs: a voice id")
    ap.add_argument("--model", default=None, help="elevenlabs model (default eleven_multilingual_v2) or the piper .onnx voice")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--file", default=None)
    ap.add_argument("--gap", type=float, default=0.5, help="seconds between lines (engines that read line by line)")
    ap.add_argument("--max-gap", type=float, default=None, help="shorten pauses longer than this (seconds)")
    ap.add_argument("--wpm", type=float, default=150, help="silent engine: words per minute")
    ap.add_argument("--line-gap", type=float, default=None, help="make every pause between lines this long (seconds), e.g. 0.75")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_story(folder)
    B = build_dir(folder)
    lines = S["lines"]
    local = a.engine in ("kokoro", "piper", "silent")
    script = []           # (line id, display token, spoken tokens)
    texts = []
    for ln in lines:
        if ln.get("say"):
            toks = tokens(ln["say"])
            script += [(ln["id"], t, [t]) for t in toks]
            texts.append(ln["say"])
        else:
            toks = tokens(ln["text"])
            sp = [speak_token(t).split() if local else [t] for t in toks]
            script += [(ln["id"], t, s) for t, s in zip(toks, sp)]
            texts.append(" ".join(" ".join(s) for s in sp))
    heard = None
    if a.engine == "silent":
        per_char = 60.0 / a.wpm / 6.8
        t, words = 0.35, []
        for lid, disp, sp in script:
            dur = 0.09 + per_char * len(" ".join(sp))
            words.append((lid, disp, t, t + dur))
            t += dur + (0.3 if disp.endswith((".", "?", "!", ":")) else 0.16 if disp.endswith((",", ";")) else 0.03)
            if lid != script[min(len(script) - 1, len(words))][0]:
                t += a.gap
        x = np.zeros(int((t + 0.5) * SR), np.float32)
        aligned = words
        engine_note = "silent timing track at %d wpm" % a.wpm
    else:
        if a.engine == "file":
            if not a.file:
                sys.exit("--engine file needs --file <audio>")
            x = np.concatenate([np.zeros(int(0.3 * SR), np.float32), trim(read_any(os.path.abspath(a.file)), SR)])
            engine_note = "file " + os.path.basename(a.file)
        else:
            if a.engine == "kokoro":
                v = a.voice or "bm_george"
                parts = tts_kokoro(texts, v, a.speed)
                engine_note = "kokoro %s speed %.2f" % (v, a.speed)
            elif a.engine == "piper":
                if not a.model:
                    sys.exit("--engine piper needs --model <voice.onnx>")
                parts = tts_piper(texts, a.model)
                engine_note = "piper " + os.path.basename(a.model)
            else:
                if not a.voice:
                    sys.exit("--engine elevenlabs needs --voice <voice id>")
                m = a.model or "eleven_multilingual_v2"
                parts = tts_elevenlabs(texts, a.voice, m, a.speed)
                engine_note = "elevenlabs %s %s" % (a.voice, m)
            gap = np.zeros(int(a.gap * SR), np.float32)
            x = np.concatenate([np.zeros(int(0.3 * SR), np.float32)] + [np.concatenate([p, gap]) for p in parts])
        heard = whisper_words(x)
        timing = "faster-whisper"
        if heard is None:
            print("faster-whisper isn't installed: timing words by loudness only (less exact)")
            heard = energy_words(x, [t for _, _, sp in script for t in sp])
            timing = "loudness"
        aligned = snap(x, align(script, heard))
        if a.max_gap:
            ws = [{"s": s, "e": e} for _, _, s, e in aligned]
            x, ws2 = squeeze(x, ws, a.max_gap)
            aligned = [(lid, d, w["s"], w["e"]) for (lid, d, _, _), w in zip(aligned, ws2)]
        if a.line_gap is not None:
            x, aligned = regap(x, aligned, a.line_gap)
        engine_note += ", timed with " + timing
    peak = float(np.max(np.abs(x))) if len(x) else 0
    if peak > 0:
        x = x * (0.89 / peak)
    write_wav(os.path.join(B, "voice.wav"), x, SR)
    out = {"engine": engine_note, "duration": round(len(x) / SR, 3), "lines": []}
    for ln in lines:
        ws = [{"w": d, "s": round(s, 3), "e": round(e, 3)} for lid, d, s, e in aligned if lid == ln["id"]]
        out["lines"].append({"id": ln["id"], "text": ln.get("say") or ln["text"], "start": ws[0]["s"] if ws else 0, "end": ws[-1]["e"] if ws else 0, "words": ws})
    json.dump(out, open(os.path.join(B, "words.json"), "w", encoding="utf-8"), indent=1)
    if heard is not None:
        open(os.path.join(B, "heard.txt"), "w", encoding="utf-8").write(" ".join("%s@%.2f" % (h["w"], h["s"]) for h in heard))
    nw = sum(len(l["words"]) for l in out["lines"])
    speak = sum(l["end"] - l["start"] for l in out["lines"])
    print("voice: %s\n%.1f s long, %d words, %.0f words a minute while speaking" % (engine_note, out["duration"], nw, nw / max(0.1, speak) * 60))
    for l in out["lines"]:
        print("  %-4s %5.2f-%5.2f  %s" % (l["id"], l["start"], l["end"], l["text"]))


if __name__ == "__main__":
    main()
