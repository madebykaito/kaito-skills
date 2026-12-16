#!/usr/bin/env python3
"""reaction.py: a real reaction clip + your persona -> the same reaction, done by your persona.

usage: python3 reaction.py --driver real.mp4 --persona persona.jpg --out out.mp4 [--start 1.2] [--seconds 3]
                           [--man] [--outfit "a plain grey hoodie"] [--keep "her own hair, the mole on her cheek"]
                           [--voice VOICE_ID] [--quote] [--frame-only]

1. Cuts the driving clip from the real video: --start, --seconds long (3 s for a reaction; exactly 90 frames, since the model
   bills whole seconds and rejects 2.9 s).
2. Frame 0 of that cut, with your persona swapped in (gpt-image-2, 2k, 9:16, about $0.03). Saved next to --out as *_start.jpg.
   LOOK AT IT before step 3 (--frame-only stops here).
3. Kling 2.6 Motion Control, 720p, driven by the real clip (about $0.07 per second: $0.21 for 3 s). Content-filter blocks are
   not charged: the script retries them.
--voice: keep the real clip's sound, voice-swapped into this ElevenLabs voice (motion transfer of a talking clip, up to 10 s).
Prices seen Dec 2026. Keys: VIDLAB_API_KEY, ELEVENLABS_API_KEY (only with --voice)."""
import argparse, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
PROMPTS = os.path.join(HERE, '..', '..', 'prompts')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--driver', required=True); ap.add_argument('--persona', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--start', type=float, default=0.0); ap.add_argument('--seconds', type=int, default=3)
    ap.add_argument('--man', action='store_true')
    ap.add_argument('--outfit', default='the clothes from image 2'); ap.add_argument('--keep', default='the hair and any marks from image 2')
    ap.add_argument('--voice'); ap.add_argument('--quote', action='store_true'); ap.add_argument('--frame-only', action='store_true')
    a = ap.parse_args()
    import vidlab
    base = a.out[:-4] if a.out.endswith('.mp4') else a.out
    drive, f0, start_png, start_jpg = base + '_drive.mp4', base + '_f0.jpg', base + '_start.png', base + '_start.jpg'
    n = a.seconds * 30
    enc = ['-frames:v', str(n), '-r', '30', '-bf', '0', '-use_editlist', '0']   # exactly n frames, no B-frame delay or edit-list padding
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a.start:.3f}', '-t', str(a.seconds + 0.3), '-i', a.driver, '-an',
                    '-vf', 'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280', '-c:v', 'libx264', '-crf', '18', *enc, drive], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', drive, '-frames:v', '1', '-q:v', '3', f0], check=True)

    m = a.man
    prompt = open(os.path.join(PROMPTS, 'reaction-frame-swap.txt')).read().strip().format(
        noun='man' if m else 'woman', pos='his' if m else 'her', Pron='He' if m else 'She', pron='he' if m else 'she',
        obj='him' if m else 'her', outfit=a.outfit, keep=a.keep)
    face = vidlab.small_jpg(a.persona, base + '_persona_s.jpg', 1024, 88)
    img_in = {'prompt': prompt, 'images': [vidlab.data_url(f0, 'image/jpeg'), vidlab.data_url(face, 'image/jpeg')], 'aspect_ratio': '9:16', 'resolution': '2k'}
    if a.quote:
        print('frame swap :', {k: v for k, v in vidlab.quote('gpt-image-2', img_in).items() if k in ('quoted_usd', 'estimated_seconds')})
        mc = {'prompt': 'x', 'images': [vidlab.data_url(f0, 'image/jpeg')], 'video': vidlab.data_url(drive, 'video/mp4'), 'duration': a.seconds, 'resolution': '720p'}
        print('motion ctrl:', {k: v for k, v in vidlab.quote('kling-2.6-motion-control', mc).items() if k in ('quoted_usd', 'estimated_seconds')}); return
    if not os.path.exists(start_jpg):
        for attempt in range(3):
            try:
                _, g = vidlab.run('gpt-image-2', img_in, start_png, max_cost=0.06); print('start frame ok, $', vidlab.cost(g)); break
            except Exception as e:
                print('start frame failed:', str(e)[:160]); time.sleep(6)
        else:
            raise SystemExit('start frame failed 3 times')
        vidlab.small_jpg(start_png, start_jpg, 1280, 92); os.remove(start_png)
    print('start frame:', start_jpg)
    if a.frame_only: return

    # inline data URLs (bodies max about 1 MB): shrink the driver until it fits
    sj = vidlab.small_jpg(start_jpg, base + '_start_s.jpg', 1280, 85); sd = base + '_drive_s.mp4'
    for crf in (26, 30, 34, 38):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', drive, '-an', '-c:v', 'libx264', '-crf', str(crf), '-preset', 'slow', *enc, sd], check=True)
        if (os.path.getsize(sd) + os.path.getsize(sj)) * 1.34 < 930_000: break
    mc = {'prompt': open(os.path.join(PROMPTS, 'motion-control.txt')).read().strip(), 'images': [vidlab.data_url(sj, 'image/jpeg')],
          'video': vidlab.data_url(sd, 'video/mp4'), 'duration': a.seconds, 'resolution': '720p'}
    silent = base + '_silent.mp4' if a.voice else a.out
    for attempt in range(6):  # content-filter blocks are free: retry
        try:
            _, g = vidlab.run('kling-2.6-motion-control', mc, silent, max_cost=round(0.08 * a.seconds + 0.02, 2)); print('motion control ok, $', vidlab.cost(g)); break
        except Exception as e:
            print('motion control failed:', str(e)[:160]); time.sleep(5)
    else:
        raise SystemExit('motion control failed 6 times: try another driving clip')
    for f in (sj, sd, face):
        if os.path.exists(f): os.remove(f)
    if a.voice:
        import elevenlabs as EL
        wav = base + '_real.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a.start:.3f}', '-t', str(a.seconds), '-i', a.driver, '-vn', '-ac', '1', '-ar', '44100', wav], check=True)
        sw = EL.sts(wav, base + '_voice.mp3', a.voice)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', sw, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', a.out], check=True)
    print('done:', a.out, '| check it with sheet.py before you keep it')


if __name__ == '__main__':
    main()
