#!/usr/bin/env python3
"""Turns plan.json into a cast sheet, stills, clips and music on VidLab, in parallel. Every paid call is logged by vl.py.

  python3 shots.py quote   runs/x/plan.json                # free: shot count, seconds of video, the total on every config
  python3 shots.py cast    runs/x/plan.json                # refs/cast.png (one image, 4 faces) cut into refs/<who>.png
  python3 shots.py images  runs/x/plan.json [--only s01,s02] [--model gpt-image-2]
  python3 shots.py clips   runs/x/plan.json [--only s03] [--model seedance-1.0-pro-fast] [--res 480p]
  python3 shots.py music   runs/x/plan.json                # one Suno instrumental, $0.08 (or: sound.py makes one in code, $0)
  python3 shots.py receipt runs/x/plan.json                # cost.json from the ledger

Shot length = the plan's "secs", made longer when its dialogue line needs more room (voice.py writes vo/lines.json).
Shots with "still": true get no clip: build.py moves the camera over the still in code ($0).
"""
import argparse, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
VL = os.path.join(HERE, 'vl.py')
IMG_USD = {'gpt-image-2': 0.03, 'nano-banana-2-lite': 0.02, 'flux-3-klein': 0.01, 'seedream-5.0-flash': 0.02, 'nano-banana-2.1': 0.03}
CLIP_USD_S = {('seedance-1.0-pro-fast', '480p'): 0.015, ('seedance-1.0-pro-fast', '720p'): 0.03,
              ('seedance-1.0-pro-fast', '1080p'): 0.06, ('wan-4-preview', '480p'): 0.025, ('seedance-2.0-mini', '480p'): 0.03,
              ('kling-2.6-std', '720p'): 0.05}
MUSIC_USD = 0.08
LEAD, TAIL = 0.35, 0.55   # a line starts this long after its shot starts, and the shot runs at least this long after it


def load(p):
    return json.load(open(p)), os.path.dirname(os.path.abspath(p))


def lines(run):
    f = os.path.join(run, 'vo', 'lines.json')
    return json.load(open(f)) if os.path.exists(f) else {}


def timeline(plan, run):
    """[(start, end)] of every shot on the final film"""
    ln = lines(run)
    out, t = [], 0.0
    for s in plan['shots']:
        d = s.get('secs', 3.0)
        if s.get('line'):
            v = ln.get(s['id'])
            need = v['dur'] if v else 0.45 * len(s['line']['text'].split()) + 0.4   # estimate before the voices exist
            d = max(d, LEAD + need + TAIL)
        out.append((t, t + d))
        t += d
    return out


def clip_seconds(span):
    return max(2, min(12, math.ceil(span[1] - span[0] - 0.15)))   # build.py eases a clip up to 15% slower to fill the span


def prompt(plan, s, keys):
    parts = []
    cast = plan['cast']
    who = s.get('cast', [])
    if keys:
        parts.append('The attached reference photos show, in order: ' + ', '.join(keys) + '. Keep each person\'s face, age, '
                     'hair and clothes exactly as in their photo. Do NOT copy the photo\'s pose, background or framing. '
                     'Make a NEW film frame with its own camera angle:')
    parts.append(s['image'])
    if who:
        parts.append('In this frame: ' + ' '.join(f'{k}: {cast[k]}' for k in who if k in cast))
    people = [k for k in who if k in plan.get('people', [])]
    hands_only = 'hands only' in s['image'].lower()
    if not s.get('world', True) or hands_only or s.get('still'):
        pass
    elif not people:
        parts.append('No people in this frame.')
    else:
        parts.append(f'Only {" and ".join(people)} appear{"s" if len(people) == 1 else ""} in this frame, each exactly once. No other people.')
    parts.append(plan['style'])
    return '\n\n'.join(parts)


def run_vl(args):
    r = subprocess.run([sys.executable, VL] + args, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    print('\n'.join(out[-3:]), flush=True)
    return r.returncode


def cmd_cast(plan, run, a):
    """one image with the four faces (a 2x2 grid), then cut into one ref per person. Ages: same face, older."""
    os.makedirs(os.path.join(run, 'refs'), exist_ok=True)
    order = plan.get('cast_grid') or [k for k in plan['people']][:4]
    p = ('Casting reference sheet for a live-action short film. ' + plan['cast_sheet'] + '\n\n' +
         ' '.join(f'{k}: {plan["cast"][k]}' for k in order) + '\n\n' + plan['style'])
    open(os.path.join(run, 'refs', 'cast.txt'), 'w').write(p)
    if not a.crop_only:
        rc = run_vl(['image', '--run', run, '--what', 'cast sheet', '--prompt-file', os.path.join(run, 'refs', 'cast.txt'),
                     '--out', os.path.join(run, 'refs', 'cast.png'), '--model', a.model, '--aspect', '1:1'] + (['--quote'] if a.quote else []))
        if rc or a.quote:
            return
    from PIL import Image
    im = Image.open(os.path.join(run, 'refs', 'cast.png')).convert('RGB')
    W, H = im.size
    cols = 2
    rows = math.ceil(len(order) / cols)
    plan['refs'] = {}
    for i, k in enumerate(order):
        c, r = i % cols, i // cols
        pad = int(W * 0.012)
        box = (c * W // cols + pad, r * H // rows + pad, (c + 1) * W // cols - pad, (r + 1) * H // rows - pad)
        out = f'refs/{k.lower()}.png'
        im.crop(box).save(os.path.join(run, out))
        plan['refs'][k] = out
        print(f'{k} -> {out}')
    json.dump(plan, open(a.plan, 'w'), indent=1)


def cmd_images(plan, run, a):
    os.makedirs(os.path.join(run, 'shots'), exist_ok=True)
    os.makedirs(os.path.join(run, 'prompts'), exist_ok=True)
    refs = plan.get('refs', {})
    jobs = []
    for s in plan['shots']:
        if a.only and s['id'] not in a.only.split(','):
            continue
        keys = [k for k in s.get('cast', []) if k in refs and os.path.exists(os.path.join(run, refs[k]))]
        pf = os.path.join(run, 'prompts', s['id'] + '.txt')
        open(pf, 'w').write(prompt(plan, s, keys))
        model = a.model if a.model_set else s.get('model', plan.get('image_model', a.model))
        out = os.path.join(run, 'shots', s['id'] + (f'_{model}' if a.tag_model else '') + '.png')
        args = ['image', '--run', run, '--what', f'{s["id"]} still' + (f' {model}' if a.tag_model else ''), '--prompt-file', pf,
                '--out', out, '--model', model]
        for k in keys:
            args += ['--ref', os.path.join(run, refs[k])]
        jobs.append(args)
    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(run_vl, jobs))
    borders(run, [j[j.index('--out') + 1] for j in jobs])


def borders(run, paths):
    """gpt-image-2 sometimes draws the picture smaller with white or black bands around it: flag those for a re-roll"""
    from PIL import Image
    import numpy as np
    for p in paths:
        if not os.path.exists(p):
            print(f'MISSING {os.path.basename(p)} (refused or failed: reword and run --only again)')
            continue
        a = np.asarray(Image.open(p).convert('L').resize((90, 160)), np.float32)
        for name, band in (('top', a[:8]), ('bottom', a[-8:]), ('left', a[:, :5]), ('right', a[:, -5:])):
            if band.std() < 4 and (band.mean() > 235 or band.mean() < 12):
                print(f'BORDER {os.path.basename(p)}: flat band on the {name}. Re-roll it (--only).')
                break


def cmd_clips(plan, run, a):
    os.makedirs(os.path.join(run, 'clips'), exist_ok=True)
    spans = timeline(plan, run)
    jobs = []
    for s, sp in zip(plan['shots'], spans):
        if a.only and s['id'] not in a.only.split(','):
            continue
        if s.get('still'):
            continue
        secs = clip_seconds(sp)
        mp = os.path.join(run, 'prompts', s['id'] + '_motion.txt')
        open(mp, 'w').write(s['motion'] + ' ' + plan.get('motion_suffix', ''))
        out = os.path.join(run, 'clips', s['id'] + (f'_{a.res}' if a.tag_model else '') + '.mp4')
        jobs.append(['clip', '--run', run, '--what', f'{s["id"]} clip {secs}s {a.res}', '--start', os.path.join(run, 'shots', s['id'] + '.png'),
                     '--prompt-file', mp, '--seconds', str(secs), '--out', out, '--model', a.model, '--res', a.res])
    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(run_vl, jobs))


def cmd_music(plan, run, a):
    os.makedirs(os.path.join(run, 'music'), exist_ok=True)
    run_vl(['music', '--run', run, '--what', 'music', '--prompt', plan['music']['prompt'], '--out', os.path.join(run, 'music', 'suno.mp3')]
           + (['--quote'] if a.quote else []))


def cmd_quote(plan, run, a):
    spans = timeline(plan, run)
    n = len(plan['shots'])
    secs = [clip_seconds(sp) for s, sp in zip(plan['shots'], spans) if not s.get('still')]
    print(f'{n} shots, film {spans[-1][1]:.1f} s, {len(secs)} clips = {sum(secs)} s of video, {n - len(secs)} stills moved in code')
    mixed = 0.03 + sum(IMG_USD.get(s.get('model', plan.get('image_model', 'gpt-image-2')), 0.03) for s in plan['shots'])
    print(f'THIS PLAN as written (its own image models, 480p clips, Suno): ${mixed + 0.015 * sum(secs) + MUSIC_USD:.2f}\n')
    print(f'{"stills on":<22}{"clips on":<34}{"music":>8}{"TOTAL":>9}')
    for im in ('gpt-image-2', 'nano-banana-2-lite', 'flux-3-klein'):
        img = (n + 1) * IMG_USD[im]
        for (m, res), p in CLIP_USD_S.items():
            if (m, res) not in (('seedance-1.0-pro-fast', '480p'), ('seedance-1.0-pro-fast', '720p'), ('wan-4-preview', '480p')):
                continue
            tot = img + p * sum(secs) + MUSIC_USD
            mark = '   <-- default' if (im, m, res) == ('gpt-image-2', 'seedance-1.0-pro-fast', '480p') else ''
            print(f'{im:<22}{m + " " + res:<34}{MUSIC_USD:>8.2f}{tot:>9.2f}{mark}')
    base = (n + 1) * 0.03 + 0.015 * sum(secs) + MUSIC_USD
    print(f'\nESTIMATE (default): ${base:.2f} if every shot lands first time, ${base + 3 * 0.03 + 2 * 3 * 0.015:.2f} with 3 still and 2 clip re-rolls.')
    print('Dialogue voices are billed on your ElevenLabs plan (about 15 characters a second of dialogue; the free plan covers it).')


def cmd_receipt(plan, run, a):
    rows = [json.loads(l) for l in open(os.path.join(run, 'ledger.jsonl')) if l.strip()]
    tot = {}
    for x in rows:
        b = x.get('bucket', 'video')
        tot.setdefault(b, [0.0, 0])
        tot[b][0] += x['usd']; tot[b][1] += 1
    vid = [x for x in rows if x.get('bucket', 'video') == 'video']
    part = lambda key: round(sum(x['usd'] for x in vid if key in x['what']), 3)
    chars = 0
    lf = os.path.join(run, 'vo', 'lines.json')
    if os.path.exists(lf):
        chars = sum(len(v['text']) for v in json.load(open(lf)).values())
    out = {'video_usd': round(tot.get('video', [0])[0], 3), 'cast_usd': part('cast'), 'stills_usd': part('still'),
           'clips_usd': part('clip'), 'music_usd': part('music'), 'paid_calls': len(vid), 'elevenlabs_chars': chars,
           'film_seconds': round(timeline(plan, run)[-1][1], 1),
           'buckets': {b: {'usd': round(u, 3), 'calls': n} for b, (u, n) in tot.items()}}
    json.dump(out, open(os.path.join(run, 'cost.json'), 'w'), indent=2)
    print(f"THIS FILM on VidLab: ${out['video_usd']:.2f} (cast ${out['cast_usd']:.2f}, stills ${out['stills_usd']:.2f}, "
          f"clips ${out['clips_usd']:.2f}, music ${out['music_usd']:.2f}, {out['paid_calls']} paid calls)")
    if len(tot) > 1:
        print('Other buckets (tests, not this film): ' + ', '.join(f'{b} ${u:.2f}' for b, (u, n) in tot.items() if b != 'video'))
    print(f"Dialogue: {chars} characters on your ElevenLabs plan.  -> cost.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['quote', 'cast', 'images', 'clips', 'music', 'receipt'])
    ap.add_argument('plan')
    ap.add_argument('--only')
    ap.add_argument('--model')
    ap.add_argument('--res', default='480p')
    ap.add_argument('--parallel', type=int, default=8)
    ap.add_argument('--quote', action='store_true')
    ap.add_argument('--crop-only', action='store_true', help='cast: cut refs from an existing refs/cast.png, spend nothing')
    ap.add_argument('--tag-model', action='store_true', help='write shots/s01_<model>.png, to compare models side by side')
    a = ap.parse_args()
    a.model_set = bool(a.model)
    plan, run = load(a.plan)
    if a.cmd == 'clips':
        a.model = a.model or 'seedance-1.0-pro-fast'
    else:
        a.model = a.model or 'gpt-image-2'
    {'quote': cmd_quote, 'cast': cmd_cast, 'images': cmd_images, 'clips': cmd_clips, 'music': cmd_music,
     'receipt': cmd_receipt}[a.cmd](plan, run, a)


if __name__ == '__main__':
    main()
