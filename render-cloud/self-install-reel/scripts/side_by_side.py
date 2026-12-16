#!/usr/bin/env python3
"""The proof video: the reference reel and yours playing at the same time, each with a label.

  python3 side_by_side.py original.mp4 reel.mp4 --out side_by_side.mp4 \
      --orig-label "Original · 405K likes" --remake-label "Made with Claude · $2.10" \
      [--orig-start 0] [--layout stack|row] [--canvas 1920x1080] [--audio remake|original]

--orig-start  where your remade section starts in original.mp4 (the remake starts at 0)
--layout      stack = original on top, remake under it (best for 16:9 videos, on a 9:16 or 4:5 canvas)
              row   = side by side (best for 9:16 videos: --canvas 1080x1350 fills a phone screen, 1920x1080 for desktop)
--audio       whose sound plays. Default: yours (your music is free to post; the reference's song may not be).
Use the real numbers from the post (likes, comments; Instagram hides views on most reels), rounded DOWN,
and your real spend from cost.py. Free.
"""
import argparse, json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'TikTokSans.ttf')
ORANGE = (217, 119, 87)


def probe(path):
    r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path], capture_output=True, text=True).stdout)
    v = next(s for s in r['streams'] if s['codec_type'] == 'video')
    return v['width'], v['height'], float(r['format']['duration'])


def pill(text, h, fg, bg, dst):
    f = ImageFont.truetype(FONT, int(h * 0.5))
    try:
        f.set_variation_by_name('Bold')
    except Exception:
        pass
    b = ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), text, font=f)
    w = b[2] - b[0] + int(h * 0.9)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=bg)
    d.text(((w - (b[2] - b[0])) / 2 - b[0], (h - (b[3] - b[1])) / 2 - b[1]), text, font=f, fill=fg)
    im.save(dst)
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('original')
    ap.add_argument('remake')
    ap.add_argument('--out', required=True)
    ap.add_argument('--orig-label', default='Original')
    ap.add_argument('--remake-label', default='Made with Claude')
    ap.add_argument('--orig-start', type=float, default=0)
    ap.add_argument('--layout', choices=['stack', 'row'])
    ap.add_argument('--canvas')
    ap.add_argument('--audio', choices=['original', 'remake'], default='remake')
    ap.add_argument('--fps', type=int, default=30)
    a = ap.parse_args()
    ow, oh, od = probe(a.original)
    rw, rh, rd = probe(a.remake)
    layout = a.layout or ('stack' if ow >= oh else 'row')
    W, H = [int(x) for x in (a.canvas or ('1080x1920' if layout == 'stack' else '1920x1080')).split('x')]
    dur = min(od - a.orig_start, rd)
    tmp = tempfile.mkdtemp()
    lh = int(W * 0.064) if layout == 'stack' else int(max(W * 0.034, H * 0.042))   # label height
    l1, l2 = os.path.join(tmp, 'l1.png'), os.path.join(tmp, 'l2.png')
    w1 = pill(a.orig_label, lh, (0, 0, 0, 255), (255, 255, 255, 255), l1)
    w2 = pill(a.remake_label, lh, (255, 255, 255, 255), ORANGE + (255,), l2)
    gap = int(lh * 0.28)
    if layout == 'stack':
        pw = W - (W % 2) - 2 * int(W * 0.0)
        ph = int(pw * oh / ow) // 2 * 2
        mid = int(lh * 0.6)
        total = 2 * (lh + gap + ph) + mid
        y0 = (H - total) // 2
        pos = [(0, y0 + lh + gap), (0, y0 + lh + gap + ph + mid + lh + gap)]
        lpos = [((W - w1) // 2, y0), ((W - w2) // 2, y0 + lh + gap + ph + mid)]
    else:
        pw = (W // 2 - int(W * 0.02)) // 2 * 2
        ph = int(pw * oh / ow) // 2 * 2
        if ph > H - lh - 3 * gap:
            ph = (H - lh - 3 * gap) // 2 * 2
            pw = int(ph * ow / oh) // 2 * 2
        y = (H - (lh + gap + ph)) // 2
        mid = int(W * 0.025)                      # the two phones sit close together, centered
        xs = [W // 2 - mid // 2 - pw, W // 2 + mid // 2]
        pos = [(xs[0], y + lh + gap), (xs[1], y + lh + gap)]
        lpos = [(xs[0] + pw // 2 - w1 // 2, y), (xs[1] + pw // 2 - w2 // 2, y)]
    # one transparent overlay with both labels and a hairline around each panel (so two black videos read as two)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for (x, y) in pos:
        d.rectangle([x, y - 1, x + pw - 1, y + ph], outline=(70, 70, 70, 255), width=2)
    ov.paste(Image.open(l1), lpos[0], Image.open(l1))
    ov.paste(Image.open(l2), lpos[1], Image.open(l2))
    ovp = os.path.join(tmp, 'ov.png')
    ov.save(ovp)
    fc = (f'color=black:size={W}x{H}:rate={a.fps}:duration={dur:.3f}[bg];'
          f'[0:v]trim=start={a.orig_start:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,fps={a.fps},scale={pw}:{ph}:flags=lanczos,setsar=1[o];'
          f'[1:v]trim=duration={dur:.3f},setpts=PTS-STARTPTS,fps={a.fps},scale={pw}:{ph}:flags=lanczos,setsar=1[r];'
          f'[bg][o]overlay={pos[0][0]}:{pos[0][1]}[b1];[b1][r]overlay={pos[1][0]}:{pos[1][1]}[b2];'
          f'[b2][2:v]overlay=0:0:shortest=1[v];')
    if a.audio == 'original':
        fc += f'[0:a]atrim=start={a.orig_start:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={max(0, dur - 0.25):.3f}:d=0.25[a]'
    else:
        fc += f'[1:a]atrim=duration={dur:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={max(0, dur - 0.6):.3f}:d=0.6[a]'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a.original, '-i', a.remake, '-loop', '1', '-t', f'{dur:.3f}', '-i', ovp, '-filter_complex', fc,
           '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-t', f'{dur:.3f}', '-movflags', '+faststart', a.out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    print(f'wrote {a.out} ({W}x{H}, {layout}, {dur:.1f}s, sound from the {a.audio}) | cost: $0')


if __name__ == '__main__':
    main()
