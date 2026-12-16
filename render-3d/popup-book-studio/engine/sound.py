"""Sound for the pop-up book, made in code (numpy only): a music-box bed (two bars per spread), a paper swish that travels with
every sideways page turn, a soft pop as each scene locks open when its page lands, small paper ticks while it unfolds, a rustle as it folds away, a soft thud when the book closes.
Reads out/timeline.json (written by render.py), writes out/<slug>_audio.wav, mastered to -14 LUFS (BS.1770, stereo mix).
Nothing is downloaded and no sample is used: every sound is computed here.
"""
import wave

import numpy as np

from common import ROOT, slug, timeline

FS = 48000
TARGET_LUFS = -14.0
PEAK_DB = -1.0
rng = np.random.default_rng(20261110)

TL = timeline()
TOTAL = TL["total"]
NS = len(TL["spreads"])
SIDE = -1.0 if TL.get("turn", "right-to-left") == "left-to-right" else 1.0  # +1: pages lift on the right and land on the left
N = int(round(TOTAL * FS))
mix = np.zeros((N + FS, 2))


def add(sig, t, gain=1.0, pan=0.0):
    """mix a mono or stereo signal in at time t; pan -1 (left) .. 1 (right), equal power"""
    i = int(round(t * FS))
    if i >= len(mix):
        return
    if i < 0:
        sig, i = sig[-i:], 0
    n = min(len(sig), len(mix) - i)
    if sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        mix[i:i + n, 0] += sig[:n] * gain * np.cos(a)
        mix[i:i + n, 1] += sig[:n] * gain * np.sin(a)
    else:
        mix[i:i + n] += sig[:n] * gain


def band(x, lo, hi, soft=0.25):
    """band-pass by FFT with raised-cosine edges"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / FS)
    w = np.ones_like(f)
    l0, h1 = lo * (1 - soft), hi * (1 + soft)
    w[f < l0] = 0
    m = (f >= l0) & (f < lo)
    w[m] = 0.5 - 0.5 * np.cos(np.pi * (f[m] - l0) / max(lo - l0, 1e-9))
    w[f > h1] = 0
    m = (f > hi) & (f <= h1)
    w[m] = 0.5 + 0.5 * np.cos(np.pi * (f[m] - hi) / max(h1 - hi, 1e-9))
    return np.fft.irfft(X * w, len(x))


# ---------------- music box ----------------
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    n, o = name[:-1], int(name[-1])
    semi = NOTE[n[0]] + (1 if "#" in n else 0) + (o - 4) * 12 - 9  # from A4
    return 440.0 * 2 ** (semi / 12)


def tine(f, dur=2.2, bright=1.0):
    """one tooth of a music-box comb: a pure tone that rings, a fast metallic overtone and the tiny pluck"""
    t = np.arange(int(dur * FS)) / FS
    tau = 0.95 * (523.0 / f) ** 0.35
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    y += 0.16 * np.sin(2 * np.pi * 2.0 * f * t + 0.4) * np.exp(-t / (tau * 0.4))
    y += 0.10 * bright * np.sin(2 * np.pi * 6.27 * f * t) * np.exp(-t / 0.045)
    y += 0.05 * bright * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t / 0.12)
    click = band(rng.standard_normal(int(0.012 * FS)), 3000, 9000) * np.exp(-np.arange(int(0.012 * FS)) / (0.002 * FS))
    y[:len(click)] += 0.22 * click
    att = int(0.0015 * FS)
    y[:att] *= np.linspace(0, 1, att)
    return y


BAR = 4 * (TL["spreads"][1]["t"] - TL["spreads"][0]["t"]) / 8  # two bars per spread
E8 = BAR / 8
T0 = TL["spreads"][0]["t"]
CHORDS = [("C4", "G4", "E5", "C5"), ("B3", "G4", "D5", "B4"), ("A3", "E4", "C5", "A4"), ("E4", "B4", "G5", "E5"),
          ("F4", "C5", "A5", "F5"), ("E4", "C5", "G5", "E5"), ("D4", "A4", "F5", "D5"), ("G4", "D5", "B5", "G5"),
          ("C4", "G4", "E5", "C5"), ("A3", "E4", "C5", "A4"), ("F4", "C5", "A5", "F5"), ("G4", "D5", "B5", "G5"),
          ("D4", "A4", "F5", "D5"), ("G4", "D5", "B5", "G5")]
CADENCE = [("E4", "B4", "G5", "E5"), ("F4", "C5", "A5", "G5")]
TUNE = ["E6 - G6 - E6 D6 C6 -", "D6 - B5 - D6 - G5 -", "C6 - E6 - A6 G6 E6 -", "G6 - E6 - B5 - E6 -",
        "A6 - F6 - A6 G6 F6 -", "G6 - E6 - C6 - E6 -", "F6 - D6 - F6 E6 D6 -", "D6 - G6 - B6 - G6 -",
        "E6 - G6 - C7 B6 G6 -", "A6 - E6 - C6 - E6 -", "F6 - A6 - C7 A6 F6 -", "G6 - D6 - B5 - D6 -",
        "F6 - D6 - A6 G6 F6 -", "G6 - B6 - D6 - G6 -"]
TUNE_CADENCE = ["E6 - G6 - B6 A6 G6 -", "A6 - F6 - G6 - B6 -"]
# two bars per spread: the body of the tune as far as it is needed, then the two closing bars
NB = 2 * NS
CHORDS = [CHORDS[i % len(CHORDS)] for i in range(NB - 2)] + CADENCE
TUNE = [TUNE[i % len(TUNE)] for i in range(NB - 2)] + TUNE_CADENCE
music = np.zeros_like(mix)


def play(name, t, gain, pan):
    y = tine(hz(name), bright=1.0 if gain > 0.5 else 0.6)
    i = int(round(t * FS))
    n = min(len(y), len(music) - i)
    a = (pan + 1) * np.pi / 4
    music[i:i + n, 0] += y[:n] * gain * np.cos(a)
    music[i:i + n, 1] += y[:n] * gain * np.sin(a)


for b, (ch, tune) in enumerate(zip(CHORDS, TUNE)):
    tb = T0 + b * BAR
    order = [0, 1, 2, 1, 3, 1, 2, 1]
    for k in range(8):
        play(ch[order[k]], tb + k * E8 + rng.uniform(-0.004, 0.004), 0.24 if k else 0.36, -0.25 + 0.06 * k)
    for k, nm in enumerate(tune.split()):
        if nm != "-":
            play(nm, tb + k * E8 + rng.uniform(-0.004, 0.004), 0.8 if k % 2 == 0 else 0.62, 0.22 - 0.03 * k)
# ending: the tune comes home while the book closes
te = T0 + NB * BAR
for k, (nm, dt) in enumerate([("C7", 0.0), ("G6", 0.34), ("E6", 0.70), ("C6", 1.10)]):
    play(nm, te + dt, 0.8 - 0.08 * k, 0.15 - 0.08 * k)
tc = TL["close"]["t"] + TL["close"]["dur"] + 0.12
for k, nm in enumerate(["C4", "G4", "C5", "E5", "G5", "C6"]):
    play(nm, tc + 0.045 * k, 0.5, -0.3 + 0.12 * k)
play("C5", 0.02, 0.35, -0.1)  # a first note on frame 0
play("G5", 0.02 + 0.04, 0.3, 0.1)
# small room
ir_n = int(1.3 * FS)
ir_t = np.arange(ir_n) / FS
wet = np.zeros_like(music)
for c in range(2):
    ir = band(rng.standard_normal(ir_n), 300, 6000) * np.exp(-ir_t / 0.32)
    ir[:int(0.012 * FS)] = 0
    n = len(music) + ir_n
    wet[:, c] = np.fft.irfft(np.fft.rfft(music[:, c], n) * np.fft.rfft(ir, n), n)[:len(music)]
wet *= 0.9 / (np.abs(wet).max() + 1e-9) * np.abs(music).max() * 0.16
mix += (music + wet) * 0.5


# ---------------- paper ----------------
def swish(dur, weight=1.0):
    """a page moving through the air: noise that climbs from low to high and back, wider than it is loud"""
    n = int(dur * FS)
    u = np.arange(n) / n
    env = np.sin(np.pi * u) ** 1.6
    out = np.zeros((n, 2))
    for c in range(2):
        w = rng.standard_normal(n)
        lo, mid, hi = band(w, 500, 1800), band(w, 1800, 4500), band(w, 4500, 10000)
        up = np.sin(np.pi * u) ** 2
        out[:, c] = (lo * (1 - up) * 1.3 * weight + mid * (0.5 + 0.5 * up) + hi * up * 0.9) * env
    flut = 1 + 0.25 * np.sin(2 * np.pi * (9 + 6 * u) * u * dur)
    out = out * flut[:, None]
    pan = SIDE * 0.72 * np.cos(np.pi * u)          # sideways turn: the sound starts where the page lifts and ends where it lands
    ang = (pan + 1) * np.pi / 4
    out[:, 0] *= np.cos(ang) * np.sqrt(2)
    out[:, 1] *= np.sin(ang) * np.sqrt(2)
    return out


def thud(f=85.0, dur=0.22):
    t = np.arange(int(dur * FS)) / FS
    y = np.sin(2 * np.pi * (f * (1 + 0.8 * np.exp(-t / 0.02))) * t) * np.exp(-t / 0.06)
    y += 0.35 * band(rng.standard_normal(len(t)), 150, 900) * np.exp(-t / 0.03)
    return y


def pop():
    """a landmark snapping upright: a soft round pop with a paper edge"""
    t = np.arange(int(0.16 * FS)) / FS
    f = 250 + 330 * np.exp(-t / 0.018)
    y = np.sin(2 * np.pi * np.cumsum(f) / FS) * np.exp(-t / 0.04)
    y += 0.3 * band(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t / 0.008)
    y[:48] *= np.linspace(0, 1, 48)
    return y


def tick():
    n = int(0.03 * FS)
    t = np.arange(n) / FS
    return band(rng.standard_normal(n), rng.uniform(1800, 2600), rng.uniform(5000, 8000)) * np.exp(-t / rng.uniform(0.004, 0.008))


def rustle(dur):
    n = int(dur * FS)
    u = np.arange(n) / n
    out = np.zeros((n, 2))
    for c in range(2):
        out[:, c] = band(rng.standard_normal(n), 1500, 7000) * (0.3 + 0.7 * rng.random(n // 480 + 1).repeat(480)[:n]) * np.sin(np.pi * u) ** 0.8
    return out


o = TL["open"]
add(swish(o["dur"] * 0.95, 1.4), o["t"] + 0.03, 0.30)
add(thud(95), o["t"] + o["dur"] - 0.03, 0.16, -0.45 * SIDE)
for tr in TL["turns"]:
    add(swish(tr["dur"] * 0.92), tr["t"] + 0.04, 0.26)
    add(thud(120, 0.15), tr["t"] + tr["dur"] - 0.03, 0.08, -0.45 * SIDE)
c = TL["close"]
add(swish(c["dur"] * 0.95, 1.6), c["t"] + 0.03, 0.30)
add(thud(70, 0.3), c["t"] + c["dur"] - 0.02, 0.34, -0.3 * SIDE)
for sp in TL["spreads"]:
    for i, tl in enumerate(sp["layers"]):
        add(tick(), tl + 0.16, 0.10, rng.uniform(-0.5, 0.5))
    add(pop(), sp["pop"], 0.85, 0.0)
    add(tick(), sp["tag"] + 0.2, 0.16, 0.1)
    add(rustle(0.75), sp.get("rustle", sp["fold"]), 0.07)    # the scene folding away: as the next page lifts

mix = mix[:N]
fade = int(0.25 * FS)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5


# ---------------- loudness (ITU-R BS.1770) ----------------
def k_weight(x):
    n = len(x) + FS
    X = np.fft.rfft(x, n)
    z = np.exp(-1j * 2 * np.pi * np.fft.rfftfreq(n, 1 / FS) / FS)
    h1 = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z * z) / (1 - 1.69065929318241 * z + 0.73248077421585 * z * z)
    h2 = (1.0 - 2.0 * z + z * z) / (1 - 1.99004745483398 * z + 0.99007225036621 * z * z)
    return np.fft.irfft(X * h1 * h2, n)[:len(x)]


def lufs(st):
    k = np.stack([k_weight(st[:, 0]), k_weight(st[:, 1])], 1)
    blk, hop = int(0.4 * FS), int(0.1 * FS)
    z = np.array([(k[i:i + blk] ** 2).mean(0).sum() for i in range(0, len(k) - blk + 1, hop)])
    l = -0.691 + 10 * np.log10(z + 1e-12)
    z1 = z[l > -70]
    rel = -0.691 + 10 * np.log10(z1.mean()) - 10
    z2 = z[(l > -70) & (l > rel)]
    return -0.691 + 10 * np.log10(z2.mean())


def true_peak(st):
    n = len(st)
    up = np.fft.irfft(np.fft.rfft(st, axis=0), 4 * n, axis=0) * 4  # 4x oversampled
    return np.abs(up).max()


def master(st):
    peak = 10 ** (PEAK_DB / 20)
    for it in range(8):
        st = st * 10 ** ((TARGET_LUFS - lufs(st)) / 20)
        tp = true_peak(st)
        if tp <= peak * 1.001:
            break
        # soft knee limiter: only the loudest transients are bent
        thr = peak * 0.7
        a = np.abs(st)
        over = a > thr
        st = np.where(over, np.sign(st) * (thr + (peak * 0.985 - thr) * np.tanh((a - thr) / (peak * 0.985 - thr))), st)
    return st


out = master(mix)
L, TP = lufs(out), 20 * np.log10(true_peak(out))
path = str(ROOT / "out" / f"{slug()}_audio.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(FS)
    w.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
print(f"{path}: {len(out) / FS:.3f} s, {L:.2f} LUFS integrated, true peak {TP:.2f} dBTP")
