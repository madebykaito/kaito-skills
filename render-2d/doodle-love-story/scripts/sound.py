"""sound.py: put the sound together from files you bring (the kit makes no sound itself).

    python sound.py <story folder>                  music + effects -> build/mix.wav (encode.py uses it)
    python sound.py <story folder> --effects-only   just the effects on their cue times -> build/effects.wav
    python sound.py <story folder> --list           print the cues and which file each one uses

Where the files go (any of .mp3 .wav .ogg .m4a .flac):
  <story folder>/music.mp3            the music bed (light, cute, under the whole video). Trimmed to the video's length
                                      and faded out at the end. Loops if it's too short.
  <story folder>/sounds/<name>.mp3    one file per effect name. plan.py writes the cues to build/cues.json:
                                      pop (every bubble), whoosh (fly, throw), thud (fall), bonk (burst), paper (papers),
                                      sparkle (sparkle, hearts), boing (hop), plus any name you cue yourself in a
                                      shot's "sfx": [{"at": 0.4, "name": "door"}].
                                      Variants: pop_1.mp3, pop_2.mp3 ... are used in turn, so repeats don't sound the same.
A missing file is skipped with a note. With no files at all the video is silent, which is fine for a test.
See sounds/README.md for where to get free sounds and how they should sound.
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_compiled, build_dir, run_ff, media_duration  # noqa: E402

EXT = (".mp3", ".wav", ".ogg", ".m4a", ".flac")


def find_variants(folder, name):
    d = os.path.join(folder, "sounds")
    out = []
    for e in EXT:
        out += glob.glob(os.path.join(d, name + e)) + glob.glob(os.path.join(d, name + "_*" + e))
    return sorted(set(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--effects-only", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--music-db", type=float, default=-17.0, help="music level under the effects, in dB (default -17)")
    ap.add_argument("--lufs", type=float, default=-16.0, help="final loudness (the format sits near -16.5)")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    S = load_compiled(folder)
    B = build_dir(folder)
    dur = S["duration"]
    cues = json.load(open(os.path.join(B, "cues.json"), encoding="utf-8"))
    used, missing, turn = [], set(), {}
    for c in cues:
        vs = find_variants(folder, c["name"])
        if not vs:
            missing.add(c["name"])
            continue
        k = turn.get(c["name"], 0)
        turn[c["name"]] = k + 1
        used.append((c["t"], vs[k % len(vs)], c.get("gain", 0)))
    if a.list:
        for t, f, gdb in used:
            print("%6.2f s  %-40s %+.0f dB" % (t, os.path.basename(f), gdb))
    if missing:
        print("no file for: %s (put them in %s)" % (", ".join(sorted(missing)), os.path.join(folder, "sounds")))
    music = None if a.effects_only else next((p for e in EXT for p in [os.path.join(folder, "music" + e)] if os.path.exists(p)), None)
    if not used and not music:
        print("no music and no effect files: the video will be silent (that's fine for a test)")
        return
    if a.list:
        return
    inputs, parts = [], []
    for i, (t, f, gdb) in enumerate(used):
        inputs += ["-i", f]
        ms = int(round(t * 1000))
        parts.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,volume=%.1fdB,adelay=%d|%d[e%d]" % (i, gdb, ms, ms, i))
    labels = "".join("[e%d]" % i for i in range(len(used)))
    out_eff = os.path.join(B, "effects.wav")
    if used:
        fc = ";".join(parts) + ";%samix=inputs=%d:normalize=0:duration=longest,apad,atrim=0:%.3f[fx]" % (labels, len(used), dur) \
            if len(used) > 1 else parts[0] + ";[e0]apad,atrim=0:%.3f[fx]" % dur
    if a.effects_only:
        run_ff(inputs + ["-filter_complex", fc, "-map", "[fx]", "-ar", "48000", "-ac", "2", out_eff])
        print("effects: %s (%d cues, %.1f s)" % (out_eff, len(used), media_duration(out_eff)))
        return
    out = os.path.join(B, "mix.wav")
    if music:
        mi = len(used)
        inputs += ["-stream_loop", "-1", "-i", music]
        fade = max(0.0, dur - 1.2)
        mus = "[%d:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:%.3f,afade=t=in:d=0.15,afade=t=out:st=%.3f:d=1.2,volume=%.1fdB[mu]" % (mi, dur, fade, a.music_db)
        if used:
            fc = fc + ";" + mus + ";[fx][mu]amix=inputs=2:normalize=0:duration=first[m]"
        else:
            fc = mus + ";[mu]apad,atrim=0:%.3f[m]" % dur
    else:
        fc = fc + ";[fx]anull[m]"
    fc += ";[m]loudnorm=I=%.1f:TP=-1.0:LRA=11[out]" % a.lufs
    run_ff(inputs + ["-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", out])
    print("mix: %s (%s, %d effect cues, %.1f s)" % (out, "music + effects" if music else "effects only", len(used), media_duration(out)))


if __name__ == "__main__":
    main()
