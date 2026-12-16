#!/usr/bin/env python3
"""Draw an exercise's poses as flat side + front views in one sheet, in a second, without Blender.
Use it to check form whenever you add or change an exercise in rig.py.

  python3 poses.py squat pushup lunge --style toon --params '{"depth": 0.5}' --out /tmp/poses.jpg
"""
import argparse
import json

import numpy as np
from PIL import Image, ImageDraw

import rig


def draw(dr, parts, ox, oy, sc, view):
    def P(p):
        h = p[0] if view == 'side' else -p[1]
        return ox + h * sc, oy - p[2] * sc
    order = sorted(parts, key=lambda q: (q[2][1] if q[0] == 'capsule' else q[2][1]) * (1 if view == 'side' else 0))
    for q in order:
        if q[0] == 'capsule':
            _, name, a, b, ra, rb = q
            col = (150, 150, 160) if name.endswith('R') else (235, 235, 240)
            dr.line([P(a), P(b)], fill=col, width=max(2, int((ra + rb) * sc)))
            for e, r in ((a, ra), (b, rb)):
                x, y = P(e)
                dr.ellipse([x - r * sc, y - r * sc, x + r * sc, y + r * sc], fill=col)
        else:
            _, name, c, R, radii = q
            x, y = P(c)
            r = max(radii) * sc
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(235, 235, 240))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exercises', nargs='+')
    ap.add_argument('--style', default='toon')
    ap.add_argument('--params', default='{}')
    ap.add_argument('--steps', type=int, default=5)
    ap.add_argument('--out', default='/tmp/poses.jpg')
    a = ap.parse_args()
    B = rig.BODIES[a.style]
    p = json.loads(a.params)
    cw, chh, sc = 300, 330, 140
    W, H = cw * a.steps * 2, chh * len(a.exercises)
    im = Image.new('RGB', (W, H), (17, 19, 23))
    dr = ImageDraw.Draw(im)
    for r, ex in enumerate(a.exercises):
        for k in range(a.steps):
            x = k / (a.steps - 1)
            pose = rig.EXERCISES[ex](x, p, B)
            J = rig.solve(pose, B)
            parts = rig.segments(J, B, a.style)
            for v, view in enumerate(('side', 'front')):
                ox = (k * 2 + v) * cw + cw * 0.45
                oy = r * chh + chh - 25
                dr.line([(ox - 130, oy), (ox + 130, oy)], fill=(60, 60, 70))
                draw(dr, parts, ox, oy, sc, view)
                for pr in pose.get('props', []):
                    if pr['type'] == 'barbell':
                        c = np.array(pr['centre'])
                        hx = c[0] if view == 'side' else -c[1]
                        dr.ellipse([ox + hx * sc - 8, oy - c[2] * sc - 8, ox + hx * sc + 8, oy - c[2] * sc + 8],
                                   outline=(255, 140, 60), width=3)
                dr.text((ox - 120, r * chh + 6), f'{ex} a={x:.2f} {view}', fill=(160, 160, 170))
    im.save(a.out, quality=88)
    print(a.out)


if __name__ == '__main__':
    main()
