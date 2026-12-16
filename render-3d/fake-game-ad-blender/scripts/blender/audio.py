import os
BL = os.environ.get('FGA_WORK', os.getcwd()).replace(chr(92), '/')  # working folder, same as the other scripts
import json, numpy as np, wave
from scipy.signal import butter, sosfilt
SR = 44100; DUR = 27.0; N = int(SR * DUR)
rng = np.random.default_rng(7)
d = json.load(open(BL + '/state/events.json')); ev = d['events']; gun = np.array(d['gun'])
L = np.zeros(N); Rr = np.zeros(N)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def add(sig, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * g * (1 - max(0, pan)); Rr[i:i + len(sig)] += sig * g * (1 + min(0, pan))
def env(n, a, dcy):
    t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / dcy)
# gunshot template variants
shots = []
for k in range(6):
    n = int(0.16 * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    s = bp(nz, 900, 5000) * env(n, 0.0008, 0.025) * 0.9 + lp(nz, 400) * env(n, 0.001, 0.05) * 1.6
    s += np.sin(2 * np.pi * (120 + 40 * k) * t) * env(n, 0.001, 0.03) * 0.5
    shots.append(s)
# gunfire from envelope
for f, g in enumerate(gun):
    if g <= 0: continue
    lam = g * 18 / 30
    for _ in range(rng.poisson(lam)):
        t = f / 30 + rng.random() / 30
        add(shots[rng.integers(6)], t, 0.22 * (0.7 + 0.6 * rng.random()), rng.uniform(-0.5, 0.5))
def boom(s):
    n = int((1.2 + 0.6 * s) * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    body = lp(nz, 260 + 150 * s, 3) * env(n, 0.003, 0.25 + 0.15 * s) * 3.5
    crack = hp(nz, 1500) * env(n, 0.001, 0.04) * 0.8
    thump = np.sin(2 * np.pi * (55 * np.exp(-t * 6) + 35) * t) * env(n, 0.002, 0.22) * 1.6
    rumble = lp(nz, 120, 3) * env(n, 0.05, 0.6) * 2.0
    return (body + crack + thump + rumble) * (0.5 + 0.35 * s)
def chime(up=True):
    n = int(0.55 * SR); t = np.arange(n) / SR; o = np.zeros(n)
    notes = [880, 1108.7, 1318.5] if up else [440, 349.2]
    for j, fr in enumerate(notes):
        st = int(j * 0.06 * SR); tt = t[:n - st]
        o[st:] += (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(4 * np.pi * fr * tt)) * env(n - st, 0.003, 0.18)
    return o * 0.45
def whoosh():
    n = int(0.5 * SR); t = np.arange(n) / SR; nz = rng.standard_normal(n)
    s = bp(nz, 600, 3000) * np.sin(np.pi * t / 0.5) ** 2 * 0.6
    return s + hp(nz, 2000) * env(n, 0.001, 0.03) * 0.6
def roar():
    n = int(1.8 * SR); t = np.arange(n) / SR
    f0 = 70 + 25 * np.sin(2 * np.pi * 3 * t)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    s = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.4
    s = lp(s, 900, 3) + bp(rng.standard_normal(n), 200, 1200) * 0.5
    return s * np.minimum(t / 0.15, 1) * np.exp(-np.maximum(t - 1.0, 0) * 3) * 1.4
def step():
    n = int(0.6 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (45 * np.exp(-t * 5) + 28) * t) * env(n, 0.002, 0.18) * 2.2
            + lp(rng.standard_normal(n), 150) * env(n, 0.002, 0.12) * 1.5)
def victory():
    o = np.zeros(int(2.6 * SR))
    seq = [(0, 523.25, .16), (.16, 659.25, .16), (.32, 783.99, .16), (.5, 1046.5, 1.6)]
    for st, fr, dd in seq:
        n = int((dd + 0.6) * SR); t = np.arange(n) / SR
        tone = sum(np.sin(2 * np.pi * fr * h * t) / h ** 1.3 for h in range(1, 6))
        e = np.minimum(t / 0.01, 1) * np.exp(-np.maximum(t - dd, 0) * 6) * (1 - 0.3 * t / (dd + .6))
        i = int(st * SR); o[i:i + n] += (tone * e)[:len(o) - i]
    for fr in (523.25 / 2, 659.25 / 2, 783.99 / 2):  # pad chord
        n = len(o) - int(0.5 * SR); t = np.arange(n) / SR
        o[int(.5 * SR):] += np.sin(2 * np.pi * fr * t) * np.minimum(t / .05, 1) * np.exp(-t * 1.2) * 0.4
    return o * 0.35
for e in ev:
    k, t, s = e['k'], e['t'], e.get('s', 1)
    if k == 'boom': add(boom(s), t, 0.55, rng.uniform(-0.3, 0.3))
    elif k == 'gate': add(chime(True), t, 0.9)
    elif k == 'neg': add(chime(False), t, 0.9)
    elif k == 'up': add(chime(True), t, 1.0); add(chime(True), t + 0.12, 0.7)
    elif k == 'rocket': add(whoosh(), t, 0.35, rng.uniform(-0.4, 0.4))
    elif k == 'roar': add(roar(), t, 0.9)
    elif k == 'step': add(step(), t, 0.8)
    elif k == 'victory': add(victory(), t, 1.0)
# music bed: kick + sub pulse at 128 bpm, riser in boss fight
bt = 60 / 128; t = np.arange(N) / SR
kick_n = int(0.3 * SR); kt = np.arange(kick_n) / SR
kick = np.sin(2 * np.pi * (50 + 110 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
b = 0.0
while b < 24.9:
    add(kick, b, 0.35 if b < 19 else 0.45); b += bt
bass = lp(np.sign(np.sin(2 * np.pi * 55 * t)), 180, 3) * 0.12
gate_b = (t < 24.9).astype(float)
bed = bass * gate_b * (0.6 + 0.4 * ((t % bt) / bt < 0.5))
rz = (t > 19.6) & (t < 24.5)
riser = bp(rng.standard_normal(N), 800, 4000) * np.where(rz, ((t - 19.6) / 4.9) ** 2, 0) * 0.12
L += bed + riser; Rr += bed + riser
x = np.stack([L, Rr], 1)
x = np.tanh(x / np.max(np.abs(x)) * 1.6) 
x /= np.max(np.abs(x)); x *= 0.89
fade = np.ones(N); fi = int(0.3 * SR); fo = int(0.8 * SR)
fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
x *= fade[:, None]
with wave.open(BL + '/audio.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
print('audio ok', len(ev), 'events')
