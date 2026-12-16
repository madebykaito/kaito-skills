#!/usr/bin/env python3
"""build.py: the picked takes + their swapped voices -> one cut face track (work/face.mov) + work/timeline.json + work/voice_cut.wav

usage: python3 build.py <project> [--no-crop] [--cuts-per-10s 2.3] [--wpm 245]

Needs picks.json (one take per clip, in order), raw/<take>.mp4, work/<take>_sts.wav (voice.py) and tr/<take>.json.
The swapped voice is transcribed once more (tr/<take>_sts.json, Scribe) for exact word times.

Pause cuts on a BUDGET: a pause is cut only if it is longer than a real creator would leave it (after the speed-up),
longest first, until the jump cuts reach about 2.3 per 10 s (real creators: 0 / 2.0 / 2.7, clip joins counted).
  a cut pause is cut DOWN to: sentence 0.22 s, comma 0.12 s, inside a phrase 0.08 s (source time)
  ALWAYS cut above (output time): sentence 0.48, comma 0.50, in-phrase 0.33 s; MAY be cut above 0.40 / 0.36 / 0.28 s
Speed per clip 1.00 to 1.20x toward 245 words per minute, picture and sound together (pitch kept). Every piece is a whole
number of 30 fps frames, so nothing drifts. Each cut sits where the frames before and after look most alike.
First piece starts 0.10 s before the first word; the video ends 0.25 s after the last word.
VidLab 1.5 adds a mirrored strip at the right edge: the default crop (680x1208 at 0,36 of 720x1280) removes it."""
import json, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
SR = 44100
TG = {'sent': 0.22, 'comma': 0.12, 'in': 0.08}
MAXG = {'sent': 0.48, 'comma': 0.50, 'in': 0.33}
OKG = {'sent': 0.40, 'comma': 0.36, 'in': 0.28}
MED = {'sent': 0.22, 'comma': 0.11, 'in': 0.06}
MAXSPEED = 1.20
CROP = 'crop=680:1208:0:36,'


def sh(*c): subprocess.run(list(c), check=True)


def kind(t): return 'sent' if re.search(r'[.!?]["”\']?$', t) else ('comma' if re.search(r'[,;:]["”\']?$', t) else 'in')


def probe(src, what):
    return subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', f'stream={what}', '-of', 'csv=p=0', src],
                          capture_output=True, text=True).stdout.strip()


def voice_end(y, t_word_end):
    blk = int(0.02 * SR); e = np.array([np.sqrt(np.mean(y[i:i + blk] ** 2) + 1e-12) for i in range(0, len(y) - blk, blk)])
    pk = np.percentile(e, 99); lo = max(0, int((t_word_end - 0.3) / 0.02)); hi = min(len(e), int((t_word_end + 0.15) / 0.02))
    loud = [i for i in range(lo, hi) if 20 * np.log10(e[i] / pk) > -35]
    return (max(loud) + 1) * 0.02 if loud else t_word_end


def frames(path):
    import cv2
    cap = cv2.VideoCapture(path); out = []
    while True:
        ok, im = cap.read()
        if not ok: return np.array(out)
        h, w = im.shape[:2]
        crop = im[int(h * 0.23):int(h * 0.70), int(w * 0.08):int(w * 0.86)]   # face + shoulders
        out.append(cv2.cvtColor(cv2.resize(crop, (112, 120)), cv2.COLOR_BGR2GRAY).astype(np.float32))


def assemble(pieces, sts_path, out_wav, tmp):
    """every piece cut from its take's swapped voice, sped like the picture, fitted to its exact frame count, 8-10 ms edge fades"""
    import soundfile as sf
    total = pieces[-1]['out_e']; out = np.zeros(int(round(total * SR)) + SR)
    for k, p in enumerate(pieces):
        src = sf.read(sts_path(p['clip']))[0]; seg = src[int(round(p['s'] * SR)):int(round(p['e'] * SR))]
        if abs(p['f'] - 1) > 1e-6:
            sf.write(f'{tmp}/_piece.wav', seg, SR, subtype='FLOAT')
            sh('ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/_piece.wav', '-af', f"atempo={p['f']:.5f}", '-ar', str(SR), '-c:a', 'pcm_f32le', f'{tmp}/_piece_t.wav')
            seg = sf.read(f'{tmp}/_piece_t.wav')[0]
        ns = round(p['frames'] / 30 * SR); seg = np.pad(seg, (0, max(0, ns - len(seg))))[:ns].copy()
        fi, fo = int(0.008 * SR), int(0.010 * SR); seg[:fi] *= np.linspace(0, 1, fi); seg[-fo:] *= np.linspace(1, 0, fo)
        if p.get('vend') and k == len(pieces) - 1:  # fade the voice right after the last word
            a0 = int((p['vend'] + 0.03 - p['s']) / p['f'] * SR); n6 = int(0.06 * SR)
            if a0 < ns:
                seg[a0:a0 + n6] *= np.linspace(1, 0, len(seg[a0:a0 + n6])); seg[a0 + n6:] = 0
        i0 = round(p['out_s'] * SR); out[i0:i0 + ns] += seg
    sf.write(out_wav, out[:int(round(total * SR))], SR, subtype='FLOAT')
    for f in ('_piece.wav', '_piece_t.wav'):
        if os.path.exists(f'{tmp}/{f}'): os.remove(f'{tmp}/{f}')


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    import soundfile as sf
    d = os.path.abspath(a[0]); os.makedirs(f'{d}/work', exist_ok=True)
    crop = '' if '--no-crop' in a else CROP
    per10 = float(a[a.index('--cuts-per-10s') + 1]) if '--cuts-per-10s' in a else 2.3
    wpm_t = float(a[a.index('--wpm') + 1]) if '--wpm' in a else 245
    p = json.load(open(f'{d}/picks.json')); PICKS = p['picks'] if isinstance(p, dict) else p
    C = {}
    for ci, tag in enumerate(PICKS):
        src = f'{d}/raw/{tag}.mp4'
        fps = eval(probe(src, 'r_frame_rate')); D = float(probe(src, 'duration'))
        y = sf.read(f'{d}/work/{tag}_sts.wav')[0]
        trs = f'{d}/tr/{tag}_sts.json'
        if not os.path.exists(trs):
            import elevenlabs as EL
            EL.scribe(f'{d}/work/{tag}_sts.wav', trs)
        W = [w for w in json.load(open(trs))['words'] if w['type'] == 'word']
        W0 = [w for w in json.load(open(f'{d}/tr/{tag}.json'))['words'] if w['type'] == 'word']
        dd = [x['start'] - z['start'] for x, z in zip(W, W0)] if len(W) == len(W0) else []
        C[tag] = dict(ci=ci, fps=fps, D=D, y=y, W=W, d=dd, vend=voice_end(y, W[-1]['end']), F=frames(src))

    # budgeted cut plan (a few passes: the speed depends on the cuts, the cut rule on the speed)
    cand = []
    for tag, c in C.items():
        for i, (x, z) in enumerate(zip(c['W'][:-1], c['W'][1:])):
            cand.append(dict(tag=tag, i=i, gap=z['start'] - x['end'], k=kind(x['text']), word=x['text']))
    speed = {t: MAXSPEED for t in C}; chosen = []
    for _ in range(3):
        for x in cand: x['out'] = x['gap'] / speed[x['tag']]
        must = [x for x in cand if x['out'] > MAXG[x['k']]]
        opt = sorted([x for x in cand if OKG[x['k']] < x['out'] <= MAXG[x['k']]], key=lambda x: -(x['out'] - MED[x['k']]))
        kept = sum((c['W'][-1]['end'] - c['W'][0]['start']) / speed[t] for t, c in C.items())
        est = kept - sum((x['gap'] - TG[x['k']]) / speed[x['tag']] for x in must)
        budget = int(per10 * est / 10) - (len(C) - 1)
        chosen = must + opt[:max(0, budget - len(must))]
        for t, c in C.items():
            cut_s = sum(x['gap'] - TG[x['k']] for x in chosen if x['tag'] == t)
            span = c['W'][-1]['end'] - c['W'][0]['start'] - cut_s
            speed[t] = max(1.0, min(MAXSPEED, wpm_t / (len(c['W']) / span * 60)))
    print('pauses always cut', len(must), '| cut in total', len(chosen), '| speed per take', {t: round(f, 3) for t, f in speed.items()})
    print('long pauses kept (output s):', sorted([(x['word'], round(x['out'], 2)) for x in cand if x not in chosen and x['out'] > 0.25], key=lambda z: -z[1]))

    pieces, report = [], []
    for tag, c in C.items():
        fps, D, W, f = c['fps'], c['D'], c['W'], speed[tag]; first, last = c['ci'] == 0, c['ci'] == len(PICKS) - 1
        fr = lambda t: round(t * fps) / fps
        lead = 0.10 if first else 0.06
        tail_end = c['vend'] + 0.25 * f if last else max(W[-1]['end'], c['vend']) + 0.06
        segs = [[fr(max(0, W[0]['start'] - lead)), None]]; cuts = []
        for x in sorted([x for x in chosen if x['tag'] == tag], key=lambda x: x['i']):
            pw, qw = W[x['i']], W[x['i'] + 1]; tg = TG[x['k']]
            rm = x['gap'] - tg; lo, hi = pw['end'] + 0.04, qw['start'] - 0.04 - rm
            opts = [fr(lo + k / fps) for k in range(int(max(0, hi - lo) * fps) + 1)] or [fr(pw['end'] + max(0.04, tg / 2))]
            F = c['F']
            jump = lambda c0: float(np.abs(F[min(len(F) - 1, round(c0 * fps)) - 1] - F[min(len(F) - 1, round((c0 + rm) * fps))]).mean())
            c0 = min(opts, key=jump); c1 = fr(c0 + rm)
            if c1 - c0 < 2 / fps: continue
            segs[-1][1] = c0; segs.append([c1, None]); cuts.append((pw['text'], round(x['gap'], 2), round(x['gap'] - (c1 - c0), 2)))
        segs[-1][1] = fr(min(D, tail_end))
        for s, e in segs: pieces.append(dict(clip=tag, ci=c['ci'], s=s, e=e, f=f, vend=c['vend'] if last else None))
        report.append(dict(take=tag, said=' '.join(w['text'] for w in W), sts_vs_take_ms=round(float(np.mean(c['d'])) * 1000) if c['d'] else None,
                           cuts=cuts, speed=round(f, 3), last_word_end=round(W[-1]['end'], 2)))
        print(json.dumps(report[-1]), flush=True)

    ins, g, t = [], '', 0.0
    for tag in PICKS: ins += ['-i', f'{d}/raw/{tag}.mp4']
    for k, pc in enumerate(pieces):
        nf = max(1, round((pc['e'] - pc['s']) / pc['f'] * 30)); Dp = nf / 30
        pc['out_s'] = round(t, 4); pc['out_e'] = round(t + Dp, 4); pc['frames'] = nf; t += Dp
        g += (f"[{pc['ci']}:v]trim={pc['s']:.4f}:{pc['e']:.4f},setpts=(PTS-STARTPTS)/{pc['f']:.5f},fps=30,"
              f"tpad=stop_mode=clone:stop_duration=0.1,trim=end_frame={nf},setpts=PTS-STARTPTS[v{k}];")
    g += ''.join(f'[v{k}]' for k in range(len(pieces))) + f'concat=n={len(pieces)}:v=1:a=0[vc];[vc]{crop}scale=1080:1920:flags=lanczos,setsar=1[v]'
    sh('ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', g, '-map', '[v]', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', f'{d}/work/face_v.mov')
    assemble(pieces, lambda clip: f'{d}/work/{clip}_sts.wav', f'{d}/work/voice_cut.wav', f'{d}/work')
    sh('ffmpeg', '-v', 'error', '-y', '-i', f'{d}/work/face_v.mov', '-i', f'{d}/work/voice_cut.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'pcm_s16le', f'{d}/work/face.mov')
    json.dump(dict(pieces=pieces, report=report, total=round(t, 3)), open(f'{d}/work/timeline.json', 'w'), indent=1)
    print(f'{len(pieces)} pieces, {len(pieces) - 1} jump cuts, {t:.2f} s -> {(len(pieces) - 1) / t * 10:.2f} per 10 s (real 0 / 2.0 / 2.7)')


if __name__ == '__main__':
    main()
