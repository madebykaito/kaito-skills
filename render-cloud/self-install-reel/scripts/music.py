#!/usr/bin/env python3
"""A free music bed, synthesized on your computer (no license to worry about, $0).

  python3 music.py --dur 33.4 --mood calm --out music.wav [--bpm 72] [--seed 3]

Moods:
  calm     soft piano arpeggios over a warm pad (math / science explainers, story intros)
  wonder   slower, open chords, more reverb (space, nature, "imagine..." videos)
  upbeat   brighter plucks on every eighth note (business, tech, list videos)
  tension  low minor pad + slow pulses (mystery, true story, "what happened next")
Faceless explainer channels keep music 18-25 dB under the voice; mix.py does that for you.
If the channel uses a known track, don't copy it: pick the mood that matches and use this, or a free track
you are allowed to post (YouTube Audio Library, Pixabay Music).
"""
import argparse, subprocess

import numpy as np

SR = 44100
NOTE = {n: i for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def hz(name, octave):
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)


MOODS = {
    'calm': dict(chords=[('A', 'm'), ('F', ''), ('C', ''), ('G', '')], beats=4, bpm=72, arp=1, bright=0.8, pad=0.35, verb=2.2),
    'wonder': dict(chords=[('C', 'maj7'), ('F', 'maj7'), ('A', 'm7'), ('G', 'sus2')], beats=4, bpm=60, arp=1, bright=0.7, pad=0.45, verb=3.2),
    'upbeat': dict(chords=[('C', ''), ('G', ''), ('A', 'm'), ('F', '')], beats=4, bpm=104, arp=2, bright=1.1, pad=0.25, verb=1.4),
    'tension': dict(chords=[('D', 'm'), ('A#', ''), ('F', ''), ('A', 'm')], beats=4, bpm=64, arp=0.5, bright=0.6, pad=0.55, verb=2.6),
}
SHAPES = {'': [0, 4, 7], 'm': [0, 3, 7], 'maj7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10], 'sus2': [0, 2, 7]}


def piano(f, dur, bright):
    t = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(t)
    for n in range(1, 7):
        x += (1 / n ** 1.6) * np.sin(2 * np.pi * f * n * (1 + 0.0004 * n * n) * t) * np.exp(-t * (1.6 + n * 1.1 / bright))
    att = np.minimum(1, t / 0.006)
    return x * att


def pad(freqs, dur):
    t = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(t)
    for f in freqs:
        for d in (-0.15, 0.15):
            x += np.sin(2 * np.pi * (f + d) * t) + 0.25 * np.sin(2 * np.pi * 2 * (f + d) * t)
    env = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.2).clip(0)
    return x * env / len(freqs)


def reverb(x, secs, seed):
    rng = np.random.default_rng(seed)
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / secs)
    ir[0] = 1.0
    L = len(x) + n
    nfft = 1 << (L - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir / np.sqrt((ir ** 2).sum()), nfft), nfft)[:len(x)]
    return 0.65 * x + 0.35 * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dur', type=float, required=True)
    ap.add_argument('--mood', default='calm', choices=list(MOODS))
    ap.add_argument('--bpm', type=float)
    ap.add_argument('--seed', type=int, default=3)
    ap.add_argument('--out', default='music.wav')
    a = ap.parse_args()
    m = MOODS[a.mood]
    bpm = a.bpm or m['bpm']
    beat = 60 / bpm
    bar = beat * m['beats']
    N = int((a.dur + 4) * SR)
    mix = np.zeros(N)
    rng = np.random.default_rng(a.seed)
    t = 0.0
    k = 0
    while t < a.dur + 1:
        root, shape = m['chords'][k % len(m['chords'])]
        r = hz(root, 3)
        tones = [r * 2 ** (s / 12) for s in SHAPES[shape]]
        p = pad([f / 2 for f in tones], bar + 1.5) * m['pad']
        i0 = int(t * SR)
        mix[i0:i0 + len(p)] += p[:N - i0]
        step = beat / m['arp']
        seq = tones + [tones[0] * 2] + tones[1:][::-1]
        for j in range(int(m['beats'] * m['arp'])):
            f = seq[j % len(seq)] * (2 if rng.random() < 0.35 else 1)
            note = piano(f, 2.5, m['bright']) * (0.55 + 0.25 * rng.random())
            j0 = int((t + j * step + rng.normal(0, 0.006)) * SR)
            if 0 <= j0 < N:
                mix[j0:j0 + len(note)] += note[:N - j0]
        t += bar
        k += 1
    mix = mix[:int(a.dur * SR)]
    left, right = reverb(mix, m['verb'], a.seed), reverb(mix, m['verb'], a.seed + 1)
    st = np.stack([left, right], 1)
    fade = int(1.5 * SR)
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    st[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))[:, None]
    st = st / (np.abs(st).max() + 1e-9) * 0.5
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', a.out], input=st.astype(np.float32).tobytes(), check=True)
    print(f'wrote {a.out} ({a.dur:.1f}s, {a.mood}, {bpm:.0f} bpm) | cost: $0')


if __name__ == '__main__':
    main()
