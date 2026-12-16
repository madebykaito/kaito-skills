#!/usr/bin/env python3
"""Close-ups that stay consistent with the wide shot (free, no AI).

The reference reel walks the camera in to the work and back out again. Asking an image model for
"the same room but closer" drifts. Cropping is exact, so:

  crop   cut a 9:16 close-up out of a wide step photo (the "camera walks in" frame)
         python3 zoom.py crop wide.png --out close_base.png --cx 0.5 --top 0.255 --width 0.46
         (cx = center x as a fraction of the width, top = crop top as a fraction of the height,
          width = crop width as a fraction of the width; the box is saved next to --out as .box.json)

  paste  put an edited close-up back into the wide photo at the same place (the "camera walks out" frame),
         with a soft edge so the seam does not show. Then edit the wide result for the next step.
         python3 zoom.py paste wide.png close_edited.png --box close_base.box.json --out wide_next_base.png
"""
import argparse, json, os
from PIL import Image, ImageFilter


def crop(a):
    im = Image.open(a.image).convert('RGB')
    W, H = im.size
    w = int(W * a.width)
    h = int(w * 16 / 9)
    x0 = int(W * a.cx - w / 2)
    y0 = int(H * a.top)
    x0 = max(0, min(W - w, x0))
    y0 = max(0, min(H - h, y0))
    box = [x0, y0, x0 + w, y0 + h]
    im.crop(box).resize((1080, 1920), Image.LANCZOS).save(a.out)
    side = os.path.splitext(a.out)[0] + '.box.json'
    json.dump({'box': box, 'size': [W, H]}, open(side, 'w'))
    print(a.out, box, '->', side)


def paste(a):
    wide = Image.open(a.image).convert('RGB')
    info = json.load(open(a.box))
    sx = wide.width / info['size'][0]
    sy = wide.height / info['size'][1]
    x0, y0, x1, y1 = info['box']
    x0, x1, y0, y1 = round(x0 * sx), round(x1 * sx), round(y0 * sy), round(y1 * sy)
    close = Image.open(a.close).convert('RGB').resize((x1 - x0, y1 - y0), Image.LANCZOS)
    f = max(4, int((x1 - x0) * a.feather))
    mask = Image.new('L', close.size, 0)
    mask.paste(255, (f, f, close.width - f, close.height - f))
    mask = mask.filter(ImageFilter.GaussianBlur(f / 2))
    wide.paste(close, (x0, y0), mask)
    wide.save(a.out)
    print(a.out)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('crop')
    c.add_argument('image')
    c.add_argument('--out', required=True)
    c.add_argument('--cx', type=float, default=0.5)
    c.add_argument('--top', type=float, default=0.25)
    c.add_argument('--width', type=float, default=0.5)
    p = sub.add_parser('paste')
    p.add_argument('image', help='the wide photo')
    p.add_argument('close', help='the edited close-up')
    p.add_argument('--box', required=True, help='the .box.json that crop wrote')
    p.add_argument('--out', required=True)
    p.add_argument('--feather', type=float, default=0.03)
    a = ap.parse_args()
    crop(a) if a.cmd == 'crop' else paste(a)


if __name__ == '__main__':
    main()
