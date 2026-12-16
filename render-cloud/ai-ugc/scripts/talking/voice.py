#!/usr/bin/env python3
"""voice.py: each picked take's OWN audio -> (Audio Isolation only if the take has room sound) -> ElevenLabs speech-to-speech
into your voice -> aligned back to the take -> work/<take>_sts.wav. The timing never moves, so the lips stay in sync.

usage: python3 voice.py <project> --voice <elevenlabs_voice_id> [take ...]       (default takes = picks.json)
       python3 voice.py <project> --room-only                                    print the room numbers, no API calls

Room check: the level 100 ms after a word that is followed by a 0.2 s+ pause, in dB under that word's peak (300-4000 Hz).
Above -28 dB the take has room sound -> isolate first (and then STS without its own noise removal). Drier takes go direct:
isolating a dry take only cost pitch range. Writes work/voice.json. Needs tr/<take>.json (scribe.py)."""
import concurrent.futures as cf, json, os, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
SR = 44100
ISO_IF = -28.0


def load(path, sr=SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def room(path, W):
    """median level 100 ms after a word followed by a pause >= 0.2 s, dB under that word's peak. More negative = drier."""
    y = sosfiltfilt(butter(4, [300, 4000], 'bandpass', fs=SR, output='sos'), load(path)); hop, win = int(0.005 * SR), int(0.02 * SR)
    K = (len(y) - win) // hop
    db = np.array([10 * np.log10(np.mean(y[k * hop:k * hop + win] ** 2) + 1e-12) for k in range(K)]); t = np.arange(K) * hop / SR + 0.01
    v = []
    for i, w in enumerate(W):
        nxt = W[i + 1]['start'] if i + 1 < len(W) else w['end'] + 0.5
        if nxt - w['end'] < 0.2: continue
        seg = db[(t >= w['start']) & (t <= w['end'])]; k = np.searchsorted(t, w['end'] + 0.1)
        if len(seg) and k < K: v.append(db[k] - seg.max())
    return round(float(np.median(v)), 1) if v else None


def _env(x, hop=44):
    x = sosfiltfilt(butter(4, [300, 4000], 'bandpass', fs=SR, output='sos'), x); n = len(x) // hop
    return np.log(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-5)


def align(ref, x, max_ms=60):
    """lag (samples) of x vs ref by envelope cross-correlation in 1 ms steps; positive = x is late"""
    a, b = _env(ref), _env(x); n = min(len(a), len(b)); a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    best = max(range(-max_ms, max_ms + 1), key=lambda l: float(np.dot(a[max(0, -l):n - max(0, l)], b[max(0, l):n - max(0, -l)])))
    return best * 44


def shift(x, lag, n):
    """undo a lag and fit to n samples"""
    x = x[lag:] if lag > 0 else np.concatenate([np.zeros(-lag), x])
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    d = os.path.abspath(a[0]); os.makedirs(f'{d}/work', exist_ok=True)
    voice = a[a.index('--voice') + 1] if '--voice' in a else os.environ.get('VOICE_ID')
    tags = [x for i, x in enumerate(a[1:], 1) if not x.startswith('--') and a[i - 1] != '--voice']
    if not tags:
        p = json.load(open(f'{d}/picks.json')); tags = p['picks'] if isinstance(p, dict) else p
    import soundfile as sf

    def words(tag):
        return [w for w in json.load(open(f'{d}/tr/{tag}.json'))['words'] if w['type'] == 'word']

    if '--room-only' in a:
        for t in tags:
            src = f'{d}/work/{t}_in.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{d}/raw/{t}.mp4', '-vn', '-ac', '1', '-ar', str(SR), src], check=True)
            r = room(src, words(t)); print(t, 'room', r, 'dB ->', 'isolate' if r is not None and r > ISO_IF else 'direct')
        return
    if not voice:
        raise SystemExit('give --voice <ElevenLabs voice id> (or set VOICE_ID)')
    import elevenlabs as EL

    def one(tag):
        src = f'{d}/work/{tag}_in.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{d}/raw/{tag}.mp4', '-vn', '-ac', '1', '-ar', str(SR), src], check=True)
        rm = room(src, words(tag)); iso = rm is not None and rm > ISO_IF
        x = load(src); n = len(x); inp, li = src, None
        if iso:
            y = load(EL.isolate(src, f'{d}/work/{tag}_iso.mp3')); li = align(x, y)
            sf.write(f'{d}/work/{tag}_iso.wav', shift(y, li, n), SR, subtype='FLOAT'); inp = f'{d}/work/{tag}_iso.wav'
        s = load(EL.sts(inp, f'{d}/work/{tag}_sts.mp3', voice, denoise=not iso)); ls = align(x, s)
        sf.write(f'{d}/work/{tag}_sts.wav', shift(s, ls, n), SR, subtype='FLOAT')
        r = dict(take=tag, room_db=rm, isolated=iso, iso_lag_ms=None if li is None else round(li / 44.1, 1), sts_lag_ms=round(ls / 44.1, 1))
        print(r, flush=True); return r

    with cf.ThreadPoolExecutor(2) as ex:  # most ElevenLabs plans allow 2 requests at a time
        R = list(ex.map(one, tags))
    old = json.load(open(f'{d}/work/voice.json')) if os.path.exists(f'{d}/work/voice.json') else {}
    old.update({r['take']: r for r in R}); json.dump(old, open(f'{d}/work/voice.json', 'w'), indent=1)
    print('next: check each sentence end on the new voice with endpitch.py (speech-to-speech at stability 0 sometimes turns a fall into a rise; just re-run that take: delete work/<take>_sts.mp3)')


if __name__ == '__main__':
    main()
