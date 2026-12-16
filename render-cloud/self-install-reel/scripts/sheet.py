#!/usr/bin/env python3
"""Put images side by side in one labeled sheet, so you can check a set of step photos (or two takes) at a glance.

  python3 sheet.py photos/*.png --out sheet.jpg [--height 640] [--cols 5] [--labels "01,02,03"]

Default labels are the file names. Free.
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'TikTokSans.ttf')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('images', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--height', type=int, default=640)
    ap.add_argument('--cols', type=int, default=0, help='images per row (default: all in one row, max 6)')
    ap.add_argument('--labels', help='comma separated labels, one per image')
    a = ap.parse_args()
    labels = a.labels.split(',') if a.labels else [os.path.splitext(os.path.basename(p))[0] for p in a.images]
    ims = []
    for p in a.images:
        im = Image.open(p).convert('RGB')
        ims.append(im.resize((round(im.width * a.height / im.height), a.height), Image.LANCZOS))
    cols = a.cols or min(len(ims), 6)
    rows = (len(ims) + cols - 1) // cols
    cw = max(im.width for im in ims)
    lab = 34
    sheet = Image.new('RGB', (cols * (cw + 8) + 8, rows * (a.height + lab + 8) + 8), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(FONT, 24)
    except Exception:
        f = ImageFont.load_default()
    for i, im in enumerate(ims):
        x = 8 + (i % cols) * (cw + 8)
        y = 8 + (i // cols) * (a.height + lab + 8)
        sheet.paste(im, (x, y + lab))
        d.text((x + 4, y + 4), labels[i] if i < len(labels) else '', font=f, fill=(255, 210, 120))
    sheet.save(a.out, quality=88)
    print(a.out)


if __name__ == '__main__':
    main()
