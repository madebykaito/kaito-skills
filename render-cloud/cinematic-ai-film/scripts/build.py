#!/usr/bin/env python3
"""The edit: every shot cut to its length, a slow camera move on each, the film look (soft blacks, warm highlights, halation,
grain, vignette), small serif subtitles for the dialogue, an optional time card and end title, the sound mix. All in code, $0.

  python3 build.py runs/x/plan.json [--preview]      # preview = half size, fast
Writes runs/x/video.mp4 (1080x1920, 24 fps), cover.jpg, mix.wav.

Plan keys it reads: shots[].still + move (push | pull | drift-left | drift-right | rise), shots[].card ("twenty-two years
later"), shots[].title (true = the film's title on that shot), "title_y" (where the end title sits, default 1490), "mark" (a small spaced brand name at the bottom, like the
originals' studio name; leave it out for none), "cover" (the shot id for cover.jpg), "grade" (0..1, default 1).
"""
import argparse, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shots import timeline, lines as get_lines, LEAD  # noqa: E402
import sound  # noqa: E402

FONTS = os.path.join(HERE, '..', 'assets', 'fonts')
SERIF = os.path.join(FONTS, 'EBGaramond.ttf')
SERIF_I = os.path.join(FONTS, 'EBGaramond-Italic.ttf')
FPS = 24
W, H = 1080, 1920
SUB_Y = 1490          # the originals' subtitle line sits at ~78% height
MOVES = ['push', 'drift-left', 'pull', 'drift-right', 'push', 'rise']


def font(path, size, weight=420):
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def text_card(text, sc, path=SERIF, size=40, spacing=0.0, alpha=255, weight=500):
    """white serif text with a soft shadow, centered, wrapped to 2 lines, on a transparent strip"""
    f = font(path, int(size * sc), weight)
    d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    words = text.split(' ')
    lines = [text]
    if d0.textlength(text, font=f) > 760 * sc and len(words) > 2:
        best = None
        for k in range(1, len(words)):
            a, b = ' '.join(words[:k]), ' '.join(words[k:])
            sco = max(d0.textlength(a, font=f), d0.textlength(b, font=f))
            if best is None or sco < best[0]:
                best = (sco, [a, b])
        lines = best[1]
    lh = int(size * 1.25 * sc)
    w, h = int(W * sc), lh * len(lines) + int(30 * sc)
    mask = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(mask)
    for i, ln in enumerate(lines):
        y = int(15 * sc) + i * lh + lh / 2
        if spacing:
            chars = list(ln)
            widths = [d.textlength(c, font=f) for c in chars]
            gap = spacing * size * sc
            tw = sum(widths) + gap * (len(chars) - 1)
            x = (w - tw) / 2
            for c, cw in zip(chars, widths):
                d.text((x, y), c, font=f, fill=255, anchor='lm'); x += cw + gap
        else:
            d.text((w / 2, y), ln, font=f, fill=255, anchor='mm')
    shadow = mask.filter(ImageFilter.GaussianBlur(4 * sc)).point(lambda v: min(255, int(v * 1.3)))
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    im.paste((0, 0, 0, 150), (0, 0), shadow)
    im.paste((255, 255, 255, alpha), (0, 0), mask)
    return im


def camera(move, p, strength):
    """zoom, cx, cy for progress p (0..1). Clips get a gentle move, stills a stronger one."""
    e = p * p * (3 - 2 * p) * 0.6 + p * 0.4      # eased but never stopped
    z0 = 1.0 + 0.012 * strength
    if move == 'push':
        return z0 + 0.045 * strength * e, 0.5, 0.5
    if move == 'pull':
        return z0 + 0.045 * strength * (1 - e), 0.5, 0.5
    if move == 'drift-left':
        return z0 + 0.03 * strength, 0.5 + 0.012 * strength * (1 - 2 * e), 0.5
    if move == 'drift-right':
        return z0 + 0.03 * strength, 0.5 - 0.012 * strength * (1 - 2 * e), 0.5
    if move == 'rise':
        return z0 + 0.03 * strength, 0.5, 0.5 + 0.012 * strength * (1 - 2 * e)
    return z0, 0.5, 0.5


def source_frames(path, n, span, w, h, is_still):
    """n frames of a shot at w x h: a clip eased up to 15% slower to fill its span, else its last frame held"""
    if is_still:
        im = Image.open(path).convert('RGB')
        r = max(w * 1.25 / im.width, h * 1.25 / im.height)   # keep headroom for the move
        big = np.asarray(im.resize((math.ceil(im.width * r), math.ceil(im.height * r)), Image.LANCZOS))
        for _ in range(n):
            yield big
        return
    cd = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                              capture_output=True, text=True).stdout)
    k = min(1.15, max(1.0, span / cd))
    sw, sh = int(w * 1.1), int(h * 1.1)
    cmd = ['ffmpeg', '-v', 'error', '-i', path, '-vf',
           f'setpts=PTS*{k:.5f},fps={FPS},scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,crop={sw}:{sh}',
           '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        buf = p.stdout.read(sw * sh * 3)
        if len(buf) == sw * sh * 3:
            last = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3)
        if last is None:
            sys.exit(f'could not read {path}')
        yield last
    p.stdout.close(); p.wait()


class Look:
    """the film look, precomputed once: a per-channel curve, vignette, grain plates"""

    def __init__(self, w, h, amount=1.0, seed=5):
        x = np.linspace(0, 1, 256)
        hi = np.clip((x - 0.55) / 0.45, 0, 1) ** 1.5
        lo = np.clip((0.45 - x) / 0.45, 0, 1) ** 1.5
        base = 0.035 + 0.93 * (x + 0.06 * np.sin(np.pi * (x - 0.5)) * 0.5)    # soft blacks, gentle roll-off
        base = x + (base - x) * amount
        self.lut = np.stack([base + amount * (0.018 * hi - 0.006 * lo),        # warm highlights
                             base + amount * (0.006 * hi),
                             base + amount * (-0.022 * hi + 0.016 * lo)], 1).clip(0, 1).astype(np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx - w / 2) / (w / 2)) ** 2 * 0.8 + ((yy - h / 2) / (h / 2)) ** 2
        self.vig = (1 - 0.20 * amount * np.clip(r2, 0, 1.6) ** 1.4)[..., None].astype(np.float32)
        rng = np.random.default_rng(seed)
        self.grain = []
        for _ in range(6):
            g = rng.standard_normal((h // 2 + 2, w // 2 + 2)).astype(np.float32)
            g = np.asarray(Image.fromarray(g).resize((w + 4, h + 4), Image.BILINEAR))
            self.grain.append(g * 0.024 * amount)
        self.amount = amount
        self.rng = rng

    def apply(self, rgb, i):
        f = np.empty(rgb.shape, np.float32)
        for c in range(3):
            f[..., c] = self.lut[rgb[..., c], c]
        lum = f @ np.array([0.299, 0.587, 0.114], np.float32)
        f = lum[..., None] + 0.9 * (f - lum[..., None])                         # a touch less color
        # halation: bright parts bleed a warm glow
        h, w = lum.shape
        small = Image.fromarray(np.clip((lum[::8, ::8] - 0.72) * 4, 0, 1) * 255).convert('L').filter(ImageFilter.GaussianBlur(5))
        glow = np.asarray(small.resize((w, h), Image.BILINEAR), np.float32) / 255 * 0.10 * self.amount
        f[..., 0] += glow; f[..., 1] += glow * 0.45; f[..., 2] += glow * 0.15
        f *= self.vig
        g = self.grain[i % len(self.grain)]
        ox, oy = (i * 7) % 4, (i * 5 + 1) % 4
        f += g[oy:oy + h, ox:ox + w, None] * (1.15 - lum[..., None] * 0.5)      # more grain in the shadows, like film
        return (np.clip(f, 0, 1) * 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan')
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--out')
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    run = os.path.dirname(os.path.abspath(a.plan))
    sc = 0.5 if a.preview else 1.0
    w, h = int(W * sc), int(H * sc)
    spans = timeline(plan, run)
    total = spans[-1][1]
    ln = get_lines(run)

    # overlays: (start, end, image, y, fade)
    ov = []
    for s, (t0, t1) in zip(plan['shots'], spans):
        v = ln.get(s['id'])
        if v:
            st = t0 + LEAD - 0.05
            ov.append((st, min(t1, st + v['dur'] + 0.45), text_card(v['text'], sc), int(SUB_Y * sc), 0.08))
        if s.get('card'):
            ov.append((t0 + 0.3, t1 - 0.2, text_card(s['card'], sc, path=SERIF_I, size=40), int(SUB_Y * sc), 0.35))
        if s.get('title'):
            ov.append((t0 + 0.8, total + 1, text_card(plan['title'], sc, size=44, spacing=0.28, weight=520), int(plan.get('title_y', SUB_Y) * sc), 0.6))
    mark = text_card(plan['mark'], sc, size=26, spacing=0.32, alpha=150) if plan.get('mark') else None

    mix = os.path.join(run, 'mix.wav')
    sound.mix(plan, run, spans, mix)

    out = a.out or os.path.join(run, 'preview.mp4' if a.preview else 'video.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-',
                            '-i', mix, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'ultrafast' if a.preview else 'medium',
                            '-crf', '20', '-tune', 'grain', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p',
                            '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100',
                            '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    look = Look(w, h, plan.get('grade', 1.0))
    pool = ThreadPoolExecutor(6)
    fi = 0
    cover = None
    cover_id = plan.get('cover', plan['shots'][-1]['id'])
    n_total = round(total * FPS)
    for k, (s, (t0, t1)) in enumerate(zip(plan['shots'], spans)):
        n = round(t1 * FPS) - round(t0 * FPS)
        still = bool(s.get('still'))
        src = os.path.join(run, 'shots' if still else 'clips', s['id'] + ('.png' if still else '.mp4'))
        if not os.path.exists(src):
            sys.exit(f'missing {src}')
        move = s.get('move') or MOVES[k % len(MOVES)]
        strength = 2.2 if still else 1.0

        def frame(args):
            j, fr, idx = args
            z, cx, cy = camera(move, j / max(1, n - 1), strength)
            fh, fw = fr.shape[:2]
            pre = 1.25 if still else 1.1             # the source carries this much headroom for the move
            cw = min(fw, fw / (pre * z))
            ch = min(fh, cw * h / w)
            x0 = min(max(0, cx * fw - cw / 2), fw - cw)
            y0 = min(max(0, cy * fh - ch / 2), fh - ch)
            im = Image.fromarray(fr).resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
            return look.apply(np.asarray(im), idx)

        batch = []
        def flush():
            nonlocal fi, cover
            for arr in pool.map(frame, batch):
                t = fi / FPS
                im = Image.fromarray(arr).convert('RGBA')
                for st, en, card, y, fade in ov:
                    if st <= t < en:
                        al = min(1, (t - st) / fade, (en - t) / fade)
                        c = card if al >= 1 else Image.fromarray((np.asarray(card) * np.array([1, 1, 1, al], np.float32)).astype(np.uint8))
                        im.alpha_composite(c, (0, y - card.height // 2))
                if mark is not None:
                    im.alpha_composite(mark, (0, int(1670 * sc) - mark.height // 2))
                rgb = im.convert('RGB')
                fade = min(1, (fi + 1) / 12, (n_total - fi) / 30)          # from black, and out to black at the end
                if fade < 1:
                    rgb = Image.fromarray((np.asarray(rgb, np.float32) * max(0, fade)).astype(np.uint8))
                if s['id'] == cover_id and cover is None and fi >= round(t0 * FPS) + int(n * 0.6):
                    cover = Image.fromarray(arr)
                enc.stdin.write(rgb.tobytes())
                fi += 1
            batch.clear()

        for j, fr in enumerate(source_frames(src, n, t1 - t0, w, h, still)):
            batch.append((j, fr, fi + len(batch)))
            if len(batch) >= 24:
                flush()
        flush()
        print(f'{s["id"]} {t0:5.1f}-{t1:5.1f} s {"still" if still else "clip "} {move}', flush=True)
    enc.stdin.close(); enc.wait()
    if not a.preview and cover is not None:
        c = cover.resize((W, H), Image.LANCZOS).convert('RGBA')
        t = text_card(plan['title'], 1.0, size=56, spacing=0.28, weight=500)
        c.alpha_composite(t, (0, SUB_Y - t.height // 2))
        c.convert('RGB').save(os.path.join(run, 'cover.jpg'), quality=92)
    print(f'wrote {out} ({fi} frames, {fi / FPS:.1f} s, {len(spans)} shots)')


if __name__ == '__main__':
    main()
