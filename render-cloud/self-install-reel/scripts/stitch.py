#!/usr/bin/env python3
"""Stitch the animated steps into the finished reel (free, runs on your computer).

  python3 stitch.py runs/tv-mount/plan.json [--out runs/tv-mount/reel.mp4] [--no-music]

What it does, in this order:
  1. every clip in plan["clips"]: trim (clip "trim": [start, end] in seconds), speed ("speed": 1.25 = 25% faster),
     scale to 1080x1920 (crops to 9:16 first if needed), light sharpen, 30 fps, and "hold": 1.0 freezes the
     last frame for a second (use it on the final clip, so the finished job stays on screen)
  2. drops the last frame of every clip except the last one, because it is the same photo the next clip starts on.
     So the steps run into each other with no gap, no freeze and no black frame
  3. lays the hook box (hook.py) over the first plan["hook_seconds"] seconds (the reference: 3.0 s, then gone)
  4. adds the music bed: plan["music"] = {"file": "...", "start": 0, "lufs": -14, "fade": 1.2}, faded out at the end
  5. exports H.264 1080x1920 30 fps + AAC, ready for Instagram / TikTok, and a cover jpg (plan["cover_at"] seconds)

Clip paths default to clips/01.mp4, clips/02.mp4 ... next to the plan. Prints the final length.
"""
import argparse, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hook as hookmod  # noqa: E402


def probe(path):
    r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path],
                                  capture_output=True, text=True).stdout)
    v = next(s for s in r['streams'] if s['codec_type'] == 'video')
    n, d = v['r_frame_rate'].split('/')
    return int(v['width']), int(v['height']), float(r['format']['duration']), float(n) / float(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan')
    ap.add_argument('--out')
    ap.add_argument('--no-music', action='store_true')
    ap.add_argument('--no-hook', action='store_true')
    ap.add_argument('--crf', type=int, default=17)
    a = ap.parse_args()
    run = os.path.dirname(os.path.abspath(a.plan))
    plan = json.load(open(a.plan))
    out = a.out or os.path.join(run, 'reel.mp4')
    clips = plan['clips']
    W, H, FPS = 1080, 1920, 30

    inputs, chains, total = [], [], 0.0
    for i, c in enumerate(clips):
        path = os.path.join(run, c.get('file') or f'clips/{i + 1:02d}.mp4')
        w, h, dur, fin = probe(path)
        t0, t1 = (c.get('trim') or [0, None])
        t1 = dur if t1 is None else min(t1, dur)
        if i < len(clips) - 1 and (c.get('trim') or [0, None])[1] is None:
            t1 -= 1.0 / fin                       # shared boundary frame: keep it once
        speed = float(c.get('speed', 1.0))
        crop = ''
        if abs(w / h - 9 / 16) > 0.01:            # crop to 9:16 around the center
            if w / h > 9 / 16:
                crop = f'crop=ih*9/16:ih,'
            else:
                crop = f'crop=iw:iw*16/9,'
        hold = float(c.get('hold', 0))            # freeze the last frame this long (use on the final clip)
        pad = f',tpad=stop_mode=clone:stop_duration={hold}' if hold else ''
        inputs += ['-i', path]
        chains.append(f'[{i}:v]trim={t0:.4f}:{t1:.4f},setpts=(PTS-STARTPTS)/{speed},{crop}'
                      f'scale={W}:{H}:flags=lanczos,unsharp=5:5:0.55:5:5:0,fps={FPS}{pad},setsar=1,format=yuv420p[v{i}]')
        total += (t1 - t0) / speed + hold
    n = len(clips)
    fc = ';'.join(chains) + ';' + ''.join(f'[v{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[cat]'
    last = '[cat]'
    k = n
    tmp = tempfile.mkdtemp()
    if plan.get('hook') and not a.no_hook:
        hp = os.path.join(tmp, 'hook.png')
        hookmod.render(plan['hook'], hp, top=plan.get('hook_top', 386))
        inputs += ['-loop', '1', '-t', f'{total:.3f}', '-i', hp]
        hs = float(plan.get('hook_seconds', 3.0))
        fc += f';{last}[{k}:v]overlay=0:0:enable=\'lt(t,{hs})\'[vh]'
        last = '[vh]'
        k += 1
    amap = []
    m = plan.get('music')
    if m and not a.no_music:
        mp = os.path.join(run, m['file']) if not os.path.isabs(m['file']) else m['file']
        inputs += ['-ss', str(m.get('start', 0)), '-i', mp]
        fade = float(m.get('fade', 1.2))
        fc += (f';[{k}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,loudnorm=I={m.get("lufs", -14)}:TP=-1.5:LRA=11,'
               f'afade=t=in:st=0:d=0.05,afade=t=out:st={max(0, total - fade):.3f}:d={fade},aresample=48000[a]')
        amap = ['-map', '[a]', '-c:a', 'aac', '-b:a', '192k']
    cmd = ['ffmpeg', '-y', '-v', 'error', *inputs, '-filter_complex', fc, '-map', last, *amap,
           '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf), '-profile:v', 'high', '-pix_fmt', 'yuv420p',
           '-r', str(FPS), '-t', f'{total:.3f}', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    cover = os.path.splitext(out)[0] + '_cover.jpg'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(plan.get('cover_at', 0.5)), '-i', out, '-frames:v', '1', '-q:v', '2', cover], check=True)
    print(json.dumps({'reel': out, 'seconds': round(total, 2), 'cover': cover}))


if __name__ == '__main__':
    main()
