#!/usr/bin/env python3
"""finish.py: work/face.mov -> out/final.mp4 + out/cover.jpg

usage: python3 finish.py <project> [--hook "text on top"] [--overlay card.png --overlay-y 230]
                         [--music bed.mp3 --music-start 0] [--no-iphone] [--cover-t 0.7]

Sound (dry close phone mic): the cut voice -> 90 Hz high-pass + a small presence lift (+1.5 dB at 2.5-5 kHz) -> NO compressor
  (it flattened stressed words by up to 5 dB) -> NO reverb, NO room tone -> -14 LUFS, true peak -1.5 dB = work/voice.wav.
  Then the iPhone mic model on the voice stem only, then the optional music bed ducked about 17 dB under the voice.
Picture: the hook text (TikTok Sans, white with a dark edge, inside the safe zone) and any overlay on top of the face track,
  then the iPhone filter ONCE over the whole composed frame (a second pass doubles grain and sharpening).
Use only music you are allowed to use. Baked-in commercial songs can get muted: you can also post the silent version
(out/final_no_music.mp4) and add the sound in the TikTok or Instagram sound picker."""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'iphone'))
FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'TikTokSans.ttf')
SR = 44100


def sh(*c): subprocess.run(list(c), check=True)


def lufs(path):
    import re
    e = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])


def lufs_norm(src, dst, target=-14.0, tp=-1.5, sr=SR):
    """gain to the target loudness, then a fast peak limiter (only the few loudest syllables touch it)"""
    g = target - lufs(src)
    for _ in range(3):
        sh('ffmpeg', '-v', 'error', '-y', '-i', src, '-af', f'volume={g:.3f}dB,alimiter=limit={10 ** (tp / 20):.4f}:attack=3:release=60:level=false:latency=1,aresample={sr}',
           '-ac', '1', '-c:a', 'pcm_f32le', dst)
        err = target - lufs(dst)
        if abs(err) < 0.1: break
        g += err


def dry_chain(v):
    from scipy.signal import butter, sosfilt
    v = sosfilt(butter(2, 90, 'highpass', fs=SR, output='sos'), v)
    return v + 0.18 * sosfilt(butter(2, [2500, 5000], 'bandpass', fs=SR, output='sos'), v)


def music_mix(voice_wav, music, start, end, out_wav, sr):
    """music from `start`, -21 LUFS, ducked by the voice (sidechain 0.06 / 2.5:1 / 40 ms / 900 ms), 0.4 s fade in, 0.25 s fade out"""
    sh('ffmpeg', '-v', 'error', '-y', '-i', voice_wav, '-ss', f'{start}', '-i', music, '-filter_complex',
       f"[0:a]aformat=channel_layouts=stereo,asplit=2[vo][sc];[1:a]atrim=0:{end:.3f},asetpts=PTS-STARTPTS,loudnorm=I=-21:TP=-3:LRA=9,aresample={sr},"
       f"aformat=channel_layouts=stereo,afade=t=in:d=0.4,afade=t=out:st={end - 0.25:.3f}:d=0.25[m];[m][sc]sidechaincompress=threshold=0.06:ratio=2.5:attack=40:release=900[md];"
       f"[vo][md]amix=inputs=2:normalize=0:duration=first,atrim=0:{end:.3f},alimiter=limit=0.89:level=false:latency=1[a]",
       '-map', '[a]', '-ar', str(sr), out_wav)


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


def hook_png(text, path, y=230, size=64, width=1080, height=1920):
    """TikTok-style top text: white TikTok Sans Bold with a dark edge, centred, wrapped to fit x 120 to 960"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_name('Bold')
    except Exception: pass
    im = Image.new('RGBA', (width, height), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    lines = wrap(text, dr, f)
    for i, ln in enumerate(lines):
        w = dr.textlength(ln, font=f)
        dr.text(((width - w) / 2, y + i * size * 1.22), ln, font=f, fill='white', stroke_width=max(3, size // 12), stroke_fill=(0, 0, 0, 230))
    im.save(path); return path


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    import soundfile as sf
    d = os.path.abspath(a[0]); w = f'{d}/work'; os.makedirs(f'{d}/out', exist_ok=True)
    arg = lambda k, dflt=None: a[a.index(k) + 1] if k in a else dflt
    iphone = '--no-iphone' not in a
    END = round(json.load(open(f'{w}/timeline.json'))['total'] * 30) / 30

    # 1 voice stem: dry chain, -14 LUFS
    v, _ = sf.read(f'{w}/voice_cut.wav'); v = dry_chain(v)
    sf.write(f'{w}/voice_raw.wav', v / max(1, np.abs(v).max() * 1.05), SR, subtype='FLOAT'); lufs_norm(f'{w}/voice_raw.wav', f'{w}/voice.wav')
    # 2 the iPhone mic on the voice stem only (never twice)
    stem, sr = f'{w}/voice.wav', SR
    if iphone:
        import iphone_pass as IP
        sr = IP.MIC['sr']; y, _ = IP.mic(IP.load_audio(stem, sr), sr, 7); IP.finish_audio(y, sr, f'{w}/voice_mic.wav'); stem = f'{w}/voice_mic.wav'
    # 3 music (optional)
    sh('ffmpeg', '-v', 'error', '-y', '-i', stem, '-ac', '2', '-ar', str(sr), f'{w}/mix_nomusic.wav')
    mix = f'{w}/mix_nomusic.wav'
    if arg('--music'):
        music_mix(stem, arg('--music'), float(arg('--music-start', 0)), END, f'{w}/mix.wav', sr); mix = f'{w}/mix.wav'

    # 4 picture: face + hook text / overlay, then the iPhone filter once over the whole frame
    ins, fc, cur, idx = ['-i', f'{w}/face.mov'], '[0:v]setsar=1[b0];', 'b0', 1
    if arg('--hook'):
        ins += ['-loop', '1', '-i', hook_png(arg('--hook'), f'{w}/hook.png')]
        fc += f'[{cur}][{idx}:v]overlay=0:0:shortest=1[t{idx}];'; cur = f't{idx}'; idx += 1
    if arg('--overlay'):
        ins += ['-loop', '1', '-i', arg('--overlay')]
        fc += f"[{cur}][{idx}:v]overlay=(W-w)/2:{arg('--overlay-y', 230)}:shortest=1[t{idx}];"; cur = f't{idx}'; idx += 1
    fc += f'[{cur}]format=yuv420p[v]'
    sh('ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[v]', '-t', f'{END:.4f}', '-r', '30',
       '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', f'{w}/clean.mp4')
    pic = f'{w}/clean.mp4'
    if iphone:
        sh(sys.executable, os.path.join(HERE, '..', 'iphone', 'iphone_pass.py'), pic, f'{w}/pic.mp4', '--no-audio'); pic = f'{w}/pic.mp4'
    outs = [(mix, f'{d}/out/final.mp4')] + ([(f'{w}/mix_nomusic.wav', f'{d}/out/final_no_music.mp4')] if mix != f'{w}/mix_nomusic.wav' else [])
    for m, o in outs:
        sh('ffmpeg', '-v', 'error', '-y', '-i', pic, '-i', m, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k',
           '-ar', str(sr), '-ac', '2', '-shortest', '-movflags', '+faststart', o)
    sh('ffmpeg', '-v', 'error', '-y', '-ss', arg('--cover-t', '0.7'), '-i', f'{d}/out/final.mp4', '-frames:v', '1', '-q:v', '2', f'{d}/out/cover.jpg')
    print('done:', ', '.join(o for _, o in outs), f'+ out/cover.jpg ({END:.2f} s, voice -14 LUFS)')


if __name__ == '__main__':
    main()
