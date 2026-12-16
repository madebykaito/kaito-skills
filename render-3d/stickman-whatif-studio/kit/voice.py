"""voice.py STORY : story/script.json -> story/voice.wav + story/timing.json (start and end of every spoken word).

Narrator: Kokoro-82M, a free open voice model that runs on this computer (no account, no key). Default voice "am_liam+am_puck"
(a 50/50 mix: a lively young male storyteller). Quoted lines can use another Kokoro voice ("voice": "bm_george").
Word times come from faster-whisper, matched back to the script's own words.
The narrator is sped up or slowed down once by itself so the whole video lands at 200 to 225 words a minute.
If Kokoro can't run at all it falls back to the computer's own voice (Windows / macOS / espeak-ng) and says so.

script.json:
{"title": "...", "voice": "am_liam+am_puck", "speed": 1.22, "pause": 0.08,
 "lines": [{"text": "In 1831, seventy-four soldiers marched onto a bridge."},
           {"text": "Left, right, left, right!", "voice": "bm_george", "who": "sergeant"}]}
Voice names: am_liam am_puck am_michael am_fenrir am_eric am_adam bm_george bm_lewis bm_daniel af_heart af_bella af_nicole
bf_emma bf_isabella ... Mix two with "a+b" (50/50) or "a:0.7+b:0.3"."""
import difflib, json, os, platform, re, subprocess, sys, tempfile, wave
import numpy as np

SR = 48000
KIT = os.path.dirname(os.path.abspath(__file__))
ENV = json.load(open(os.path.join(KIT, "env.json"), encoding="utf-8"))
FF = ENV["ffmpeg"]
story = sys.argv[1]
spec = json.load(open(os.path.join(story, "script.json"), encoding="utf-8"))
VOICE = spec.get("voice", "am_liam+am_puck")
SPEED = float(spec.get("speed", 1.22))
PAUSE = float(spec.get("pause", 0.08))
WPM = (200, 225)
os.makedirs(os.path.join(story, "vo"), exist_ok=True)
_k = _w = None


def decode(path):
    return subprocess.run([FF, "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout


def kokoro():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        _k = Kokoro(ENV["kokoro_model"], ENV["kokoro_voices"])
    return _k


def style(name):
    """'am_liam' -> its style; 'a+b' -> 50/50 mix; 'a:0.6+b:0.4' -> weighted mix"""
    parts = [p.strip() for p in name.split("+")]
    if len(parts) == 1 and ":" not in parts[0]:
        return name
    acc, tot = None, 0.0
    for p in parts:
        n, w = (p.split(":") + ["1"])[:2]; w = float(w)
        s = kokoro().get_voice_style(n) * w
        acc = s if acc is None else acc + s; tot += w
    return (acc / tot).astype(np.float32)


def whisper():
    global _w
    if _w is None and ENV.get("whisper"):
        from faster_whisper import WhisperModel
        _w = WhisperModel(ENV["whisper"], device="cpu", compute_type="int8")
    return _w


def norm(w): return re.sub(r"[^a-z0-9]", "", w.lower())
def clean(w): return w.strip(".,!?;:\"()[]“”").rstrip(".")


def estimate(text, raw):
    x = np.abs(np.frombuffer(raw, np.int16).astype(np.float32)); loud = np.where(x > 600)[0]
    a, b = (loud[0] / SR, loud[-1] / SR) if len(loud) else (0, len(x) / SR)
    ws = text.split(); k = [len(w) + 2 for w in ws]; tot = sum(k); out, t = [], a
    for w, n in zip(ws, k):
        d = (b - a) * n / tot; out.append((clean(w), t, d * 0.9)); t += d
    return out


def align(text, raw):
    sw = text.split()
    if whisper() is None:
        return estimate(text, raw)

    def score(heard):
        sm = difflib.SequenceMatcher(a=[norm(w) for w in sw], b=[norm(h[0]) for h in heard], autojunk=False)
        return sum(n for _, _, n in sm.get_matching_blocks())
    try:
        audio = np.frombuffer(raw, np.int16).astype(np.float32)[::3] / 32768
        best = None
        for prompt in (text, None):
            segs, _ = whisper().transcribe(audio, language="en", word_timestamps=True, beam_size=1, initial_prompt=prompt)
            heard = [(w.word, w.start, w.end) for s in segs for w in s.words]
            if best is None or score(heard) > score(best): best = heard
            if score(best) >= len(sw) - 1: break
        heard = best
    except Exception as e:
        print("word timing fell back to an estimate:", e); return estimate(text, raw)
    times = [None] * len(sw)
    sm = difflib.SequenceMatcher(a=[norm(w) for w in sw], b=[norm(h[0]) for h in heard], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for j in range(n): times[a + j] = (heard[b + j][1], heard[b + j][2])
    if not any(times): return estimate(text, raw)
    end = len(raw) / 2 / SR
    i = 0
    while i < len(sw):
        if times[i] is None:
            j = i
            while j < len(sw) and times[j] is None: j += 1
            t0 = times[i - 1][1] if i > 0 else max(0.0, (times[j][0] if j < len(sw) else end) - 0.3 * (j - i))
            t1 = times[j][0] if j < len(sw) else min(end, t0 + 0.35 * (j - i))
            k = [len(w) + 2 for w in sw[i:j]]; tot = sum(k); t = t0
            for m, n in zip(range(i, j), k):
                d = (t1 - t0) * n / tot; times[m] = (t, t + d); t += d
            i = j
        else:
            i += 1
    for k in range(len(sw) - 1):
        (s0, e0), (s1, e1) = times[k], times[k + 1]
        if s1 - s0 < 0.04 and e1 > s0 + 0.1:
            cut = s0 + (e1 - s0) * (len(sw[k]) + 1) / (len(sw[k]) + len(sw[k + 1]) + 2)
            times[k] = (s0, cut); times[k + 1] = (cut, e1)
    return [(clean(w), s, max(0.05, e - s)) for w, (s, e) in zip(sw, times)]


def offline(text, path):
    tmp = tempfile.mkdtemp(); txt = os.path.join(tmp, "line.txt"); open(txt, "w", encoding="utf-8").write(text)
    if platform.system() == "Windows":
        ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate = 2; "
              f"$s.SetOutputToWaveFile('{path}'); $s.Speak([IO.File]::ReadAllText('{txt}')); $s.Dispose()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    elif platform.system() == "Darwin":
        subprocess.run(["say", "-r", "220", "-f", txt, "-o", path, "--data-format=LEI16@22050"], check=True)
    else:
        subprocess.run(["espeak-ng", "-s", "190", "-f", txt, "-w", path], check=True)


def speak(i, line, engine, speed_k):
    text = line["text"].strip()
    path = os.path.join(story, "vo", f"line{i:02d}")
    if engine == "kokoro":
        import soundfile as sf
        v = line.get("voice", VOICE)
        sp = float(line.get("speed", SPEED)) * (speed_k if "voice" not in line else 1.0)
        a, sr = kokoro().create(text, voice=style(v), speed=sp, lang=line.get("lang", "en-us"))
        sf.write(path + ".wav", a, sr)
    else:
        offline(text, path + ".wav")
    raw = decode(path + ".wav")
    return raw, align(text, raw)


def build(engine, speed_k):
    lead = float(spec.get("lead", 0.0))
    pcm, cursor, out = bytearray(b"\0\0" * int(lead * SR)), lead, []
    for i, line in enumerate(spec["lines"]):
        raw, bounds = speak(i, line, engine, speed_k)
        text = line["text"].strip()
        x = np.abs(np.frombuffer(raw, np.int16).astype(np.float32))
        voiced = np.where(x > 0.012 * 32768)[0]
        v0 = voiced[0] / SR if len(voiced) else 0.0
        v1 = voiced[-1] / SR if len(voiced) else len(raw) / 2 / SR
        a = max(0.0, min(bounds[0][1] - 0.04, v0 - 0.02))
        b = min(len(raw) / 2 / SR, max(bounds[-1][1] + bounds[-1][2] + 0.06, v1 + 0.04))
        raw = raw[int(a * SR) * 2:int(b * SR) * 2]; dur = len(raw) / 2 / SR
        words = [{"w": w, "s": round(cursor + s - a, 3), "e": round(cursor + s - a + d, 3)} for w, s, d in bounds]
        extra = {k: v for k, v in line.items() if k not in ("text", "pause", "speed")}
        out.append({"i": i, "text": text, "start": round(cursor, 3), "end": round(cursor + dur, 3), "words": words, **extra})
        pcm += raw
        gap = float(line.get("pause", PAUSE))
        if i < len(spec["lines"]) - 1:
            pcm += b"\0\0" * int(gap * SR); cursor += dur + gap
        else:
            cursor += dur
    n = sum(len(l["words"]) for l in out)
    return pcm, cursor, out, n


def main():
    engine = "kokoro"
    try:
        kokoro()
    except Exception as e:
        print("Kokoro could not start (", e, "): falling back to the computer's own voice. Fix kit/setup.py and run voice.py again for the real voice.")
        engine = "offline"
    k = 1.0
    for attempt in range(3):
        pcm, end, lines, n = build(engine, k)
        wpm = n / max(1e-3, end) * 60
        print(f"try {attempt + 1}: {end:.2f} s, {n} words, {wpm:.0f} words a minute")
        if engine != "kokoro" or WPM[0] <= wpm <= WPM[1]:
            break
        target = (WPM[0] + WPM[1]) / 2
        k *= target / wpm
    tail = float(spec.get("tail", 0.35))
    with wave.open(os.path.join(story, "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(bytes(pcm) + b"\0\0" * int(tail * SR))
    json.dump({"voice_end": round(end, 3), "video_end": round(end + tail, 3), "engine": engine, "voice": VOICE, "speed_factor": round(k, 3),
               "words_per_minute": round(wpm), "lines": lines}, open(os.path.join(story, "timing.json"), "w", encoding="utf-8"), indent=1)
    print(f"VOICE DONE: {end:.2f} s of speech, video {end + tail:.2f} s, {n} words, {wpm:.0f} wpm, engine {engine}")
    if engine != "kokoro":
        print("WARNING: this is the fallback voice. check.py will flag it.")


main()
