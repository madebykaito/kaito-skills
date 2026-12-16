#!/usr/bin/env python3
"""endpitch.py: does each sentence end go DOWN (a statement) or UP (sounds like a question)?

usage: python3 endpitch.py <audio_or_video> <scribe.json> [t_end]

For every phrase-final word (Scribe punctuation . ! ? , or a 0.15 s+ pause after it, and the last word) it fits a line to the
pitch (Praat autocorrelation, two-pass speaker range) over the last 300 ms of the word and reports:
  change_st        rise (+) or fall (-) across those 300 ms, in semitones
  level_st         pitch of the last 100 ms vs the speaker's median
  end_vs_phrase_st the last 100 ms vs the rest of its phrase. Real creators: about -2.1 st (70% of sentence ends sit under
                   their phrase). A sentence end above +1 st sounds like a question: reject that take.
Measure on the voice only (music removed), or the pitch tracker follows the music.
Needs: pip install praat-parselmouth numpy. As a module: ends(path, words) -> (list, median_hz); summary(list) -> numbers."""
import os, sys, json, subprocess
import numpy as np
SR = 16000
def load(path, t0=0.0, t1=None):
    a = ['ffmpeg', '-v', 'error']
    if t0: a += ['-ss', f'{t0:.4f}']
    a += ['-i', path]
    if t1 is not None: a += ['-t', f'{t1 - t0:.4f}']
    a += ['-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(a, capture_output=True).stdout, np.float32).astype(np.float64)
def pitch(y, floor, ceil):
    import parselmouth
    p = parselmouth.Sound(y, SR).to_pitch_ac(time_step=0.01, pitch_floor=floor, pitch_ceiling=ceil, voicing_threshold=0.45)
    return p.xs(), p.selected_array['frequency']
def words_from(tr, t0=0.0, t1=1e9):
    W = [w for w in json.load(open(tr))['words'] if w['type'] == 'word' and t0 - 0.02 <= w['start'] < t1]
    return [dict(text=w['text'], start=w['start'] - t0, end=min(w['end'], t1) - t0) for w in W]
def ends(path, W, t0=0.0, t1=None, win=0.30):
    y = load(path, t0, t1)
    tt, f = pitch(y, 75, 600); m = f > 0
    q1, q3 = np.percentile(f[m], 25), np.percentile(f[m], 75)
    tt, f = pitch(y, max(50, 0.6 * q1), 1.5 * q3)          # low floor: statement ends often drop into a low, creaky pitch
    inw = np.zeros(len(tt), bool)
    for w in W: inw |= (tt >= w['start']) & (tt <= w['end'])
    med = float(np.median(f[(f > 0) & inw]))
    out = []; prev_end = W[0]['start'] - 0.01
    for i, w in enumerate(W):
        txt = w['text'].strip(); gap = W[i + 1]['start'] - w['end'] if i + 1 < len(W) else 9
        p = txt[-1] if txt[-1] in '.!?,;:' else ''
        kind = {'.': 'sentence', '!': 'sentence', '?': 'question', ',': 'comma', ';': 'comma', ':': 'comma'}.get(p) or ('pause' if gap >= 0.15 else None)
        if i == len(W) - 1 and not kind: kind = 'last'
        if not kind: continue
        pe_next = w['end']
        v = (tt >= w['start']) & (tt <= w['end'] + 0.03) & (f > 0)          # window = the last 300 ms of VOICED pitch in the word
        a = max(w['start'], (tt[v][-1] if v.any() else w['end']) - win); sel = v & (tt >= a)                 # (a final s/sh/t is unvoiced noise)
        if sel.sum() < 4: out.append(dict(word=txt, t=round(w['end'], 2), kind=kind, change_st=None, level_st=None, end_vs_phrase_st=None)); prev_end = pe_next; continue
        x = tt[sel]; s = 12 * np.log2(f[sel] / med)
        s = np.array([np.median(s[max(0, j - 2):j + 3]) for j in range(len(s))])          # 5-frame median: kills single octave jumps
        keep = np.abs(s - np.median(s)) < 7; x, s = x[keep], s[keep]
        if len(s) < 4: out.append(dict(word=txt, t=round(w['end'], 2), kind=kind, change_st=None, level_st=None, end_vs_phrase_st=None)); prev_end = pe_next; continue
        k = np.polyfit(x, s, 1)[0]; last = s[x >= x[-1] - 0.10]
        # the phrase body: voiced frames since the previous phrase end, before this 300 ms window
        p0 = prev_end; body = (tt >= p0) & (tt < a) & (f > 0) & inw
        evp = round(float(np.median(last) - np.median(12 * np.log2(f[body] / med))), 2) if body.sum() >= 5 else None
        out.append(dict(word=txt, t=round(w['end'], 2), kind=kind, change_st=round(float(k * (x[-1] - x[0])), 2), level_st=round(float(np.median(last)), 2), end_vs_phrase_st=evp)); prev_end = pe_next
    return out, med
def summary(E, kinds=('sentence', 'question', 'last')):
    v = [e for e in E if e['kind'] in kinds and e['change_st'] is not None]
    if not v: return dict(n=0)
    c = np.array([e['change_st'] for e in v]); l = np.array([e['level_st'] for e in v]); p = np.array([e['end_vs_phrase_st'] for e in v if e.get('end_vs_phrase_st') is not None])
    return dict(n=len(v), change_med=round(float(np.median(c)), 2), rising_share=round(float(np.mean(c > 1.0)), 2), falling_share=round(float(np.mean(c < -1.0)), 2),
                level_med=round(float(np.median(l)), 2), end_vs_phrase_med=round(float(np.median(p)), 2) if len(p) else None, ends_above_phrase_share=round(float(np.mean(p > 0)), 2) if len(p) else None)
if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9
    E, med = ends(sys.argv[1], words_from(sys.argv[2], 0, t1), 0, None if t1 > 1e8 else t1)
    for e in E: print(e)
    print('sentence ends', summary(E), '| commas/pauses', summary(E, ('comma', 'pause')), '| median f0', round(med))
