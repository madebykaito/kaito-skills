#!/usr/bin/env python3
"""The 2D layer of the "A vs B" study reel, drawn in code on every frame (crisp, never AI):
background + vignette, a soft spotlight cone and floor pool under each figure, then the Blender figures on top, then
the text: two-tone title, subtitle, side labels + rep ranges, "Week N of 8" with dashes, metric bars that grow week by
week, the verdict lines, value labels, TIE / X WINS chips, and the study source.

make.py calls frame(t) for every frame. Layout is for 1080x1920 (the reference format's positions, measured).
"""
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'Inter.ttf')
W, H = 1080, 1920

LAY = dict(title_y=368, title_size=122, sub_y=436, sub_size=44,
           week_y=345, week_size=94, dash_y=377, dash_w=52, dash_h=12, dash_gap=11.5,
           verdict_y=363, verdict_size=112, line_y=440, line_step=58, line_size=56,
           label_y=603, label_size=74, labsub_y=657, labsub_size=36,
           cone_top=692, cone_top_w=64, cone_bot_w=460,
           metric_x=80, metric_size=38, bar_x0=330, bar_x1=850, bar_h=20, bar_gap=10, rows_y=1197, row_step=94,
           value_size=34, chip_size=22, source_y=1494, source_size=28, metric_dy=28, chip_dy=41,
           title_w=620, title_track=-0.058, sub_w=480, sub_col='g', label_w=600, week_w=600, line_w=600, metric_w=540,
           value_w=500, week_style='plain', week_big=104, week_small=26)

# the 3/4 mannequin videos use bolder type and a lower title (measured on the "Full vs half squat" reference)
LAY_PEARL = dict(title_y=492, title_size=92, title_w=780, title_track=-0.045, sub_y=570, sub_size=44, sub_w=600,
                 sub_col='#D9DAEC', week_y=332, week_size=80, week_w=700, dash_y=368, label_y=538, label_size=66,
                 label_w=720, verdict_y=322, verdict_size=94, line_y=386, line_step=52, line_size=44, line_w=650,
                 metric_x=60, metric_size=34, metric_w=600, metric_dy=26, rows_y=1128, row_step=100, bar_x0=290,
                 bar_x1=760, bar_h=17, bar_gap=11, value_size=32, value_w=620, chip_dy=38, source_y=1440, source_size=27)

COL = dict(w='#FFFFFF', a='#85D3FA', b='#F2742F', g='#D3D5DB', dim='#8E9199', track='#22252B', bg0='#191A20',
           bg1='#0B0D11', chipdark='#141519')


def rgb(c):
    c = COL.get(c, c).lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def fade(t, t_in, t_out=None, d=0.25):
    """0..1: fades in at t_in, out at t_out"""
    if t_in is None or t < t_in:
        return 0.0
    a = ease((t - t_in) / d)
    if t_out is not None:
        a *= 1 - ease((t - t_out) / d)
    return a


# ---------------------------------------------------------------- fonts + text
_fonts = {}


def font(size, weight=600):
    k = (size, weight)
    if k not in _fonts:
        f = ImageFont.truetype(FONT, size)
        vals = []
        for ax in f.get_variation_axes():
            n = ax['name'] if isinstance(ax['name'], str) else ax['name'].decode()
            if 'ptical' in n:
                vals.append(32 if size >= 40 else max(14, min(32, size * 0.8)))
            else:
                vals.append(weight)
        f.set_variation_by_axes(vals)
        _fonts[k] = f
    return _fonts[k]


def runs_of(s, default='w'):
    """'{a:Light} vs {b:heavy}.' -> [('Light','a'), (' vs ','w'), ('heavy','b'), ('.','w')]"""
    out, pos = [], 0
    for m in re.finditer(r'\{(\w+):([^}]*)\}', s):
        if m.start() > pos:
            out.append((s[pos:m.start()], default))
        out.append((m.group(2), m.group(1)))
        pos = m.end()
    if pos < len(s):
        out.append((s[pos:], default))
    return out


_text_cache = {}


def text_img(runs, size, weight=600, track=-0.035):
    """-> (RGBA image, x of the text origin inside it, baseline y inside it, width)"""
    key = (tuple(runs), size, weight, track)
    if key in _text_cache:
        return _text_cache[key]
    f = font(size, weight)
    full = ''.join(r[0] for r in runs)
    tr = track * size
    width = f.getlength(full) + tr * max(0, len(full) - 1)
    asc, desc = f.getmetrics()
    pad = int(size * 0.3)
    im = Image.new('RGBA', (int(width + 2 * pad), asc + desc + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    i = 0
    for txt, col in runs:
        c = rgb(col)
        for ch in txt:
            x = pad + f.getlength(full[:i]) + tr * i
            d.text((x, pad + asc), ch, font=f, fill=(*c, 255), anchor='ls')
            i += 1
    res = (im, pad, pad + asc, width)
    _text_cache[key] = res
    return res


def put(frame, img, x, y, alpha=1.0):
    if alpha <= 0.003:
        return
    if alpha < 0.997:
        img = img.copy()
        a = np.asarray(img.getchannel('A'), np.float32) * alpha
        img.putalpha(Image.fromarray(a.astype(np.uint8)))
    frame.alpha_composite(img, dest=(int(round(x)), int(round(y))))


def text(frame, s, x, y, size, weight=600, align='center', alpha=1.0, track=-0.035, default='w'):
    runs = runs_of(s, default) if isinstance(s, str) else s
    im, ox, by, w = text_img(runs, size, weight, track)
    x0 = x - w / 2 if align == 'center' else (x - w if align == 'right' else x)
    put(frame, im, x0 - ox, y - by, alpha)
    return w


def pill(frame, x, y, w, h, color, alpha=1.0):
    lay = Image.new('RGBA', (int(w) + 4, int(h) + 4), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([1, 1, 1 + w, 1 + h], radius=min(w, h) / 2, fill=(*rgb(color), 255))
    put(frame, lay, x - 1, y - 1, alpha)


# ---------------------------------------------------------------- the static back layer
def background():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W * 0.5) / (W * 0.95)) ** 2 + ((yy - H * 0.42) / (H * 0.55)) ** 2)
    k = np.clip(d, 0, 1) ** 1.4
    c0, c1 = np.array(rgb('bg0'), np.float32), np.array(rgb('bg1'), np.float32)
    img = c0[None, None] * (1 - k[..., None]) + c1[None, None] * k[..., None]
    img += np.random.default_rng(1).normal(0, 0.9, img.shape)          # tiny grain, no banding
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')


def cone_layer(cx, top_y, floor_y, top_w, bot_w, tint=(255, 255, 255), a_top=0.035, a_bot=0.085):
    lay = np.zeros((H, W, 4), np.float32)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(cx - top_w / 2, top_y), (cx + top_w / 2, top_y), (cx + bot_w / 2, floor_y),
                               (cx - bot_w / 2, floor_y)], fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
    ys = np.clip((np.arange(H) - top_y) / max(1, floor_y - top_y), 0, 1)[:, None]
    alpha = m * (a_top + (a_bot - a_top) * ys)
    # floor pool: soft ellipse, a little brighter, with a darker rim on the front edge
    pool = Image.new('L', (W, H), 0)
    rx, ry = bot_w / 2 + 6, 30
    ImageDraw.Draw(pool).ellipse([cx - rx, floor_y - ry, cx + rx, floor_y + ry], fill=255)
    pool = np.asarray(pool.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    alpha = np.maximum(alpha, pool * 0.055)
    lay[..., :3] = tint
    lay[..., 3] = alpha * 255
    rim = Image.new('L', (W, H), 0)
    ImageDraw.Draw(rim).arc([cx - rx, floor_y - ry, cx + rx, floor_y + ry], 0, 180, fill=255, width=4)
    rim = np.asarray(rim.filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
    out = Image.fromarray(np.clip(lay, 0, 255).astype(np.uint8), 'RGBA')
    dark = np.zeros((H, W, 4), np.uint8)
    dark[..., 3] = (rim * 0.55 * 255).astype(np.uint8)
    out.alpha_composite(Image.fromarray(dark, 'RGBA'))
    return out


def shadow_layer(points, r=(90, 18), strength=0.55):
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    for x, y in points:
        d.ellipse([x - r[0], y - r[1], x + r[0], y + r[1]], fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    lay = np.zeros((H, W, 4), np.uint8)
    lay[..., 3] = (m * strength * 255).astype(np.uint8)
    return Image.fromarray(lay, 'RGBA')


# ---------------------------------------------------------------- the reel
class Reel:
    def __init__(self, plan, screen):
        self.p = plan
        COL.update({k: v for k, v in plan.get('colors', {}).items()})
        if plan.get('style') == 'pearl':
            LAY.update(LAY_PEARL)
        LAY.update(plan.get('layout', {}))
        self.sides = plan['sides']
        self.screen = screen
        self.xs = [screen[f's{i}_base'][0] for i in range(len(self.sides))]
        self.floor = [screen[f's{i}_base'][1] for i in range(len(self.sides))]
        self.back = background()
        self.cones = []
        flat = plan.get('style', 'toon') == 'toon'      # pearl: beams + pools are real 3D (Blender)
        for i in range(len(self.sides) if flat else 0):
            top = LAY['cone_top']
            self.cones.append(cone_layer(self.xs[i], top, self.floor[i] - 4, LAY['cone_top_w'], LAY['cone_bot_w']))
        self.tinted = {}
        for g in plan.get('glow', []) if flat else []:
            if g.get('spot', False):
                i = g['side']
                c = rgb(self.sides[i].get('color', 'w'))
                self.tinted[i] = cone_layer(self.xs[i], LAY['cone_top'], self.floor[i] - 4, LAY['cone_top_w'],
                                            LAY['cone_bot_w'], tint=c, a_top=0.06, a_bot=0.16)
        self.base = self.back.copy()
        for c in self.cones:
            self.base.alpha_composite(c)
        T = plan['timeline']
        self.T = T
        self.weeks = plan.get('weeks')

    # --- timeline helpers
    def week_at(self, t):
        w = self.weeks
        if not w or t < w['start']:
            return 0, 0.0
        k = (t - w['start']) / w['each']
        n = min(w['count'], int(k) + 1)
        return n, ease_out((k - int(k)) / 0.55) if int(k) + 1 <= w['count'] else 1.0

    def progress(self, t):
        """0..1 how far the bars have grown"""
        if not self.weeks:
            return 1.0 if t >= self.T.get('verdict', 0) else 0.0
        n, e = self.week_at(t)
        if n == 0:
            return 0.0
        return min(1.0, (n - 1 + e) / self.weeks['count'])

    # --- the frame
    def frame(self, t, figures=None):
        T, p = self.T, self.p
        fr = self.base.copy()
        for g in p.get('glow', []):
            i = g['side']
            if i in self.tinted:
                a = fade(t, g['from'], g.get('to'), g.get('fade', 0.4))
                if a > 0:
                    put(fr, self.tinted[i], 0, 0, a)
        if figures is not None:
            fr.alpha_composite(figures)
        outro = T.get('outro')
        end_a = 1 - fade(t, outro) if outro else 1.0       # everything but the labels goes at the outro

        # title block (start + outro)
        a_title = (1 - fade(t, T['title_out'])) if t < (outro or 1e9) else fade(t, outro, d=0.35)
        a_sub = fade(t, T.get('subtitle_at', 0.0)) * (1 - fade(t, T['title_out'])) if t < (outro or 1e9) else \
            fade(t, outro + 0.15, d=0.35)
        if a_title > 0:
            text(fr, p['title'], W / 2, LAY['title_y'], LAY['title_size'], LAY['title_w'], alpha=a_title,
                 track=LAY['title_track'])
        if p.get('subtitle') and a_sub > 0:
            text(fr, p['subtitle'], W / 2, LAY['sub_y'], LAY['sub_size'], LAY['sub_w'], alpha=a_sub, track=-0.01,
                 default=LAY['sub_col'])

        # side labels (on from labels_at, default always)
        a_lab = fade(t, T.get('labels_at', 0.0)) if T.get('labels_at') else 1.0
        if outro and T.get('labels_at'):
            a_lab *= 1 - fade(t, outro)
        for i, s in enumerate(self.sides):
            x = s.get('label_x', self.xs[i])
            text(fr, '{%s:%s}' % (s.get('color', 'w'), s['label']), x, LAY['label_y'], LAY['label_size'],
                 LAY['label_w'], track=-0.04, alpha=a_lab)
            if s.get('sub'):
                text(fr, s['sub'], x, LAY['labsub_y'], LAY['labsub_size'], 420, track=-0.005, default='g',
                     alpha=a_lab)

        # week counter
        if self.weeks:
            wk = self.weeks
            a_w = fade(t, wk['start']) * (1 - fade(t, T['verdict'] - 0.3))
            if a_w > 0:
                n, e = self.week_at(t)
                if LAY['week_style'] == 'big':      # "WEEK 3 OF 12": small caps around a big number
                    big = text_img([(str(n), 'w')], LAY['week_big'], 760, -0.03)
                    bx = W / 2 - big[3] / 2
                    put(fr, big[0], bx - big[1], LAY['week_y'] - big[2], a_w)
                    yb = LAY['week_y'] - LAY['week_big'] * 0.36
                    text(fr, '{dim:WEEK}', bx - 30, yb, LAY['week_small'], 640, align='right', alpha=a_w, track=0.12)
                    text(fr, '{dim:OF %d}' % wk['count'], bx + big[3] + 30, yb, LAY['week_small'], 640, align='left',
                         alpha=a_w, track=0.12)
                else:
                    text(fr, f"Week {n} of {wk['count']}", W / 2, LAY['week_y'], LAY['week_size'], LAY['week_w'],
                         alpha=a_w, track=-0.06)
                cnt = wk['count']
                dw = LAY['dash_w'] * 8 / max(8, cnt) if cnt > 8 else LAY['dash_w']
                tot = cnt * dw + (cnt - 1) * LAY['dash_gap']
                x0 = W / 2 - tot / 2
                for k in range(cnt):
                    on = k < n - 1 or (k == n - 1)
                    col = 'w' if on else 'track'
                    aa = a_w * (e if k == n - 1 else 1.0) if on else a_w
                    pill(fr, x0 + k * (dw + LAY['dash_gap']), LAY['dash_y'], dw, LAY['dash_h'], 'track', a_w)
                    if on:
                        pill(fr, x0 + k * (dw + LAY['dash_gap']), LAY['dash_y'], dw, LAY['dash_h'], col, aa)

        # verdict
        v = p.get('verdict')
        if v:
            a_v = fade(t, T['verdict']) * end_a
            if a_v > 0:
                dy = 14 * (1 - ease_out((t - T['verdict']) / 0.35))
                text(fr, v['title'], W / 2, LAY['verdict_y'] + dy, LAY['verdict_size'], 640, alpha=a_v,
                     track=-0.045)
            for k, ln in enumerate(v.get('lines', [])):
                a_l = fade(t, ln['at']) * end_a
                if a_l > 0:
                    dy = 12 * (1 - ease_out((t - ln['at']) / 0.35))
                    text(fr, '{%s:%s}' % (ln.get('color', 'w'), ln['text']), W / 2,
                         LAY['line_y'] + k * LAY['line_step'] + dy, LAY['line_size'], LAY['line_w'], alpha=a_l,
                         track=-0.035)

        # metric bars
        mets = p.get('metrics', [])
        if mets:
            a_b = (fade(t, self.weeks['start']) if self.weeks else fade(t, T['verdict'])) * end_a
            if a_b > 0:
                vals = [x for m in mets for x in m['values']]
                vmax = max(abs(x) for x in vals) * p.get('bar_headroom', 1.27)
                pr = self.progress(t)
                L0, L1, bh = LAY['bar_x0'], LAY['bar_x1'], LAY['bar_h']
                for r, m in enumerate(mets):
                    y0 = LAY['rows_y'] + r * LAY['row_step']
                    text(fr, m['name'], LAY['metric_x'], y0 + LAY['metric_dy'], LAY['metric_size'], LAY['metric_w'],
                         align='left', alpha=a_b,
                         track=-0.03)
                    a_val = fade(t, m.get('at', T.get('values_at', T['verdict'] + 0.3))) * end_a
                    for j, val in enumerate(m['values']):
                        yb = y0 + j * (bh + LAY['bar_gap'])
                        pill(fr, L0, yb, L1 - L0, bh, 'track', a_b)
                        ln = (L1 - L0) * max(0.0, val) / vmax * pr
                        ln = max(bh, ln) if val > 0 else 7
                        col = self.sides[j].get('color', 'w')
                        pill(fr, L0, yb, ln, bh, col, a_b)
                        if a_val > 0 and m.get('show_values', True):
                            lab = m.get('labels', [None, None])[j] or f'{val:+.1f}%'
                            text(fr, '{%s:%s}' % (col, lab), L0 + ln + 14, yb + bh / 2 + 0.36 * LAY['value_size'],
                                 LAY['value_size'], LAY['value_w'],
                                 align='left', alpha=a_val, track=-0.01)
                    cat = m.get('chip_at', m.get('at'))
                    if m.get('chip') and cat is not None:
                        a_c = fade(t, cat, d=0.2) * end_a
                        if a_c > 0:
                            cc = m.get('chip_color', 'w')
                            label = m['chip'].upper()
                            f = font(LAY['chip_size'], 560)
                            tw = f.getlength(label) + 0.06 * LAY['chip_size'] * (len(label) - 1)
                            ch = 32
                            sc = 0.9 + 0.1 * ease_out((t - cat) / 0.25)
                            cw = tw + 28
                            x, y = LAY['metric_x'], y0 + LAY['chip_dy']
                            pill(fr, x, y + (1 - sc) * ch / 2, cw * sc, ch * sc, cc, a_c)
                            tc = 'chipdark' if cc in ('w', 'a', 'b') or cc.startswith('#') else 'w'
                            text(fr, '{%s:%s}' % (tc, label), x + 14, y + ch / 2 + 8, LAY['chip_size'], 560,
                                 align='left', alpha=a_c, track=0.06)

        src = p.get('source')
        if src:
            a_s = fade(t, src['at']) * end_a
            if a_s > 0:
                text(fr, '{dim:%s}' % src['text'], W / 2, LAY['source_y'], LAY['source_size'], 420, alpha=a_s,
                     track=-0.005)
        return fr.convert('RGB')
