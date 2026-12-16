#!/usr/bin/env python3
"""sheet.py: QA contact sheet: the real driving clip (top row) over your AI clip (bottom row), 8 frames each, persona on the left.

usage: python3 sheet.py <driver.mp4> <ours.mp4> <out.jpg> [--persona persona.jpg] [--frames 8]

Look for: the face stays your persona (no drift toward the real person), hands are clean, no second face, no heavy smear,
the clothes are your persona's (not the real person's). One paid retry; a second fail means another driving clip."""
import subprocess, sys
from PIL import Image


def frame(path, t, h):
    w = int(h * 9 / 16) // 2 * 2
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', path, '-frames:v', '1', '-vf',
                          f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.frombytes('RGB', (w, h), raw) if len(raw) == w * h * 3 else Image.new('RGB', (w, h), 'red')


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    drv, ours, out = a[:3]
    N = int(a[a.index('--frames') + 1]) if '--frames' in a else 8
    H = 480; W = int(H * 9 / 16) // 2 * 2; D = min(dur(drv), dur(ours)) - 0.25
    img = Image.new('RGB', (W * (N + 1), H * 2), 'black')
    if '--persona' in a:
        p = Image.open(a[a.index('--persona') + 1]).convert('RGB'); s = max(W / p.width, H / p.height)
        p = p.resize((int(p.width * s) + 1, int(p.height * s) + 1)); x, y = (p.width - W) // 2, (p.height - H) // 2
        img.paste(p.crop((x, y, x + W, y + H)), (0, 0))
    for i in range(N):
        t = 0.02 + i * D / (N - 1)
        img.paste(frame(drv, t, H), (W * (i + 1), 0)); img.paste(frame(ours, t, H), (W * (i + 1), H))
    img.save(out, quality=85); print(out)


if __name__ == '__main__':
    main()
