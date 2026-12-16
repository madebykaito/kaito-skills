#!/usr/bin/env python3
"""The hook caption: white bold text on a black rounded box, one box per line, like the reference reel
("How to install / A bathroom fan"). Renders a transparent 1080x1920 PNG that stitch.py lays over the first seconds.

  python3 hook.py "How to mount" "A TV on the wall" --out hook.png

Measured on the reference (1080x1920): first box top at y=386, text tops 111 px apart, letters about
68 px tall, 30 px side padding, 41 px above the letters and below the baseline, 20 px corners,
centered. Each line gets its own box; the boxes overlap, so the stack reads as one shape. Free.
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'TikTokSans.ttf')


def font(size, weight=650, width=104):
    f = ImageFont.truetype(FONT, size)
    try:
        vals = []
        for ax in f.get_variation_axes():   # axes: optical size, width, weight, slant
            n = ax['name'].decode() if isinstance(ax['name'], bytes) else str(ax['name'])
            vals.append(weight if 'eight' in n else width if 'idth' in n else ax['maximum'] if 'ptic' in n else ax.get('default', 0))
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f


def render(lines, out, W=1080, H=1920, top=386, size=94, pitch=111, padx=30, pady=41, radius=20):
    f = font(size)
    cap = -f.getbbox('Hb', anchor='ls')[1]          # letter height above the baseline
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rows = []
    for i, line in enumerate(lines):
        base = top + pady + cap + i * pitch
        b = d.textbbox((0, 0), line, font=f, anchor='ls')
        x = W / 2 - (b[2] - b[0]) / 2 - b[0]
        rows.append((line, x, base, b))
    for line, x, base, b in sorted(rows, key=lambda r: r[3][2] - r[3][0]):   # widest box drawn last
        d.rounded_rectangle([x + b[0] - padx, base - cap - pady, x + b[2] + padx, base + pady], radius=radius, fill=(0, 0, 0, 255))
    for line, x, base, b in rows:
        d.text((x, base), line, font=f, anchor='ls', fill=(255, 255, 255, 255))
    im.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lines', nargs='+', help='one argument per line, 1 to 3 short lines')
    ap.add_argument('--out', required=True)
    ap.add_argument('--top', type=int, default=386, help='y of the first box top (keep it below the IG header, above 230)')
    ap.add_argument('--size', type=int, default=94)
    a = ap.parse_args()
    print(render(a.lines, a.out, top=a.top, size=a.size))


if __name__ == '__main__':
    main()
