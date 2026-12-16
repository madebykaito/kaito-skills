#!/usr/bin/env python3
"""side_by_side.py: the real clip on the left, your AI version on the right, a label pill on each. Great for a post.

usage: python3 side_by_side.py <real.mp4> <ai.mp4> <out.mp4> [--left "REAL · 922K views"] [--right "AI · $0.24"]
                               [--seconds 8.8] [--loop 1] [--sound left|right|none]

Output 1080x960 (two 540x960 halves, a thin black line between), 30 fps, H.264. Each side is scaled and centre-cropped to 9:16.
Left pill white, right pill yellow, black TikTok Sans Bold text. Only use real clips you are allowed to show, and put the real
view count on it (rounded down)."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'TikTokSans.ttf')


def pills(left, right, path):
    im = Image.new('RGBA', (1080, 960), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 31)
    try: f.set_variation_by_name('Bold')
    except Exception: pass
    for x0, text, fill in ((24, left, (245, 245, 242, 255)), (564, right, (250, 221, 32, 255))):
        if not text: continue
        w = d.textlength(text, font=f)
        d.rounded_rectangle((x0, 24, x0 + w + 46, 78), radius=27, fill=fill)
        d.text((x0 + 23, 51), text, font=f, fill='black', anchor='lm')
    d.rectangle((538, 0, 541, 959), fill=(0, 0, 0, 255))
    im.save(path); return path


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    real, ai, out = a[:3]
    arg = lambda k, dflt: a[a.index(k) + 1] if k in a else dflt
    secs = float(arg('--seconds', min(dur(real), dur(ai)))); loops = int(arg('--loop', 1)); sound = arg('--sound', 'none')
    png = pills(arg('--left', 'REAL'), arg('--right', 'AI'), out[:-4] + '_labels.png')
    pane = 'fps=30,scale=540:960:force_original_aspect_ratio=increase,crop=540:960,setsar=1'
    fc = (f'[0:v]{pane},trim=duration={secs},setpts=PTS-STARTPTS[l];[1:v]{pane},trim=duration={secs},setpts=PTS-STARTPTS[r];'
          f'[l][r]hstack=inputs=2[s];[s][2:v]overlay=0:0,format=yuv420p')
    fc += f',loop={loops - 1}:{int(secs * 30)}:0[v]' if loops > 1 else '[v]'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', real, '-i', ai, '-loop', '1', '-i', png, '-filter_complex', fc, '-map', '[v]']
    if sound in ('left', 'right'):
        cmd += ['-map', f"{0 if sound == 'left' else 1}:a?", '-c:a', 'aac', '-b:a', '128k']
    cmd += ['-t', f'{secs * loops:.3f}', '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True); os.remove(png); print(out)


if __name__ == '__main__':
    main()
