import os as _os
BL = _os.environ.get('FGA_WORK', _os.getcwd()).replace(chr(92), '/')  # working folder (was a hard-coded sandbox path)
import json, subprocess, sys, os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OW, OH = 1080, 1920
def _font(name):
    """Poppins from $FGA_FONTS, <work>/fonts, or the kit's assets/fonts; the old Linux path last."""
    for d in (os.environ.get('FGA_FONTS'), BL + '/fonts', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'fonts')):
        if d and os.path.exists(os.path.join(d, name)): return os.path.join(d, name)
    return '/usr/share/fonts/truetype/google-fonts/' + name
FB = _font('Poppins-Bold.ttf')
FXB = _font('Poppins-ExtraBold.ttf')
if not os.path.exists(FXB): FXB = FB
fonts = {}
def font(sz, bold=FB):
    k = (int(sz), bold)
    if k not in fonts: fonts[k] = ImageFont.truetype(bold, int(sz))
    return fonts[k]
def text(d, s, x, y, sz, fill, stroke, sw, f=FB):
    d.text((x, y), s, font=font(sz, f), fill=fill, anchor='mm', stroke_width=int(sw), stroke_fill=stroke)

def victory(img, tv):
    W, H = img.size
    ov = Image.new('RGBA', (W, H), (4, 6, 14, int(255 * 0.5 * min(1, tv / 0.3))))
    img = Image.alpha_composite(img, ov)
    p = min(1, tv / 0.4); sc = 1 + 2.2 * (p - 1) ** 3 + 1.6 * (p - 1) ** 2
    cx, cy = W / 2, H * 0.43
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(16):
        a = i / 16 * math.tau + tv * 0.5
        R = 900 * sc
        d.polygon([(cx, cy), (cx + math.cos(a - 0.07) * R, cy + math.sin(a - 0.07) * R), (cx + math.cos(a + 0.07) * R, cy + math.sin(a + 0.07) * R)], fill=(255, 214, 90, 34))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    r = 330 * sc
    tri = lambda r: [(cx - r * 1.05, cy - r * 0.82), (cx + r * 1.05, cy - r * 0.82), (cx, cy + r)]
    g.ellipse([cx - 500 * sc, cy - 500 * sc, cx + 500 * sc, cy + 500 * sc], fill=(255, 180, 40, 90))
    g.line(tri(r) + [tri(r)[0]], fill=(255, 190, 40, 255), width=int(40 * sc), joint='curve')
    glow = glow.filter(ImageFilter.GaussianBlur(40 * sc))
    lay = Image.alpha_composite(lay, glow); d = ImageDraw.Draw(lay)
    d.polygon(tri(r), fill=(255, 190, 40, 36))
    d.line(tri(r) + [tri(r)[0]], fill=(255, 207, 74, 255), width=max(1, int(18 * sc)), joint='curve')
    d.line(tri(290 * sc) + [tri(290 * sc)[0]], fill=(255, 238, 160, 215), width=max(1, int(5 * sc)), joint='curve')
    d.line(tri(250 * sc) + [tri(250 * sc)[0]], fill=(255, 214, 90, 140), width=max(1, int(3 * sc)), joint='curve')
    # text with vertical gradient
    sz = max(8, int(150 * sc))
    tg = Image.new('RGBA', (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tg)
    td.text((cx, cy - 150 * sc), 'VICTORY', font=font(sz, FXB), fill=(255, 255, 255, 255), anchor='mm', stroke_width=int(14 * sc), stroke_fill=(107, 58, 0, 255))
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).text((cx, cy - 150 * sc), 'VICTORY', font=font(sz, FXB), fill=255, anchor='mm')
    grad = np.zeros((H, W, 4), np.uint8); ys = np.clip((np.arange(H) - (cy - 150 * sc - 80 * sc)) / (160 * sc + 1e-6), 0, 1)
    c0, c1, c2 = np.array([255, 243, 176]), np.array([255, 210, 74]), np.array([240, 160, 32])
    col = np.where(ys[:, None] < 0.5, c0 + (c1 - c0) * (ys[:, None] * 2), c1 + (c2 - c1) * ((ys[:, None] - 0.5) * 2))
    grad[..., :3] = col[:, None, :]; grad[..., 3] = np.array(mask)
    tglow = tg.filter(ImageFilter.GaussianBlur(30 * sc))
    lay = Image.alpha_composite(lay, tglow); lay = Image.alpha_composite(lay, tg); lay = Image.alpha_composite(lay, Image.fromarray(grad))
    return Image.alpha_composite(img, lay)

def frame(f):
    st = json.load(open(f'{BL}/state/f{f:04d}.json'))
    p_ = f'{BL}/frames/f{f:04d}.png'
    if not os.path.exists(p_): p_ = f'{BL}/test/f{f:04d}.png'
    im = cv2.imread(p_).astype(np.float32) / 255
    im = cv2.resize(im, (OW, OH), interpolation=cv2.INTER_LANCZOS4)
    bl = cv2.GaussianBlur(im, (0, 0), 1.6); im = np.clip(im + 0.55 * (im - bl), 0, 1)
    g = im.mean(2, keepdims=True); im = np.clip(g + (im - g) * 1.08, 0, 1)
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    v = 1 - 0.18 * np.clip(((xx / OW - 0.5) * 2) ** 2 * 0.9 + ((yy / OH - 0.5) * 2) ** 2 * 0.5, 0, 1.3)
    im *= v[..., None]
    img = Image.fromarray((im[..., ::-1] * 255 + 0.5).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(img); k = OW / 1080; hud = st['hud']
    bx, by, N, pulse = hud['badge']; bx *= OW; by *= OH
    pz = 1 + 0.35 * pulse; s = str(N); w, h = (54 + 30 * len(s)) * k * pz, 50 * k * pz
    d.rounded_rectangle([bx - w / 2, by - h / 2, bx + w / 2, by + h / 2], radius=h / 2, fill=(28, 98, 235, 245), outline=(210, 230, 255, 230), width=int(3 * k))
    text(d, s, bx, by + 2 * k, 38 * k * pz, (255, 255, 255), (8, 30, 90), 5 * k)
    if 'boss' in hud:
        x, y, hp, fl = hud['boss']; y = max(y, 0.065)
        text(d, str(hp), x * OW, y * OH, (76 + 10 * fl) * k, (255, 255, 255), (0, 0, 0), 11 * k)
    for x, y, t_, age in hud['dmg']:
        text(d, t_, x * OW, max(y, 0.1) * OH, 40 * k, (255, 228, 90), (70, 30, 0), 7 * k)
    if st['flash'] > 0.01:
        img = Image.alpha_composite(img, Image.new('RGBA', (OW, OH), (255, 240, 220, int(255 * min(0.9, st['flash'])))))
    if st['vic'] >= 0:
        img = victory(img, st['vic'])
    a = np.asarray(img.convert('RGB')).astype(np.float32)
    t = f / 30; kf = 1.0
    if t < 0.5: kf = t / 0.5
    elif t > 26.2: kf = max(0.0, (27.0 - t) / 0.8)
    return (a * kf + 0.5).astype(np.uint8)

if __name__ == '__main__':
    if sys.argv[1] == 'test':
        for f in map(int, sys.argv[2:]):
            Image.fromarray(frame(f)).save(f'{BL}/test/post_{f}.png')
    else:
        out = sys.argv[2]; tmp = out + '.part.mp4'
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', '30', '-i', '-', '-i', BL + '/audio.wav',
                               '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for f in range(810):
            ff.stdin.write(frame(f).tobytes())
            if f % 90 == 0: print('post', f, flush=True)
        ff.stdin.close(); ff.wait()
        if ff.returncode == 0: os.replace(tmp, out); print('DONE')
