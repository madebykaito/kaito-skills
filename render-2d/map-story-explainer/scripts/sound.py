"""sound.py: the soundtrack (build/mix.wav): voice + sound effects + a quiet music bed, mastered to about -14 LUFS.

    python sound.py <story folder>                       voice + effects + music (whatever exists)
    python sound.py <story folder> --no-music --no-sfx   voice only
    python sound.py <story folder> --fx-only             just the effects track (build/fx.wav), to mix elsewhere
    python sound.py <story folder> --make-sfx            optional: make the missing effects with ElevenLabs (needs ELEVENLABS_API_KEY)
    python sound.py <story folder> --make-music          optional: make a music bed with ElevenLabs (needs ELEVENLABS_API_KEY)

Where sounds come from (nothing is generated in code):
  build/voice.wav                        from voice.py
  <story>/sounds/<name>.mp3 or .wav      effects, named as in build/sfx_cues.json (paper_drop, marker, ...)
  <kit>/sounds/<name>.mp3 or .wav        effects shared by every story
  <story>/music.mp3 (or .wav)            the music bed: any track you have the rights to
A missing effect is skipped and listed. Music is ducked under the voice.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SKILL, load_story, build_dir, ffmpeg, run_ff  # noqa: E402

import numpy as np  # noqa: E402

SR = 48000
SFX_PROMPTS = {
    "paper_drop": ("small paper cut-outs dropped onto a wooden desk, soft quick paper taps, close and dry", 0.8),
    "marker": ("felt-tip marker writing a short word on paper, quick scribble, close and dry", 0.9),
    "paper_slide": ("a sheet of newspaper sliding across a table, short paper swish", 0.8),
    "pen_circle": ("pencil quickly drawing a circle on paper, short scratch", 0.7),
    "sticker": ("a paper sticker slapped onto a paper map, soft single tap", 0.5),
    "typewriter": ("old typewriter, a few quick key strikes, close and dry, no bell", 1.0),
    "stamp": ("rubber stamp pressed hard onto paper on a desk, single thud", 0.6),
    "crowd": ("large excited crowd murmuring at night outdoors, distant cheering, no words", 2.5),
    "gate": ("metal barrier gate creaking open slowly, outdoor", 1.6),
}


def read(path, sr=SR):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    if r.returncode:
        sys.exit("could not read " + path)
    return np.frombuffer(r.stdout, np.float32).copy()


def write(path, x, sr=SR):
    import wave
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def find_sound(folder, name):
    for d in (os.path.join(folder, "sounds"), os.path.join(SKILL, "sounds")):
        for ext in (".wav", ".mp3", ".ogg", ".flac"):
            p = os.path.join(d, name + ext)
            if os.path.exists(p):
                return p
    return None


def eleven(path_out, url, body):
    import urllib.request
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY isn't set. Effects and music are optional: skip them with --no-sfx / --no-music, or add your own files.")
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        open(path_out, "wb").write(r.read())


def db(x):
    return 10 ** (x / 20)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--fx-only", action="store_true")
    ap.add_argument("--make-sfx", action="store_true")
    ap.add_argument("--make-music", action="store_true")
    ap.add_argument("--music-prompt", default="slow curious documentary underscore, soft pizzicato strings, low piano notes, light ticking percussion, "
                    "subtle tension, sparse, no vocals")
    ap.add_argument("--music-db", type=float, default=-21, help="music level under the voice (dB)")
    ap.add_argument("--sfx-db", type=float, default=-14, help="effects level (dB)")
    ap.add_argument("--lufs", type=float, default=-14)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_story(folder)
    B = build_dir(folder)
    cues_p = os.path.join(B, "sfx_cues.json")
    cues = json.load(open(cues_p, encoding="utf-8")) if os.path.exists(cues_p) else []
    js = open(os.path.join(B, "story.js"), encoding="utf-8").read()
    dur = json.loads(js[js.index("=") + 1:].rstrip().rstrip(";"))["duration"]
    n = int(dur * SR)

    if a.make_sfx:
        os.makedirs(os.path.join(folder, "sounds"), exist_ok=True)
        used = sorted({c["sfx"] for c in cues})
        for name in used:
            if find_sound(folder, name):
                continue
            prompt, secs = SFX_PROMPTS.get(name, (name.replace("_", " "), 1.0))
            out = os.path.join(folder, "sounds", name + ".mp3")
            eleven(out, "https://api.elevenlabs.io/v1/sound-generation", {"text": prompt, "duration_seconds": secs, "prompt_influence": 0.4,
                                                                                    "model_id": "eleven_text_to_sound_v3"})
            print("made", out, "(%.1f s, about %d credits)" % (secs, secs * 40))
    if a.make_music:
        out = os.path.join(folder, "music.mp3")
        eleven(out, "https://api.elevenlabs.io/v1/music", {"prompt": a.music_prompt, "music_length_ms": int((dur + 2) * 1000),
                                                                      "model_id": "music_v2_5", "force_instrumental": True})
        print("made", out, "(about %d credits)" % ((dur + 2) * 15))

    # effects track
    fx = np.zeros(n + SR * 3, np.float32)
    missing, placed, last = set(), 0, {}
    if not a.no_sfx:
        cache = {}
        for c in cues:
            name = c["sfx"]
            if c["t"] - last.get(name, -9) < 0.35:
                continue
            p = find_sound(folder, name)
            if not p:
                missing.add(name)
                continue
            if p not in cache:
                x = read(p)
                pk = np.max(np.abs(x)) or 1
                cache[p] = x / pk
            x = cache[p] * db(a.sfx_db + c.get("gain", 0))
            i = int(c["t"] * SR)
            fx[i:i + len(x)] += x[: len(fx) - i]
            last[name] = c["t"]
            placed += 1
    fx = fx[:n]
    if a.fx_only:
        write(os.path.join(B, "fx.wav"), fx)
        print("effects track: %d placed%s -> build/fx.wav" % (placed, (", missing: " + ", ".join(sorted(missing))) if missing else ""))
        return

    vp = os.path.join(B, "voice.wav")
    voice = read(vp)[:n] if os.path.exists(vp) else np.zeros(n, np.float32)
    voice = np.pad(voice, (0, n - len(voice)))
    music = np.zeros(n, np.float32)
    mp = next((os.path.join(folder, f) for f in ("music.mp3", "music.wav", "music.m4a", "music.ogg") if os.path.exists(os.path.join(folder, f))), None)
    if mp and not a.no_music:
        m = read(mp)
        m = m / (np.sqrt(np.mean(m ** 2)) or 1) * 0.1
        if len(m) < n:
            m = np.tile(m, n // len(m) + 1)
        music = m[:n].copy()
        fade_in, fade_out = int(0.8 * SR), int(2.0 * SR)
        music[:fade_in] *= np.linspace(0, 1, fade_in)
        music[-fade_out:] *= np.linspace(1, 0, fade_out)
        # duck under the voice: a slow envelope of the voice pulls the music down about 6 dB
        hop = 480
        env = np.sqrt(np.convolve(voice[: n // hop * hop].reshape(-1, hop).__pow__(2).mean(1), np.ones(25) / 25, "same"))
        env = env / (env.max() or 1)
        g = 1 - 0.5 * np.clip(env * 3, 0, 1)
        g = np.repeat(g, hop)
        g = np.pad(g, (0, n - len(g)), constant_values=1)
        music *= g * db(a.music_db + 20)
    mix = voice * 0.7 + fx + music
    raw = os.path.join(B, "mix_raw.wav")
    write(raw, mix / max(1.0, float(np.max(np.abs(mix)))))
    out = os.path.join(B, "mix.wav")
    # two-pass loudness to the target
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", raw, "-af", "loudnorm=I=%g:TP=-1.5:LRA=11:print_format=json" % a.lufs, "-f", "null", "-"],
                       capture_output=True, text=True)
    meas = json.loads(r.stderr[r.stderr.rindex("{"): r.stderr.rindex("}") + 1])
    run_ff(["-i", raw, "-af", "loudnorm=I=%g:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true"
            % (a.lufs, meas["input_i"], meas["input_tp"], meas["input_lra"], meas["input_thresh"], meas["target_offset"]), "-ar", "48000", out])
    print("mix: voice%s%s, %.1f s, -> build/mix.wav (about %g LUFS)" % (
        ", music" if mp and not a.no_music else "", ", %d effects" % placed if placed else "", dur, a.lufs))
    if missing:
        print("effects not found (skipped): " + ", ".join(sorted(missing)) + ". Add files to <story>/sounds/, or run with --make-sfx, or --no-sfx.")


if __name__ == "__main__":
    main()
