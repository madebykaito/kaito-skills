#!/usr/bin/env python3
"""The sound, made in code: a calm, punchy beat (soft kick, hats, sub bass, minor pluck chords) + effects on the beats.
$0 and nothing to license. Posting on TikTok / Instagram? Post it with this bed, or mute it and add a trending sound in
the app (the reference account posts with trending audio).

  python3 music.py --dur 16 --out audio.wav [--events events.json] [--bpm 100] [--seed 3]

events.json = [{"t": 2.0, "type": "tick"}, ...]   types:
  tick   soft click (each new week)        pop  small blip (a verdict line / chip lands)
  whoosh short air sweep (verdict)         rep  a tiny low thump (optional, per rep)
"""
import argparse
import json
import subprocess

import numpy as np

SR = 44100
NOTES = {n: i for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def hz(n, o):
    return 440.0 * 2 ** ((NOTES[n] + 12 * (o + 1) - 69) / 12)


def lp(x, cut):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / cut) ** 4), len(x))


def bed(dur, bpm, seed):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    beat = 60 / bpm
    bar = 4 * beat
    prog = [('A', [0, 3, 7, 10]), ('F', [0, 4, 7, 11]), ('C', [0, 4, 7, 11]), ('G', [0, 4, 7, 10])]
    out = np.zeros(n)
    # plucked chords on the off-beats (soft, low-passed)
    pl = np.zeros(n)
    for k in range(int(dur / (beat / 2)) + 1):
        st = k * beat / 2
        if k % 2 == 0 and k % 8 not in (0,):
            continue
        root, sh = prog[int(st // bar) % 4]
        s0 = int(st * SR)
        e0 = min(n, s0 + int(0.5 * SR))
        if s0 >= n:
            break
        tt = t[s0:e0] - st
        for iv in sh:
            f = hz(root, 4) * 2 ** (iv / 12)
            pl[s0:e0] += 0.035 * np.sin(2 * np.pi * f * tt + 0.6 * np.sin(2 * np.pi * f * 2 * tt)) * np.exp(-tt * 7)
    out += lp(pl, 2600)
    # sub bass: root on 1 and the "and" of 2
    bs = np.zeros(n)
    for b in range(int(dur / bar) + 1):
        root, _ = prog[b % 4]
        for off, ln in ((0, 1.4), (1.5, 0.45), (2.5, 1.2)):
            st = b * bar + off * beat
            s0, e0 = int(st * SR), min(n, int((st + ln * beat) * SR))
            if s0 >= n:
                continue
            tt = t[s0:e0] - st
            env = np.minimum(1, tt / 0.01) * np.exp(-tt * 1.6)
            bs[s0:e0] += 0.16 * np.sin(2 * np.pi * hz(root, 1) * tt) * env
    out += bs
    # soft kick on 1 and 3, snap/clap on 2 and 4, hats on 8ths
    for k in range(int(dur / beat) + 1):
        st = k * beat
        s0 = int(st * SR)
        if s0 >= n:
            break
        if k % 2 == 0:
            e0 = min(n, s0 + int(0.3 * SR))
            tt = t[s0:e0] - st
            out[s0:e0] += 0.32 * np.sin(2 * np.pi * (48 + 95 * np.exp(-tt * 28)) * tt) * np.exp(-tt * 9)
        else:
            e0 = min(n, s0 + int(0.18 * SR))
            tt = t[s0:e0] - st
            nz = rng.standard_normal(e0 - s0)
            out[s0:e0] += 0.07 * (nz - lp(nz, 1400)) * np.exp(-tt * 26)
    for k in range(int(dur / (beat / 2)) + 1):
        st = k * beat / 2 + (0.012 if k % 2 else 0)
        s0 = int(st * SR)
        e0 = min(n, s0 + int(0.05 * SR))
        if s0 >= n:
            break
        tt = t[s0:e0] - st
        nz = rng.standard_normal(e0 - s0)
        out[s0:e0] += (0.022 if k % 2 else 0.014) * (nz - lp(nz, 7000)) * np.exp(-tt * 70)
    out *= np.minimum(1, t / 0.08) * np.minimum(1, np.maximum(0, (dur - t) / 0.35))
    return out


def sfx(kind, rng):
    if kind == 'tick':
        n = int(0.05 * SR)
        tt = np.arange(n) / SR
        x = rng.standard_normal(n) * np.exp(-tt * 110)
        return 0.16 * (x - lp(x, 2500)) + 0.05 * np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 80)
    if kind == 'pop':
        n = int(0.25 * SR)
        tt = np.arange(n) / SR
        f = 880 + 500 * np.exp(-tt * 30)
        return 0.12 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 18)
    if kind == 'whoosh':
        n = int(0.6 * SR)
        tt = np.arange(n) / SR
        x = rng.standard_normal(n)
        env = np.sin(np.pi * np.clip(tt / 0.6, 0, 1)) ** 2
        return 0.10 * lp(x, 1800) * env
    if kind == 'rep':
        n = int(0.12 * SR)
        tt = np.arange(n) / SR
        return 0.10 * np.sin(2 * np.pi * (70 + 40 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 30)
    raise SystemExit(f'unknown sound {kind}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dur', type=float, required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--events')
    ap.add_argument('--bpm', type=float, default=100)
    ap.add_argument('--seed', type=int, default=3)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    mix = bed(a.dur, a.bpm, a.seed)
    if a.events:
        for ev in json.load(open(a.events)):
            x = sfx(ev['type'], rng) * ev.get('gain', 1.0)
            s = int(ev['t'] * SR)
            if s >= len(mix):
                continue
            e = min(len(mix), s + len(x))
            mix[s:e] += x[:e - s]
    mix = mix / max(1e-6, np.abs(mix).max()) * 0.84
    st = np.stack([mix, np.roll(mix, 9)], 1)
    raw = (st * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', a.out],
                   input=raw, check=True)
    print(a.out)


if __name__ == '__main__':
    main()
