#!/usr/bin/env python3
"""Get a folder of real job photos ready (free).

  python3 prep.py ~/Desktop/fan-job --out runs/fan-job [--order name|time] [--crop center|top|bottom]

- puts them in order: by file name (default; name them 01.jpg, 02.jpg...) or by the time the phone took them (--order time)
- turns them upright (phones store the rotation separately), crops to 9:16 and saves photos/01.png, 02.png ... at 1080x1920
- converts HEIC if `sips` (macOS) or pillow-heif is there
- writes photos_sheet.jpg so you can check the order at a glance, and a plan.json with one step per photo
  and one clip per pair, ready for you to fill in the clip prompts

Good input: 6 to 12 photos, same phone, taken from roughly where you stood, one change per photo
(old part off, wire in, new part on, cover on, finished). Big jumps in angle are fine (the reference walks
from the hallway into the attic): the video model turns them into camera moves.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageOps, ExifTags

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = ('.jpg', '.jpeg', '.png', '.webp', '.heic', '.heif')


def taken(path):
    try:
        ex = Image.open(path).getexif()
        for k, v in ex.items():
            if ExifTags.TAGS.get(k) in ('DateTimeOriginal', 'DateTime'):
                return str(v)
        sub = ex.get_ifd(0x8769)
        return str(sub.get(36867, '')) or os.path.getmtime(path)
    except Exception:
        return str(os.path.getmtime(path))


def load(path, tmp):
    if path.lower().endswith(('.heic', '.heif')):
        try:
            import pillow_heif  # noqa
            pillow_heif.register_heif_opener()
        except ImportError:
            out = os.path.join(tmp, os.path.basename(path) + '.jpg')
            if shutil.which('sips'):
                subprocess.run(['sips', '-s', 'format', 'jpeg', path, '--out', out], capture_output=True, check=True)
                path = out
            else:
                raise SystemExit('HEIC photo: pip install pillow-heif, or export them as JPG')
    return ImageOps.exif_transpose(Image.open(path)).convert('RGB')


def to916(im, where):
    W, H = im.size
    if W / H > 9 / 16:
        w = int(H * 9 / 16)
        return im.crop(((W - w) // 2, 0, (W - w) // 2 + w, H))
    h = int(W * 16 / 9)
    y = {'top': 0, 'bottom': H - h}.get(where, (H - h) // 2)
    return im.crop((0, y, W, y + h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--out', required=True)
    ap.add_argument('--order', choices=['name', 'time'], default='name')
    ap.add_argument('--crop', choices=['center', 'top', 'bottom'], default='center')
    a = ap.parse_args()
    files = [os.path.join(a.folder, f) for f in os.listdir(a.folder) if f.lower().endswith(EXT)]
    files.sort(key=(lambda p: taken(p)) if a.order == 'time' else (lambda p: os.path.basename(p).lower()))
    if len(files) < 2:
        raise SystemExit('need at least 2 photos')
    os.makedirs(os.path.join(a.out, 'photos'), exist_ok=True)
    tmp = tempfile.mkdtemp()
    steps = []
    for i, f in enumerate(files):
        im = to916(load(f, tmp), a.crop).resize((1080, 1920), Image.LANCZOS)
        dst = os.path.join('photos', f'{i + 1:02d}.png')
        im.save(os.path.join(a.out, dst))
        steps.append({'photo': dst, 'what': f'from {os.path.basename(f)}'})
        print(dst, '<-', os.path.basename(f))
    plan = {'job': 'WHAT THE JOB IS', 'hook': ['How to install', 'A ___'], 'hook_seconds': 3.0, 'cover_at': 0.4,
            'steps': steps,
            'clips': [{'from': i, 'to': i + 1, 'seconds': 5, 'file': f'clips/{i + 1:02d}.mp4',
                       'prompt': 'Handheld phone video, a little natural hand shake. WHAT MOVES BY ITSELF BETWEEN THESE TWO PHOTOS. '
                                 'Nobody is in the shot, no hands, no people. Real materials, realistic physics, smooth motion.'}
                      for i in range(len(steps) - 1)],
            'music': {'file': 'music.mp3', 'start': 0, 'lufs': -14, 'fade': 1.2}}
    pp = os.path.join(a.out, 'plan.json')
    if not os.path.exists(pp):
        json.dump(plan, open(pp, 'w'), indent=2)
        print('wrote', pp)
    subprocess.run([sys.executable, os.path.join(HERE, 'sheet.py'), *[os.path.join(a.out, s['photo']) for s in steps],
                    '--out', os.path.join(a.out, 'photos_sheet.jpg'), '--height', '480', '--cols', '6'], check=True)


if __name__ == '__main__':
    main()
