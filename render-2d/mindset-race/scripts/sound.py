"""sound.py: the soundtrack, from files you bring: one music track + short effects -> build/mix.wav.

    python sound.py <story folder>            music + effects -> build/mix.wav, then encode.py uses it
    python sound.py <story folder> --list     which effect plays when, and which files are missing (changes nothing)
    python sound.py <story folder> --fx-only  effects without music
    python sound.py <story folder> --music path/to/track.mp3 [--music-gain -2] [--fx-gain -4] [--lufs -14]

Where the files go (any of .mp3 .wav .m4a .ogg .flac):
  music       <story>/music.mp3, or --music PATH. Looped or cut to the video's length, faded out over the last 0.8 s.
  effects     <story>/sounds/<cue>.mp3 first, then the kit's sounds/<cue>.mp3.

The effects are placed by the story's own events (cue names in brackets):
  fx crack [crack]   fx splash [splash]   fx shatter or poof [shatter]   fx flash [win]
  fall, fall_through, knocked, fx impact or dust [thud]   evolve [whoosh]   glow on [zap]   rank [ding]
Add your own with "sounds": [{"t": 12.4, "cue": "bell", "gain": -6}] in story.json, and switch the automatic
ones off with "auto_sfx": false. A missing file is skipped with a note: the video still renders.
No sound is made in code here: the kit only places and mixes the files you bring (sounds/README.md says
where free ones come from).
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SKILL, ffmpeg, load_story, build_dir, read_story_js, run_ff  # noqa: E402

SR = 48000
EXTS = (".mp3", ".wav", ".m4a", ".ogg", ".flac")


def cues(st):
    out = []
    for L in st["lanes"]:
        for e in L["events"]:
            t, fx, do = e["t"], e.get("fx"), e.get("do")
            if fx == "crack":
                out.append((t, "crack", 0))
            elif fx == "splash":
                out.append((t, "splash", 0))
            elif fx in ("shatter", "poof"):
                out.append((t, "shatter", 0))
            elif fx == "flash":
                out.append((t, "win", 0))
            elif fx in ("impact", "dust") or do in ("fall", "fall_through", "knocked"):
                out.append((t + (0.25 if do == "fall" else 0), "thud", -2))
            if e.get("evolve"):
                out.append((t, "whoosh", 0))
            if e.get("glow") is True:
                out.append((t, "zap", -4))
            if e.get("rank"):
                out.append((t, "ding", -3))
    out.sort()
    # the same cue twice within 0.3 s plays once
    keep = []
    for c in out:
        if not any(k[1] == c[1] and abs(k[0] - c[0]) < 0.3 for k in keep):
            keep.append(c)
    return keep


def find(name, folder):
    for d in (os.path.join(folder, "sounds"), os.path.join(SKILL, "sounds")):
        for x in EXTS:
            p = os.path.join(d, name + x)
            if os.path.exists(p):
                return p
    return None


def decode(path):
    import numpy as np
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--fx-only", action="store_true")
    ap.add_argument("--music", default=None)
    ap.add_argument("--music-gain", type=float, default=-2.0)
    ap.add_argument("--fx-gain", type=float, default=-4.0)
    ap.add_argument("--lufs", type=float, default=-14.0)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_story(folder)
    st = read_story_js(folder)
    dur = st["duration"]
    cl = cues(st) if S.get("auto_sfx", True) else []
    cl += [(c["t"], c["cue"], c.get("gain", 0)) for c in S.get("sounds", [])]
    cl.sort()
    music = None if a.fx_only else (os.path.abspath(a.music) if a.music else next(
        (os.path.join(folder, "music" + x) for x in EXTS if os.path.exists(os.path.join(folder, "music" + x))), None))
    print("music: %s" % (music or "none (put music.mp3 in the story folder or pass --music)"))
    missing = sorted({c for _, c, _ in cl if not find(c, folder)})
    for t, c, g in cl:
        print("  %6.2f  %-8s %s" % (t, c, find(c, folder) or "MISSING sounds/%s.mp3 (skipped)" % c))
    if a.list:
        return
    import numpy as np
    n = int(round(dur * SR))
    mix = np.zeros((n, 2), dtype=np.float32)
    used = 0
    if music:
        m = decode(music)
        if len(m) == 0:
            sys.exit("could not read " + music)
        reps = int(np.ceil(n / len(m)))
        m = np.tile(m, (reps, 1))[:n]
        f = int(0.8 * SR)
        m[-f:] *= np.linspace(1, 0, f)[:, None]
        m[:int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))[:, None]
        mix += m * 10 ** (a.music_gain / 20)
        used += 1
    cache = {}
    for t, c, g in cl:
        p = find(c, folder)
        if not p:
            continue
        if p not in cache:
            cache[p] = decode(p)
        x = cache[p] * 10 ** ((a.fx_gain + g) / 20)
        i = int(t * SR)
        if i >= n:
            continue
        k = min(len(x), n - i)
        mix[i:i + k] += x[:k]
        used += 1
    B = build_dir(folder)
    out = os.path.join(B, "mix.wav")
    if not used:
        if os.path.exists(out):
            os.remove(out)
        print("no music and no effect files: encode.py will make a silent video. Add music.mp3 or sounds/<cue>.mp3 for sound.")
        return
    tmp = os.path.join(B, "mix_raw.f32")
    mix.astype(np.float32).tofile(tmp)
    run_ff(["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", tmp, "-af", "loudnorm=I=%.1f:TP=-1.5:LRA=11,aresample=%d" % (a.lufs, SR),
            "-c:a", "pcm_s16le", out])
    os.remove(tmp)
    print("mix: %s (%d sounds placed, loudness about %.0f LUFS)%s" % (out, used, a.lufs,
          "; missing cues: " + ", ".join(missing) if missing else ""))


if __name__ == "__main__":
    main()
