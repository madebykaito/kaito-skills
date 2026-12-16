#!/usr/bin/env python3
"""One command: plan.json -> video.mp4 (1080x1920, 30 fps, sound) + cover.jpg + sheet.jpg. $0: Blender + code, no AI.

  python3 make.py runs/x/plan.json                         # the video
  python3 make.py runs/x/plan.json --stills 0.6,4,11.5,13  # only those moments -> runs/x/stills.jpg (fast check)
  python3 make.py runs/x/plan.json --preview               # half size, fewer samples (quick full pass)

Steps: rig.py poses every frame (IK keeps feet/hands planted) -> anim.json -> Blender (headless) renders the figures
and props on a transparent background -> compose.py draws the background, spotlights, text, weeks, bars -> music.py
makes the sound -> ffmpeg. The Blender pass is cached: change only text/timing/colors and it re-composes in seconds.
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compose  # noqa: E402
import rig  # noqa: E402

BLENDER_PATHS = [os.environ.get('BLENDER', ''), '/Applications/Blender.app/Contents/MacOS/Blender',
                 shutil.which('blender') or '', '/usr/bin/blender', '/snap/bin/blender']

STYLES = {
    # side view, the "Light vs heavy" look
    'toon': dict(camera=dict(dist=7.0, yaw=0.0, height=0.74, target_z=0.74, px_per_m=262), spacing=1.83, yaw=4.0,
                 pole=True, border=[0, 560, 1080, 1280], samples=24),
    # 3/4 view mannequin, the "Full vs half squat" look
    'pearl': dict(camera=dict(dist=6.0, yaw=0.0, height=1.75, target_z=0.55, px_per_m=238), spacing=1.85,
                  yaw=-44.0, pole=False, border=[0, 470, 1080, 1420], samples=32),
}

PLATES = {  # radius, thickness (m). toon plates are drawn bigger than life, like the reference
    'toon': {'light': [[0.175, 0.05]], 'heavy': [[0.285, 0.085]] * 3, 'none': []},
    'pearl': {'light': [[0.16, 0.035]], 'heavy': [[0.225, 0.06]] * 3, 'medium': [[0.225, 0.06]] * 2,
              'none': []},
}


def find_blender():
    for p in BLENDER_PATHS:
        if p and os.path.exists(p):
            return p
    sys.exit('Blender not found. Install it free from blender.org (or set BLENDER=/path/to/blender).')


def qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return [w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2]


def placer(pos, yaw_deg, shift=0.0):
    y = math.radians(yaw_deg)
    R = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    q = [math.cos(y / 2), 0, 0, math.sin(y / 2)]
    pos = np.array(pos, float)
    sh = np.array([shift, 0.0, 0.0])

    def f(loc, quat=None):
        L = R @ (np.asarray(loc, float) + sh) + pos
        return [round(float(v), 5) for v in L] + ([round(float(v), 6) for v in qmul(q, quat)] if quat is not None
                                                  else [])
    return f, q


def colour(plan, c):
    c = plan.get('colors', {}).get(c, compose.COL.get(c, c))
    return c


def build_anim(plan, size, percent=100, samples=None, only=None):
    style = plan.get('style', 'toon')
    S = dict(STYLES[style])
    S.update(plan.get('stage', {}))
    cam = dict(STYLES[style]['camera'])
    cam.update(plan.get('camera', {}))
    B = rig.BODIES[style]
    fps = plan.get('fps', 30)
    N = int(round(plan['duration'] * fps))
    n = len(plan['sides'])
    def cam_at(c):
        D, yaw = c['dist'], math.radians(c['yaw'])
        tg = [c.get('target_x', 0.0), 0.0, c['target_z']]
        lc = [tg[0] + D * math.sin(yaw), -D * math.cos(yaw), c['height']]
        return lc, tg, c['px_per_m'] * D * 36 / max(size)

    moves = plan.get('camera_moves')     # [{"t": 0, "dist": ...}, {"t": 2.8, ...}] eased between keys
    frames = only if only is not None else range(N)
    cam_keys = None
    anchor_frame = 0
    if moves:
        ks = []
        for mv in moves:
            c = dict(cam)
            c.update({k: v for k, v in mv.items() if k not in ('t', 'dur')})
            ks.append((mv['t'], mv.get('dur', 0.9), c))
        cam_keys = []
        for f in frames:
            t = f / fps
            c = ks[0][2]
            for (t1, d1, c1) in ks[1:]:
                if t >= t1:
                    e = compose.ease((t - t1) / d1)
                    c = {k: c[k] + (c1[k] - c[k]) * e if isinstance(c[k], (int, float)) else c1[k] for k in c}
            lc, tg, ln = cam_at(c)
            cam_keys.append(lc + tg + [ln])
        cam = ks[-1][2]
        last = int(round((ks[-1][0] + ks[-1][1]) * fps))
        anchor_frame = (min(range(len(frames)), key=lambda k: abs(frames[k] - last)) if only is not None
                        else min(N - 1, last))
    loc, tgt, lens = cam_at(cam)
    A = {'style': style, 'fps': fps, 'frames': N, 'size': size, 'percent': percent,
         'samples': samples or S['samples'], 'border': S.get('border'),
         'camera': {'loc': loc, 'look_at': tgt, 'lens': lens, 'keys': cam_keys}, 'figures': [], 'props': [],
         'anchors': {}, 'anchor_frame': anchor_frame}
    for k in ('outline', 'outline_m', 'plate_outline', 'spot_w', 'fill_w', 'rim_w', 'beam_a', 'beam_bot', 'pool_r',
              'pool_a', 'beam_h', 'pool_k'):
        if k in plan.get('render', {}):
            A[k] = plan['render'][k]
    for i, side in enumerate(plan['sides']):
        x = (i - (n - 1) / 2) * S['spacing'] + side.get('dx', 0.0)
        place = [x, side.get('dy', 0.0), 0.0]
        yaw_s = side.get('yaw')
        if yaw_s is None:
            yaw_s = S['yaw'] - (94.0 if style == 'toon' and side['exercise'] in rig.FRONT_VIEW else 0.0)
        else:
            yaw_s = S['yaw'] + yaw_s
        put, _ = placer(place, yaw_s, rig.CENTER.get(side['exercise'], 0.0))
        anchor_put, _ = placer(place, yaw_s)
        ex = rig.EXERCISES[side['exercise']]
        prm = dict(side.get('params', {}))
        if isinstance(prm.get('plates'), str):
            prm['plates'] = PLATES[style][prm['plates']]
        tempo = side.get('tempo', [0.8, 0.1, 0.8, 0.3])
        rng = side.get('range', [0.0, 1.0])
        F = {'name': side['label'], 'place': place, 'parts': None, 'xf': []}
        props = None
        for f in frames:
            t = f / fps
            a = rig.amount(t, tempo, side.get('offset', 0.0), rng)
            pose = ex(a, prm, B)
            J = rig.solve(pose, B)
            parts = rig.segments(J, B, style)
            if F['parts'] is None:
                F['parts'] = []
                for q in parts:
                    if q[0] == 'capsule':
                        F['parts'].append({'name': q[1], 'kind': 'capsule', 'ra': q[4], 'rb': q[5],
                                           'len': float(np.linalg.norm(q[3] - q[2]))})
                    else:
                        F['parts'].append({'name': q[1], 'kind': 'ellipsoid', 'radii': list(q[4])})
            F['xf'].append([put(*rig.part_transform(q)[:2]) for q in parts])
            pp = pose.get('props', [])
            if props is None:
                props = []
                for pr in pp:
                    d = {'kind': pr['type']}
                    if pr['type'] == 'barbell':
                        d.update(plates=pr.get('plates') or PLATES[style]['light'],
                                 plate_color=colour(plan, side.get('plate_color', '#1b1d22' if style == 'toon'
                                                                   else '#2a2c31')),
                                 bar_len=prm.get('bar_len', 1.45 if style == 'toon' else 1.55),
                                 inner=prm.get('inner', 0.46 if style == 'toon' else 0.42), xf=[])
                        if style == 'pearl':
                            d['hub_r'] = 0.035
                    elif pr['type'] == 'dumbbell':
                        d.update(size=pr.get('size', 0.06), color=side.get('plate_color'), xf=[])
                    elif pr['type'] == 'mat':
                        if style == 'toon':
                            continue
                        d.update(loc=put([-rig.CENTER.get(side['exercise'], 0.0), 0, 0.012])[:3])
                    props.append(d)
            k = 0
            for pr in pp:
                if pr['type'] == 'mat' and style == 'toon':
                    continue
                if 'xf' in props[k]:
                    props[k]['xf'].append(put(pr['centre'], [1, 0, 0, 0]))
                k += 1
        glows = []
        for gg in plan.get('glow', []):
            if gg['side'] != i:
                continue
            keys = [[k, compose.fade(f / fps, gg['from'], gg.get('to'), gg.get('fade', 0.4))] for k, f in
                    enumerate(frames)]
            col = colour(plan, gg.get('color', side.get('color', 'w')))
            if gg.get('muscles'):
                glows.append({'segs': sorted({s for mm in gg['muscles'] for s in rig.MUSCLES[mm]}), 'color': col,
                              'keys': keys})
            if gg.get('spot'):
                F['tint_color'], F['tint_keys'] = col, keys
        if glows:
            F['glows'] = glows
        A['figures'].append(F)
        A['props'] += props
        if S.get('pole') and side['exercise'] not in rig.CENTER and side['exercise'] not in rig.FRONT_VIEW:
            px = put([-0.075, 0.30, 0.0])[:3]
            A['props'].append({'kind': 'pole', 'a': px, 'b': [px[0], px[1], 1.70]})
        A['anchors'][f's{i}_base'] = anchor_put([0.02, 0, 0.0])[:3]
        A['anchors'][f's{i}_top'] = anchor_put([0.02, 0, 1.78])[:3]
    if only is not None:
        # Blender keyframes frame k = the k-th requested frame
        A['frames'] = len(only)
        A['only'] = list(range(len(only)))
    return A


def run_blender(A, frames_dir):
    os.makedirs(frames_dir, exist_ok=True)
    ap = os.path.join(frames_dir, 'anim.json')
    body = json.dumps(A, separators=(',', ':'))
    h = hashlib.md5(body.encode() + open(os.path.join(HERE, 'render_blender.py'), 'rb').read()).hexdigest()
    hp = os.path.join(frames_dir, 'anim.md5')
    have = all(os.path.exists(os.path.join(frames_dir, f'f_{k + 1:04d}.png')) for k in range(A['frames']))
    if have and os.path.exists(hp) and open(hp).read() == h:
        print('figures: cached', flush=True)
        return
    for fn in os.listdir(frames_dir):
        if fn.startswith('f_') and fn.endswith('.png'):
            os.remove(os.path.join(frames_dir, fn))
    open(ap, 'w').write(body)
    t0 = time.time()
    cmd = [find_blender(), '-b', '--factory-startup', '-noaudio', '-P', os.path.join(HERE, 'render_blender.py'), '--',
           ap, frames_dir]
    p = subprocess.run(cmd, capture_output=True, text=True)
    log = p.stdout + p.stderr
    open(os.path.join(frames_dir, 'blender.log'), 'w').write(log)
    if p.returncode != 0 or 'Traceback' in log:
        print(log[-4000:])
        sys.exit('Blender failed (see blender.log)')
    open(hp, 'w').write(h)
    print(f'figures: {A["frames"]} frames in {time.time() - t0:.0f}s', flush=True)


_R = None


def _init(plan, screen):
    global _R
    _R = compose.Reel(plan, screen)


def _job(args):
    t, png, scale = args
    fig = Image.open(png).convert('RGBA') if png and os.path.exists(png) else None
    if fig is not None and fig.size != (compose.W, compose.H):
        fig = fig.resize((compose.W, compose.H), Image.LANCZOS)
    im = _R.frame(t, fig)
    if scale != 1:
        im = im.resize((int(compose.W * scale), int(compose.H * scale)), Image.LANCZOS)
    return im.tobytes()


def events(plan):
    ev = []
    wk = plan.get('weeks')
    if wk:
        for k in range(wk['count']):
            ev.append({'t': wk['start'] + k * wk['each'], 'type': 'tick'})
    T = plan['timeline']
    if plan.get('verdict'):
        ev.append({'t': T['verdict'] - 0.15, 'type': 'whoosh'})
        for ln in plan['verdict'].get('lines', []):
            ev.append({'t': ln['at'], 'type': 'pop'})
    for m in plan.get('metrics', []):
        if m.get('chip_at', m.get('at')) is not None:
            ev.append({'t': m.get('chip_at', m.get('at')), 'type': 'pop', 'gain': 0.6})
    if T.get('outro'):
        ev.append({'t': T['outro'] - 0.15, 'type': 'whoosh', 'gain': 0.7})
    return ev


def sheet(paths_or_imgs, out, cols=8, h=480):
    ims = [Image.open(p) if isinstance(p, str) else p for p in paths_or_imgs]
    w = int(h * ims[0].width / ims[0].height)
    rows = math.ceil(len(ims) / cols)
    S = Image.new('RGB', (w * min(cols, len(ims)), h * rows), (0, 0, 0))
    for i, im in enumerate(ims):
        S.paste(im.convert('RGB').resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
    S.save(out, quality=88)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan')
    ap.add_argument('--stills', help='comma-separated seconds: render only these moments into stills.jpg')
    ap.add_argument('--preview', action='store_true', help='half size, fewer samples')
    ap.add_argument('--workers', type=int, default=max(2, (os.cpu_count() or 4) - 2))
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    run = os.path.dirname(os.path.abspath(a.plan))
    fps = plan.get('fps', 30)
    size = [compose.W, compose.H]
    t_all = time.time()

    if a.stills:
        ts = [float(x) for x in a.stills.split(',')]
        fr = [int(round(t * fps)) for t in ts]
        A = build_anim(plan, size, only=fr)
        fd = os.path.join(run, 'stills_frames')
        run_blender(A, fd)
        scr = json.load(open(os.path.join(fd, 'screen.json')))
        R = compose.Reel(plan, scr)
        ims = []
        for k, t in enumerate(ts):
            fig = Image.open(os.path.join(fd, f'f_{k + 1:04d}.png')).convert('RGBA')
            im = R.frame(t, fig)
            im.save(os.path.join(fd, f'still_{t:05.2f}.jpg'), quality=92)
            ims.append(im)
        print(sheet(ims, os.path.join(run, 'stills.jpg'), cols=len(ims), h=960))
        print(f'done in {time.time() - t_all:.0f}s')
        return

    pct = 50 if a.preview else 100
    A = build_anim(plan, size, percent=pct, samples=12 if a.preview else None)
    fd = os.path.join(run, 'frames_preview' if a.preview else 'frames')
    t0 = time.time()
    run_blender(A, fd)
    t_fig = time.time() - t0
    scr = json.load(open(os.path.join(fd, 'screen.json')))
    if pct != 100:
        scr = {k: [v[0] * 100 / pct, v[1] * 100 / pct] for k, v in scr.items()}  # screen.json is in render pixels

    # sound
    evp = os.path.join(run, 'events.json')
    json.dump(events(plan), open(evp, 'w'), indent=1)
    wav = os.path.join(run, 'audio.wav')
    mu = plan.get('music', {})
    if mu.get('file'):
        wav = mu['file']
    else:
        subprocess.run([sys.executable, os.path.join(HERE, 'music.py'), '--dur', str(plan['duration']), '--out', wav,
                        '--events', evp, '--bpm', str(mu.get('bpm', 100)), '--seed', str(mu.get('seed', 3))],
                       check=True, capture_output=True)

    # compose + encode
    N = A['frames']
    scale = pct / 100
    out = os.path.join(run, 'video_preview.mp4' if a.preview else 'video.mp4')
    ow, oh = int(compose.W * scale), int(compose.H * scale)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{ow}x{oh}',
                           '-r', str(fps), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags',
                           '+faststart', out], stdin=subprocess.PIPE)
    t0 = time.time()
    jobs = [(f / fps, os.path.join(fd, f'f_{f + 1:04d}.png'), scale) for f in range(N)]
    with Pool(a.workers, initializer=_init, initargs=(plan, scr)) as pool:
        for raw in pool.imap(_job, jobs, chunksize=4):
            ff.stdin.write(raw)
    ff.stdin.close()
    ff.wait()
    t_ui = time.time() - t0

    # cover + sheet
    if not a.preview:
        _init(plan, scr)
        ct = plan.get('cover_t', 1.3)
        f = int(round(ct * fps))
        im = Image.frombytes('RGB', (compose.W, compose.H), _job((ct, os.path.join(fd, f'f_{f + 1:04d}.png'), 1)))
        im.save(os.path.join(run, 'cover.jpg'), quality=93)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', 'fps=1,scale=270:480,tile=8x2', '-frames:v',
                        '1', os.path.join(run, 'sheet.jpg')], check=True)
    rep = {'frames': N, 'figures_s': round(t_fig, 1), 'compose_s': round(t_ui, 1),
           'total_s': round(time.time() - t_all, 1), 'cost_usd': 0}
    json.dump(rep, open(os.path.join(run, 'render_report.json'), 'w'), indent=1)
    print(out, rep)


if __name__ == '__main__':
    main()
