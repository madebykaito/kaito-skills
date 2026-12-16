#!/usr/bin/env python3
"""The sound: music, the dialogue lines on their shots, rain and room tone made in code, mixed and ducked. build.py calls mix().

  python3 sound.py runs/x/plan.json --out runs/x/mix.wav          # same mix on its own, to listen first
  python3 sound.py --code-music 50 --out music/code.wav              # a $0 piano + strings piece made in code (no Suno)

Music: plan["music"]["file"] (default music/suno.mp3, from `shots.py music`, $0.08), or music/code.wav made here for $0.
"align": "end" (default) lays the film over the LAST seconds of the track, so the film ends on the song's real ending.
"start": 12.0 starts the film at that second of the track instead.
Shot "amb": "rain" (outside), "rain-in" (rain heard through a window), "room" (quiet room tone). Lines get a small room echo.
"""
import argparse, json, os, subprocess, sys
import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))


def load(path, ch=2):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


def gain_to(x, db):
    return x * 10 ** ((db - rms_db(x)) / 20)


def onepole(x, hz, high=False):
    """one-pole low-pass (or high-pass) done in the frequency domain: numpy only, fast on long buffers"""
    a = np.exp(-2 * np.pi * hz / SR)
    n = len(x)
    X = np.fft.rfft(x, axis=0)
    w = 2 * np.pi * np.fft.rfftfreq(n) 
    H = (1 - a) / (1 - a * np.exp(-1j * w))
    H = (1 - H) if high else H
    return np.fft.irfft(X * (H[:, None] if x.ndim == 2 else H), n=n, axis=0).astype(np.float32)


def noise_bed(kind, n, seed):
    rng = np.random.default_rng(seed)
    w = rng.standard_normal((n, 2)).astype(np.float32)
    if kind == 'room':
        return gain_to(onepole(onepole(w, 300), 300), -58)
    r = onepole(onepole(w, 5200), 250, high=True)          # rain hiss
    drops = (rng.random((n, 2)) < 0.0009).astype(np.float32) * rng.uniform(0.3, 1, (n, 2)).astype(np.float32)
    drops = onepole(drops, 2500)
    r = gain_to(r, -40) + gain_to(drops, -46)
    if kind == 'rain-in':
        r = gain_to(onepole(onepole(r, 900), 900), -46)    # heard through glass
    else:
        r = gain_to(r, -37)
    return r


def room_echo(x, seed=2):
    rng = np.random.default_rng(seed)
    n = int(0.32 * SR)
    ir = rng.standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / (0.07 * SR))
    ir[: int(0.012 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = np.convolve(x, ir)
    out = np.zeros(len(wet), np.float32)
    out[: len(x)] += x
    return out + 0.14 * wet


def code_music(dur, seed=4):
    """$0 fallback: slow felt piano arpeggios over a string pad, A minor - F - C - G, 68 bpm, swelling toward the end"""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2), np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    beat = 60 / 68
    bar = beat * 4
    for b in range(int(dur / bar) + 1):
        ch = chords[b % 4]
        t0 = b * bar
        swell = min(1, 0.35 + 0.65 * t0 / max(1, dur))
        s0, s1 = int(t0 * SR), min(n, int((t0 + bar + 0.6) * SR))
        tt = np.arange(s1 - s0) / SR
        env = np.minimum(1, tt / 1.2) * np.minimum(1, (tt[-1] - tt + 1e-3) / 0.6)
        pad = sum(np.sin(2 * np.pi * hz(m - 12) * tt * (1 + d)) for m in ch for d in (-0.002, 0.002)) / 6
        out[s0:s1] += (0.10 * swell * pad * env)[:, None]
        for k, m in enumerate([ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[2] + 12, ch[0] + 12]):
            st = t0 + k * beat / 2 + rng.uniform(-0.01, 0.01)
            a, e = int(st * SR), min(n, int((st + 2.2) * SR))
            if a >= n:
                break
            tt = np.arange(e - a) / SR
            f = hz(m + 12)
            note = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 4)) * np.exp(-tt * 1.6) * np.minimum(1, tt / 0.004)
            pan = 0.5 + 0.25 * np.sin(m)
            v = 0.16 * rng.uniform(0.75, 1.0)
            out[a:e, 0] += v * note * (1 - pan) * 2 * 0.5
            out[a:e, 1] += v * note * pan * 2 * 0.5
    return out


def mix(plan, run, spans, out):
    from shots import LEAD, lines as get_lines
    dur = spans[-1][1]
    n = int(dur * SR) + SR // 2
    m = plan.get('music', {})
    mf = os.path.join(run, m.get('file', 'music/suno.mp3'))
    if not os.path.exists(mf):
        mf = os.path.join(run, 'music', 'code.wav')
        if not os.path.exists(mf):
            write(mf, code_music(dur + 4))
    mus = load(mf)
    if 'start' in m:
        a = int(m['start'] * SR)
    elif m.get('align', 'end') == 'end' and len(mus) > n:
        a = len(mus) - n
    else:
        a = 0
    mus = mus[a:a + n]
    if len(mus) < n:
        mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    mus = gain_to(mus, m.get('db', -21.0))
    duck = np.ones(n, np.float32)
    voice = np.zeros((n, 2), np.float32)
    ln = get_lines(run)
    for s, (t0, t1) in zip(plan['shots'], spans):
        v = ln.get(s['id'])
        if not v or not v.get('file'):
            continue
        x = load(os.path.join(run, v['file']), 1)[:, 0]
        x = room_echo(gain_to(x, -19.0))
        p = int((t0 + LEAD) * SR)
        e = min(n, p + len(x))
        voice[p:e] += x[: e - p, None]
        r = int(0.25 * SR)
        duck[max(0, p - r):min(n, e + r)] = 0.5        # music 6 dB down under a line
    k = int(0.3 * SR)
    duck = np.convolve(duck, np.ones(k, np.float32) / k, mode='same')   # smooth 0.3 s ramps
    amb = np.zeros((n, 2), np.float32)
    beds = {}
    for i, (s, (t0, t1)) in enumerate(zip(plan['shots'], spans)):
        kind = s.get('amb', plan.get('amb'))
        if not kind:
            continue
        if kind not in beds:
            beds[kind] = noise_bed(kind, n, seed=len(beds) + 7)
        a0, a1 = int(max(0, t0 - 0.15) * SR), min(n, int((t1 + 0.15) * SR))
        env = np.ones(a1 - a0, np.float32)
        f = min(int(0.3 * SR), len(env) // 2)
        env[:f] = np.linspace(0, 1, f); env[-f:] = np.linspace(1, 0, f)
        amb[a0:a1] += beds[kind][a0:a1] * env[:, None]
    y = mus * duck[:, None] + voice + amb
    fi, fo = int(0.6 * SR), int(2.2 * SR)
    y[:fi] *= np.linspace(0, 1, fi)[:, None]
    end = int(dur * SR)
    y[end - fo:end] *= np.linspace(1, 0, fo)[:, None]
    y[end:] = 0
    y = y[:end]
    peak = np.max(np.abs(y))
    if peak > 0.95:
        y *= 0.95 / peak
    write(out, y)
    return out


def write(path, y):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', path],
                         stdin=subprocess.PIPE)
    p.stdin.write(np.ascontiguousarray(y, np.float32).tobytes()); p.stdin.close(); p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan', nargs='?')
    ap.add_argument('--out', required=True)
    ap.add_argument('--code-music', type=float, help='seconds: write a $0 code-made piece to --out and stop')
    a = ap.parse_args()
    if a.code_music:
        write(a.out, code_music(a.code_music)); print('wrote', a.out); return
    sys.path.insert(0, HERE)
    from shots import timeline
    plan = json.load(open(a.plan))
    run = os.path.dirname(os.path.abspath(a.plan))
    print('wrote', mix(plan, run, timeline(plan, run), a.out))


if __name__ == '__main__':
    main()
