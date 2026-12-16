#!/usr/bin/env python3
"""Check animated clips frame by frame before you keep them (free).

  python3 check.py clips/01.mp4 [clips/02.mp4 ...] --out qa/ [--fps 4] [--start photos/01.png --end photos/02.png]
  python3 check.py --plan plan.json --run runs/tv-mount         # every clip in the plan, with its own start/end photos

For each clip it writes qa/<clip>_sheet.jpg (frames every 1/fps s, time stamps on them) and prints:
  start_match / end_match  how close the first and last frames are to the step photos (0 = identical, under ~12 is good).
                           A high end_match means the model never reached the end photo: it will jump at the cut.
  max_jump                 the biggest change between two frames in a row, and when. A spike far above the clip's
                           normal motion is a hidden cut, a flash or a melt. Look at that moment on the sheet.
  still                    share of the clip where almost nothing moves (over ~60% feels dead: speed it up or trim it).
Numbers only point you to the frames. Look at the sheet: hands or people that appear, parts that melt or bend,
text that turns to garbage, objects that pop in or out instead of moving, a camera that warps the room.
"""
import argparse, json, os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw


def frames(path, fps, size=(180, 320)):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fps},scale={size[0]}:{size[1]}', f'{d}/f_%04d.png'], check=True)
        return [Image.open(os.path.join(d, f)).convert('RGB') for f in sorted(os.listdir(d))]


def all_frames(path, size=(90, 160)):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={size[0]}:{size[1]}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.uint8).reshape(-1, size[1], size[0], 3).astype(np.float32)
    return a


def fps_of(path):
    s = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', path],
                       capture_output=True, text=True).stdout.strip()
    n, d = s.split('/')
    return float(n) / float(d)


def diff(a, b):
    return float(np.abs(a - b).mean())


def photo(path, size=(90, 160)):
    im = Image.open(path).convert('RGB')
    # center-crop to 9:16 like the video
    W, H = im.size
    if W / H > 9 / 16:
        w = int(H * 9 / 16); im = im.crop(((W - w) // 2, 0, (W - w) // 2 + w, H))
    else:
        h = int(W * 16 / 9); im = im.crop((0, (H - h) // 2, W, (H - h) // 2 + h))
    return np.asarray(im.resize(size, Image.LANCZOS)).astype(np.float32)


def check(path, out, fps, start=None, end=None):
    name = os.path.splitext(os.path.basename(path))[0]
    F = all_frames(path)
    rate = fps_of(path)
    jumps = np.array([diff(F[i], F[i + 1]) for i in range(len(F) - 1)]) if len(F) > 1 else np.zeros(1)
    res = {'clip': path, 'seconds': round(len(F) / rate, 2), 'frames': len(F),
           'max_jump': round(float(jumps.max()), 1), 'max_jump_at': round(float(jumps.argmax() + 1) / rate, 2),
           'median_motion': round(float(np.median(jumps)), 2),
           'still': round(float((jumps < 0.6).mean()), 2)}
    if start:
        res['start_match'] = round(diff(F[0], photo(start)), 1)
    if end:
        res['end_match'] = round(diff(F[-1], photo(end)), 1)
    flags = []
    if res['max_jump'] > max(12, 6 * res['median_motion']):
        flags.append(f"jump at {res['max_jump_at']}s")
    if res.get('end_match', 0) > 14:
        flags.append('does not land on the end photo')
    if res['still'] > 0.6:
        flags.append('mostly still')
    res['flags'] = flags
    # contact sheet
    ims = frames(path, fps)
    cols = min(len(ims), 10)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 184 + 4, rows * 344 + 4), (15, 15, 15))
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(ims):
        x, y = 4 + (i % cols) * 184, 4 + (i // cols) * 344
        sheet.paste(im, (x, y))
        d.text((x + 3, y + 324), f'{i / fps:.2f}s', fill=(255, 220, 90))
    os.makedirs(out, exist_ok=True)
    res['sheet'] = os.path.join(out, f'{name}_sheet.jpg')
    sheet.save(res['sheet'], quality=82)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('clips', nargs='*')
    ap.add_argument('--out', default='qa')
    ap.add_argument('--fps', type=float, default=4)
    ap.add_argument('--start')
    ap.add_argument('--end')
    ap.add_argument('--plan', help='plan.json: checks every clip against its own step photos')
    ap.add_argument('--run', help='run folder the plan paths are relative to (default: the plan folder)')
    a = ap.parse_args()
    jobs = []
    if a.plan:
        plan = json.load(open(a.plan))
        run = a.run or os.path.dirname(os.path.abspath(a.plan))
        steps = plan['steps']
        for i, c in enumerate(plan['clips']):
            clip = os.path.join(run, c.get('file') or f'clips/{i + 1:02d}.mp4')
            if os.path.exists(clip):
                jobs.append((clip, os.path.join(run, steps[c['from']]['photo']), os.path.join(run, steps[c['to']]['photo'])))
        out = os.path.join(run, 'qa') if a.out == 'qa' else a.out
    else:
        jobs = [(c, a.start, a.end) for c in a.clips]
        out = a.out
    for clip, s, e in jobs:
        r = check(clip, out, a.fps, s, e)
        print(json.dumps(r))


if __name__ == '__main__':
    main()
