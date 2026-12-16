#!/usr/bin/env python3
"""hook_video.py: the reaction hook format for an app: a 2.9 s silent reaction with a caption hook, then a hard cut to
your real app for about 6 to 7 s with one short line under it.

usage: python3 hook_video.py --reaction clip.mp4 --hook "I could literally kiss whoever showed me this app"
                             --demo app_recording.mp4 --out out.mp4 [--demo-start 0] [--demo-seconds 6.5]
                             [--caption "it's called <your app>"] [--hook-y 1300] [--caption-y 1395] [--fit-black]
                             [--music track.mp3 --music-start 0]

1080x1920, 30 fps. Hook in a caption bar (white TikTok Sans on a see-through black full-width bar). Keep the text inside
x 120 to 960 and the bar between y 230 and 1500 (the parts of the screen the app's own buttons do not cover), never over the face:
move it with --hook-y after you look at the frame. The app is drawn at 94% height, top-aligned, side margins filled with a
blurred copy of it (--fit-black for apps with a black background). The demo must be the REAL app, recorded from the
released build. Writes a cover jpg next to the video. Check frames: caption readable, spelled right, inside the safe zone."""
import argparse, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'TikTokSans.ttf')
REACT_FRAMES = 88  # 2.93 s


def wrap(text, draw, font, max_w=840):
    """greedy wrap to find the line count, then re-wrap to even line lengths (no lone last word)"""
    def greedy(limit):
        lines, cur = [], ''
        for word in text.split():
            t = (cur + ' ' + word).strip()
            if draw.textlength(t, font=font) <= limit or not cur: cur = t
            else: lines.append(cur); cur = word
        return lines + [cur]
    lines = greedy(max_w)
    if len(lines) > 1:
        target = draw.textlength(text, font=font) / len(lines)
        for slack in (1.0, 1.08, 1.16, 1.25):
            even = greedy(min(max_w, target * slack))
            if len(even) == len(lines): return even
    return lines


def bar(text, path, y, size=50):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_name('Medium')
    except Exception: pass
    im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lines = wrap(text, d, f)
    lh = int(size * 1.25); h = lh * len(lines) + 28
    d.rectangle((0, y, 1080, y + h), fill=(0, 0, 0, 140))
    for i, ln in enumerate(lines):
        d.text((540, y + 14 + i * lh + lh / 2), ln, font=f, fill='white', anchor='mm')
    im.save(path); return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--reaction', required=True); ap.add_argument('--hook', required=True); ap.add_argument('--demo', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--demo-start', type=float, default=0.0); ap.add_argument('--demo-seconds', type=float, default=6.5)
    ap.add_argument('--caption', default=''); ap.add_argument('--hook-y', type=int, default=1300); ap.add_argument('--caption-y', type=int, default=1395)
    ap.add_argument('--fit-black', action='store_true'); ap.add_argument('--music'); ap.add_argument('--music-start', type=float, default=0.0)
    a = ap.parse_args()
    base = a.out[:-4]
    h1 = bar(a.hook, base + '_hook.png', a.hook_y)
    h2 = bar(a.caption, base + '_cap.png', a.caption_y) if a.caption else None
    T = REACT_FRAMES / 30 + a.demo_seconds
    if a.fit_black:
        demo = 'scale=-2:1804:flags=lanczos,pad=1080:1920:(ow-iw)/2:0:black,setsar=1[d0]'
    else:
        demo = ('split[da][db];[da]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=12:3,'
                'scale=1080:1920:flags=bicubic,eq=brightness=-0.05[dbg];[db]scale=-2:1804:flags=lanczos[dfg];[dbg][dfg]overlay=(W-w)/2:0,setsar=1[d0]')
    ins = ['-i', a.reaction, '-ss', f'{a.demo_start}', '-i', a.demo, '-loop', '1', '-i', h1]
    fc = (f'[0:v]fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,trim=end_frame={REACT_FRAMES},setpts=PTS-STARTPTS,setsar=1[r0];'
          f'[r0][2:v]overlay=0:0:shortest=1[r];'
          f'[1:v]fps=30,tpad=stop_mode=clone:stop_duration=3,trim=duration={a.demo_seconds},setpts=PTS-STARTPTS,{demo};')
    if h2:
        ins += ['-loop', '1', '-i', h2]; fc += '[d0][3:v]overlay=0:0:shortest=1[d];'
    else:
        fc += '[d0]null[d];'
    fc += '[r][d]concat=n=2:v=1:a=0,format=yuv420p[v]'
    if a.music:
        ins += ['-ss', f'{a.music_start}', '-i', a.music]; k = 4 if h2 else 3
        fc += f';[{k}:a]atrim=0:{T:.3f},asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5,afade=t=out:st={T - 0.3:.3f}:d=0.3[a]'; amap = ['-map', '[a]']
    else:
        ins += ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']; amap = ['-map', f'{4 if h2 else 3}:a']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[v]', *amap, '-t', f'{T:.3f}', '-r', '30',
                    '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', a.out], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '0.8', '-i', a.out, '-frames:v', '1', '-q:v', '3', base + '_cover.jpg'], check=True)
    for p in (h1, h2):
        if p and os.path.exists(p): os.remove(p)
    print(a.out, f'{T:.2f} s', '+ cover')


if __name__ == '__main__':
    main()
