"""voice.py: the narration and its word timings.

    python kit/voice.py STORY                 make STORY/voice.wav from STORY/script.md (free voice), then time every word
    python kit/voice.py STORY --align-only    you already put your own recording in STORY/voice.wav: just time the words
    python kit/voice.py STORY --say-test      speak one test line with the free voice and stop

Free voices, tried in this order (no account, no key, nothing paid):
  1. Kokoro (an open voice model that runs on your computer): pip install kokoro-onnx soundfile, model files from setup.py
  2. Kokoro through the `kokoro` package (needs PyTorch), if that is what you have
  3. Your computer's own voice: Windows (SAPI), macOS (`say`), Linux (`espeak-ng`). Works offline, sounds plainer.
Or record the script yourself on your phone and save it as STORY/voice.wav.

Outputs: STORY/voice.wav, STORY/words.json (whisper words), STORY/timing.json (script words with times, beats, duration).
"""
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import wave

KIT = os.path.dirname(os.path.abspath(__file__))
SAMPLE_LINE = "In 1915, every bullet this pilot fired had to get past his own propeller."


# ---------------------------------------------------------------- script
def read_script(story):
    """script.md -> list of beats [{id, text, words:[{w, key}]}]. One beat per line: [id] text"""
    path = os.path.join(story, "script.md")
    if not os.path.exists(path):
        sys.exit(f"missing {path}")
    beats = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^\s*\[([A-Za-z0-9_\-]+)\]\s*(.+?)\s*$", line)
        if not m:
            continue
        bid, text = m.group(1), m.group(2)
        words = []
        for tok in text.split():
            key = None
            if re.match(r"^\W*\*.+\*\W*$", tok):
                key = "orange"
            elif re.match(r"^\W*\+.+\+\W*$", tok):
                key = "green"
            clean = tok.replace("*", "").replace("+", "")
            words.append({"w": clean, "key": key})
        beats.append({"id": bid, "text": " ".join(w["w"] for w in words), "words": words})
    if not beats:
        sys.exit("script.md has no beat lines. Write one line per beat: [beat_id] the words")
    return beats


def spoken_text(beats):
    return " ".join(b["text"] for b in beats)


# ---------------------------------------------------------------- free voices
def wav_seconds(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def tts_kokoro_onnx(text, out, voice, speed):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    env = json.load(open(os.path.join(KIT, "env.json"), encoding="utf-8")) if os.path.exists(os.path.join(KIT, "env.json")) else {}
    model = env.get("kokoro_model") or os.path.join(KIT, "assets", "kokoro", "kokoro-v1.0.onnx")
    voices = env.get("kokoro_voices") or os.path.join(KIT, "assets", "kokoro", "voices-v1.0.bin")
    if not (os.path.exists(model) and os.path.exists(voices)):
        raise RuntimeError("Kokoro model files not found (run python kit/setup.py)")
    k = Kokoro(model, voices)
    samples, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
    sf.write(out, np.asarray(samples), sr, subtype="PCM_16")


def tts_kokoro_torch(text, out, voice, speed):
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="a")
    chunks = [a for _, _, a in pipe(text, voice=voice, speed=speed)]
    if not chunks:
        raise RuntimeError("Kokoro gave no audio")
    sf.write(out, np.concatenate(chunks), 24000, subtype="PCM_16")


def tts_os(text, out):
    if os.name == "nt":
        ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "$s.Rate = 2; $s.SetOutputToWaveFile($env:MHE_OUT); $s.Speak($env:MHE_TEXT); $s.Dispose()")
        env = dict(os.environ, MHE_OUT=out, MHE_TEXT=text)
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, env=env)
    elif sys.platform == "darwin":
        aiff = out[:-4] + ".aiff"
        subprocess.run(["say", "-r", "200", "-o", aiff, text], check=True)
        ff = _ffmpeg()
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", aiff, out], check=True)
        os.remove(aiff)
    else:
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        if not exe:
            raise RuntimeError("no espeak-ng on this computer (sudo apt install espeak-ng)")
        subprocess.run([exe, "-s", "185", "-w", out, text], check=True)


def make_voice(text, out, voice="am_michael", speed=1.15):
    tried = []
    for name, fn in (("kokoro-onnx", lambda: tts_kokoro_onnx(text, out, voice, speed)),
                     ("kokoro", lambda: tts_kokoro_torch(text, out, voice, speed)),
                     ("computer voice", lambda: tts_os(text, out))):
        try:
            fn()
            if os.path.exists(out) and os.path.getsize(out) > 2000:
                print(f"VOICE: {name}, {wav_seconds(out):.1f} s -> {out}")
                return name
        except Exception as e:  # noqa: BLE001 - try the next free voice
            tried.append(f"{name}: {e}")
    sys.exit("No free voice worked:\n  " + "\n  ".join(tried) + "\nRecord the script yourself and save it as voice.wav in the story folder.")


def _ffmpeg():
    env_p = os.path.join(KIT, "env.json")
    if os.path.exists(env_p):
        ff = json.load(open(env_p, encoding="utf-8")).get("ffmpeg")
        if ff and os.path.exists(ff):
            return ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


def to_wav_mono(src, dst):
    ff = _ffmpeg()
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", dst], check=True)


# ---------------------------------------------------------------- timing
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + num_words(n % 100))
    if 1100 <= n < 2000 and n % 100 != 0:   # years: 1915 -> nineteen fifteen
        return num_words(n // 100) + " " + (num_words(n % 100) if n % 100 >= 10 else "oh " + num_words(n % 100))
    if n < 1000000:
        return num_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + num_words(n % 1000))
    return str(n)


def norm_tokens(word):
    w = word.lower().replace("’", "'")
    w = re.sub(r"[^a-z0-9' ]", " ", w)
    out = []
    for p in w.split():
        if p.isdigit():
            out.extend(num_words(int(p)).split())
        else:
            out.append(p.strip("'"))
    return [o for o in out if o]


def align(beats, whisper_words, voice_len):
    """map every script word to a time, using the whisper words as anchors"""
    script = []  # (beat index, word index, token)
    for bi, b in enumerate(beats):
        for wi, w in enumerate(b["words"]):
            for tok in norm_tokens(w["w"]) or ["_"]:
                script.append((bi, wi, tok))
    hyp = []
    for k, w in enumerate(whisper_words):
        for tok in norm_tokens(w["word"]) or ["_"]:
            hyp.append((k, tok))
    sm = difflib.SequenceMatcher(a=[s[2] for s in script], b=[h[1] for h in hyp], autojunk=False)
    t_of = {}
    for blk in sm.get_matching_blocks():
        for j in range(blk.size):
            si = blk.a + j
            k = hyp[blk.b + j][0]
            key = (script[si][0], script[si][1])
            ww = whisper_words[k]
            if key not in t_of:
                t_of[key] = [ww["start"], ww["end"]]
            else:
                t_of[key][1] = ww["end"]
    flat = [(bi, wi) for bi, b in enumerate(beats) for wi in range(len(b["words"]))]
    known = [i for i, key in enumerate(flat) if key in t_of]
    matched = len(known)
    if not known:
        sys.exit("could not match the voice to the script: check that voice.wav reads script.md")
    times = []
    for i, key in enumerate(flat):
        if key in t_of:
            times.append(tuple(t_of[key]))
            continue
        prev = max([k for k in known if k < i], default=None)
        nxt = min([k for k in known if k > i], default=None)
        t0 = t_of[flat[prev]][1] if prev is not None else 0.0
        t1 = t_of[flat[nxt]][0] if nxt is not None else voice_len
        a = (i - (prev if prev is not None else -1)) / ((nxt if nxt is not None else len(flat)) - (prev if prev is not None else -1))
        ts = t0 + (t1 - t0) * a
        times.append((ts, min(t1, ts + 0.25)))
    out_words = []
    for (bi, wi), (s, e) in zip(flat, times):
        w = beats[bi]["words"][wi]
        out_words.append({"w": w["w"], "key": w["key"], "beat": beats[bi]["id"], "start": round(s, 3), "end": round(e, 3)})
    # keep times increasing
    for i in range(1, len(out_words)):
        if out_words[i]["start"] < out_words[i - 1]["start"]:
            out_words[i]["start"] = out_words[i - 1]["start"]
        if out_words[i]["end"] < out_words[i]["start"]:
            out_words[i]["end"] = out_words[i]["start"]
    return out_words, matched / max(1, len(flat))


def build_timing(story, beats, words, voice_len, tail=0.8):
    beat_rows = []
    for b in beats:
        ws = [w for w in words if w["beat"] == b["id"]]
        beat_rows.append({"id": b["id"], "text": b["text"], "start": ws[0]["start"], "speech_end": ws[-1]["end"]})
    for i, b in enumerate(beat_rows):
        b["start"] = round(0.0 if i == 0 else max(0.0, b["start"] - 0.12), 3)
    duration = round(max(voice_len, words[-1]["end"]) + tail, 3)
    for i, b in enumerate(beat_rows):
        b["end"] = beat_rows[i + 1]["start"] if i + 1 < len(beat_rows) else duration
    timing = {"duration": duration, "voice_seconds": round(voice_len, 3), "beats": beat_rows, "words": words}
    json.dump(timing, open(os.path.join(story, "timing.json"), "w", encoding="utf-8"), indent=1)
    return timing


def whisper_words(wav, model_size="small.en"):
    import numpy as np
    from faster_whisper import WhisperModel
    # decode with ffmpeg ourselves (16 kHz mono float), so whisper never needs its own audio decoder
    raw = subprocess.run([_ffmpeg(), "-loglevel", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, word_timestamps=True, language="en")
    out = []
    for seg in segs:
        for w in seg.words or []:
            out.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    return out


def tighten(wav, words, max_pause):
    """shorten every pause between words that is longer than max_pause seconds (the format talks fast, with short breaths).
    The original is kept as voice_untightened.wav. Returns True if anything changed."""
    import numpy as np
    with wave.open(wav, "rb") as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, ch)
    # Whisper sometimes squeezes a word to zero length (start == end) and leaves its sound inside the "gap" before it.
    # So a gap is only cut where the audio itself is quiet: 10 ms frames under 3% of the loud speech level.
    hop = max(1, int(0.01 * sr))
    mono = pcm.astype(np.float32).mean(axis=1)
    nfr = len(mono) // hop
    rms = np.sqrt((mono[:nfr * hop].reshape(nfr, hop) ** 2).mean(axis=1) + 1e-9)
    thr = max(30.0, 0.03 * float(np.percentile(rms, 95)))
    quiet = rms < thr
    cuts = []
    for a, b in zip(words, words[1:]):
        if b["start"] - a["end"] <= max_pause + 0.02:
            continue
        f0, f1 = int(a["end"] * sr / hop), min(nfr, int(b["start"] * sr / hop))
        best, run_start = (0, 0), None
        for f in range(f0, f1 + 1):
            if f < f1 and quiet[f]:
                run_start = f if run_start is None else run_start
            elif run_start is not None:
                if f - run_start > best[1] - best[0]:
                    best = (run_start, f)
                run_start = None
        q0, q1 = best[0] * hop / sr, best[1] * hop / sr
        if q1 - q0 > max_pause + 0.02:
            cuts.append((int((q0 + max_pause * 0.5) * sr), int((q1 - max_pause * 0.5) * sr)))
    if not cuts:
        return False
    shutil.copyfile(wav, wav[:-4] + "_untightened.wav")
    parts, pos, fade = [], 0, int(0.008 * sr)
    for (c0, c1) in cuts:
        seg = pcm[pos:c0].astype(np.float32)
        if len(seg) > 2 * fade:
            seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
            if pos:
                seg[:fade] *= np.linspace(0, 1, fade)[:, None]
        parts.append(seg)
        pos = c1
    tail = pcm[pos:].astype(np.float32)
    if len(tail) > fade:
        tail[:fade] *= np.linspace(0, 1, fade)[:, None]
    parts.append(tail)
    out = np.clip(np.concatenate(parts), -32768, 32767).astype(np.int16)
    with wave.open(wav, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(sw); w.setframerate(sr); w.writeframes(out.tobytes())
    print(f"TIGHTENED: {len(cuts)} pauses cut to {max_pause:.2f} s, {sum(c1 - c0 for c0, c1 in cuts) / sr:.1f} s shorter")
    return True


def main():
    ap = argparse.ArgumentParser(description="Narration + word timings for one story folder.")
    ap.add_argument("--max-pause", type=float, default=0.3, help="longest pause kept between words, seconds (0 = keep all pauses)")
    ap.add_argument("story")
    ap.add_argument("--align-only", action="store_true", help="use the voice.wav already in the story folder")
    ap.add_argument("--voice", default="am_michael", help="Kokoro voice (am_michael, am_liam, am_puck, bm_george, ...)")
    ap.add_argument("--speed", type=float, default=1.15, help="Kokoro speed; the format runs at about 190-220 words a minute")
    ap.add_argument("--say-test", action="store_true")
    ap.add_argument("--whisper", default="small.en")
    a = ap.parse_args()
    story = os.path.abspath(a.story)
    os.makedirs(story, exist_ok=True)
    wav = os.path.join(story, "voice.wav")
    if a.say_test:
        make_voice(SAMPLE_LINE, os.path.join(story, "voice_test.wav"), a.voice, a.speed)
        return
    beats = read_script(story)
    if not os.path.exists(wav):
        for ext in (".mp3", ".m4a", ".aac", ".ogg", ".flac"):
            alt = os.path.join(story, "voice" + ext)
            if os.path.exists(alt):
                to_wav_mono(alt, wav)
                break
    if not os.path.exists(wav):
        if a.align_only:
            sys.exit(f"--align-only but {wav} is missing")
        make_voice(spoken_text(beats), wav, a.voice, a.speed)
    ww = whisper_words(wav, a.whisper)
    if a.max_pause > 0 and not os.path.exists(wav[:-4] + "_untightened.wav") and tighten(wav, ww, a.max_pause):
        ww = whisper_words(wav, a.whisper)
    vlen = wav_seconds(wav)
    json.dump(ww, open(os.path.join(story, "words.json"), "w", encoding="utf-8"), indent=1)
    words, score = align(beats, ww, vlen)
    t = build_timing(story, beats, words, vlen)
    n = len(words)
    wpm = n / max(1e-6, (words[-1]["end"] - words[0]["start"])) * 60
    print(f"TIMING: {n} words, {wpm:.0f} words a minute, voice {vlen:.1f} s, video {t['duration']:.1f} s, matched {score:.0%} of the script words")
    if score < 0.85:
        print("WARNING: under 85% of the script matched the voice. Listen to voice.wav: a line may be missing or misread.")
    if not 55 <= t["duration"] <= 80:
        print(f"WARNING: the video would be {t['duration']:.1f} s. The format runs 60-75 s: trim or add a beat, or change --speed.")
    for b in t["beats"]:
        print(f"  {b['start']:6.2f}-{b['end']:6.2f}  [{b['id']}] {b['text'][:70]}")


if __name__ == "__main__":
    main()
