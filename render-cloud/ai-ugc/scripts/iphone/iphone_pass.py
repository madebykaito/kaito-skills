#!/usr/bin/env python3
"""iphone_pass.py <in.mp4> <out.mp4> [--seed N] [--no-video] [--no-audio] [--motion 1.0] [--keep] [--info run.json]

Finishing pass that makes an AI talking-head clip look and sound like it was filmed on an iPhone FRONT camera.
Run it ONCE over the whole finished frame (hook text and cards included), never twice on the same picture (double grain and
sharpening). If the voice stem was already passed through the mic model, use --no-audio here.
About 5 s of work per second of video. Needs: pip install numpy scipy soundfile opencv-contrib-python (cv2.ximgproc).
The camera-encode step uses Apple's hardware HEVC encoder on a Mac (hevc_videotoolbox) and falls back to libx265 elsewhere.

PICTURE (per frame, float RGB; numbers are the defaults in PIC below, tuned so the result measured after a simulated
TikTok re-encode sits inside 13 real iPhone front-camera creator clips):
  1 upscale + detail recovery  input not 1080x1920 -> Lanczos to 1080x1920. Then a luma-only unsharp at the scale of the
                               upscale blur (sigma 1.1 px, amount 1.0) with coring (detail under ~1.5/255 is not sharpened, so
                               grain and compression mush are left alone) and an overshoot clamp (+-2/255 past the local min/max:
                               no halo from this step). Brings back the crispness the 720p source lost without an 'AI upscaler'
                               plastic look.
  2 lens                       very slight barrel distortion (k1 0.012 at the frame corner) + 1.6 % zoom so no edge shows.
  3 hand-held micro-motion     smooth random camera motion: translation std 0.75 px (slow 0.15 Hz drift + 0.3-1.2 Hz sway),
                               tiny 5-9 Hz tremor 0.05 px, roll std 0.02 deg, capped at 2.2 px. Same remap as step 2 (one
                               interpolation, bicubic). Seeded: a re-run gives the same motion. --motion 0 = locked tripod.
  4 lens vignette              faint: corners x0.93 (about -0.1 EV), smooth falloff (r^2.4).
  5 Smart HDR tone             edge-aware base layer (guided filter, radius 28 px at half size): shadows lifted (most at
                               mid-shadows, +2.5/255 toe on the blacks), highlights rolled off with a soft shoulder above 0.86,
                               local contrast x1.45 (the 'Smart HDR' clarity).
  6 color                      white balance a touch warm (R x1.01, B x0.99), saturation x1.08, skin hues (YCbCr angle
                               around 125 deg) a little redder and less yellow (Cr x1.08, Cb x0.94) = 'slight skin warmth';
                               deep shadows 35 % less saturated (phone chroma noise reduction; stops lifted darks going blue).
  7 ISP sharpening             edge-masked luma unsharp, sigma 1.5 px, amount 0.85, NOT clamped: the 1-2 px edge halo of
                               phone sharpening, on edges and texture only (flat skin and walls are left alone).
  8 sensor noise               luma noise sigma (2.0*(1-Y)^2 + 0.55)/255 = heavier in the dark (2.6 at black, 0.55 at white),
                               slightly soft grain (0.55 px), partly carried frame to frame (rho 0.45, like temporal NR);
                               chroma noise 0.7/255, coarser (1.2 px).
  9 camera encode              Apple VideoToolbox HEVC at 7 Mbps (the Mac's media engine, same encoder family as the iPhone):
                               real HEVC softness in flat areas and smeared fine noise.
 10 delivery file              H.264 High, 9 Mbps (max 10), 1080x1920, 30 fps, BT.709 tags, AAC 48 kHz 160 kbps.

SOUND (iPhone mic, NO reverb, NO room; numbers in MIC below):
  a mic noise floor           steady pink noise with a little extra below 200 Hz, 57 dB under the speech level (measured in
                               the 300-4000 Hz band). Pauses are no longer digital silence. No tails,
                               no reflections, nothing that decays after a word.
  b mic response               high-pass 80 Hz (12 dB/oct), presence bump +1.5 dB at 5 kHz (Q 1.5), gentle -2 dB shelf above
                               7 kHz (phone mic + AAC roll-off; keeps s/t sounds from getting crisper than real creators),
                               low-pass 12 kHz (24 dB/oct),
                               all zero-phase (a causal high-pass raised peaks 1.9 dB and the limiter then flattened stress).
  c AGC                        slow phrase-level gain riding on a 1.2 s loudness window: 0.2 dB of correction per dB of
                               difference, -2.5/+2 dB at most, attack 150 ms, release 1.2 s; in pauses it drifts up 0.5 dB.
                               Far too slow to touch syllable stress (measured: stress gap within 0.3 dB of the input).
  d level                      -14 LUFS, true peak -1.5 dBTP (same as the edit), AAC.
Nothing moves in time: lips stay in sync (checked: audio lag vs input 0 ms, same frame count)."""
import os, sys, json, subprocess, argparse, tempfile, shutil
import numpy as np, cv2, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, lfilter, filtfilt

W, H, FPS = 1080, 1920, 30
PIC = dict(
    rec_sigma=1.1, rec_amount=1.0, rec_core=(0.002, 0.006), rec_clamp=0.008,            # 1 detail recovery
    k1=0.012, zoom=1.016,                                                                # 2 lens
    shift_std=0.75, drift_std=0.45, drift_hz=0.15, sway_hz=(0.3, 1.2), tremor_std=0.05, roll_std_deg=0.02,   # 3 motion
    vignette=0.07, vignette_pow=2.4,                                                     # 4 vignette
    gf_radius=28, gf_eps=4e-3, lift=0.38, lift_end=0.55, toe=0.010, knee=0.86, local_contrast=0.45, # 5 tone
    wb_r=1.01, wb_b=0.99, sat=1.08, skin_cr=1.08, skin_cb=0.94, skin_hue=125.0, skin_width=28.0, shadow_desat=0.35,    # 6 color
    sh_sigma=1.5, sh_amount=0.85, sh_edge=(0.010, 0.04),                                 # 7 sharpening
    n_dark=2.0, n_floor=0.55, n_grain=0.55, n_rho=0.45, n_chroma=0.7, n_chroma_grain=1.2,  # 8 noise (0-255 units)
    hevc_kbps=7000, h264_kbps=9000, h264_max_kbps=10000)                                 # 9-10 encode
MIC = dict(floor_db=-57.0, low_boost_db=4.0, hp_hz=80, hp_order=2, presence_hz=5000, presence_db=1.5, presence_q=1.5, shelf_hz=7000, shelf_db=-2.0, lp_hz=12000, lp_order=4,
           agc_win_s=1.2, agc_slope=0.20, agc_min_db=-2.5, agc_max_db=2.0, agc_pause_db=0.5, agc_attack_s=0.15, agc_release_s=1.2,
           lufs=-14.0, tp=-1.5, sr=48000)

def sh(*c): subprocess.run(list(c), check=True)


def _hevc():
    # the Mac's media engine (same encoder family as the iPhone); libx265 elsewhere
    enc = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], capture_output=True, text=True).stdout
    return ['-c:v', 'hevc_videotoolbox'] if 'hevc_videotoolbox' in enc else ['-c:v', 'libx265', '-preset', 'medium']


HEVC = _hevc()
def probe(p):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate,nb_frames', '-show_entries', 'format=duration',
                                   '-of', 'json', p], capture_output=True, text=True).stdout)
    v = next((s for s in j['streams'] if s['codec_type'] == 'video'), None); a = any(s['codec_type'] == 'audio' for s in j['streams'])
    return v, a, float(j['format']['duration'])
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def luma(rgb): return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

# ---------------------------------------------------------------- picture
class Picture:
    def __init__(self, n_frames, seed, motion=1.0, p=PIC):
        self.p = p; self.rng = np.random.default_rng(seed); self.n = n_frames
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = (W - 1) / 2, (H - 1) / 2; self.cx, self.cy = cx, cy
        rh = np.hypot(cx, cy); dx, dy = xx - cx, yy - cy; r2 = (dx * dx + dy * dy) / (rh * rh)
        f = (1 + p['k1'] * r2) / p['zoom']                        # barrel: periphery sampled from further out, then zoom
        self.bx, self.by = dx * f, dy * f                         # source offsets from center (before motion)
        self.vig = (1 - p['vignette'] * np.power(r2, p['vignette_pow'] / 2)).astype(np.float32)[..., None]
        self.motion = self._motion(n_frames, motion); self.prev_noise = None
    def _motion(self, n, scale):
        p = self.p; t = np.arange(n + 60)
        def band(lo, hi, std):
            x = self.rng.standard_normal(len(t))
            sos = butter(2, [lo, hi], 'bandpass', fs=FPS, output='sos') if lo else butter(2, hi, 'lowpass', fs=FPS, output='sos')
            y = sosfiltfilt(sos, x); return (y - y.mean()) / (y.std() + 1e-9) * std
        lo_, hi_ = p['sway_hz']
        tx = band(lo_, hi_, p['shift_std']) + band(0, p['drift_hz'], p['drift_std']) + band(5, 9, p['tremor_std'])
        ty = band(lo_, hi_, p['shift_std']) + band(0, p['drift_hz'], p['drift_std']) + band(5, 9, p['tremor_std'])
        th = np.deg2rad(band(lo_, hi_, p['roll_std_deg']))
        tx, ty = np.clip(tx, -2.2, 2.2), np.clip(ty, -2.2, 2.2)
        return np.stack([tx, ty, th], 1)[30:30 + n] * scale
    def geometry(self, rgb, k):
        tx, ty, th = self.motion[min(k, len(self.motion) - 1)]
        c, s = np.cos(th), np.sin(th)
        mx = (self.cx + c * self.bx - s * self.by + tx).astype(np.float32); my = (self.cy + s * self.bx + c * self.by + ty).astype(np.float32)
        return cv2.remap(rgb, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    def frame(self, rgb, k):
        p = self.p
        # 1 detail recovery (luma, cored, overshoot-clamped)
        Y = luma(rgb); d = Y - cv2.GaussianBlur(Y, (0, 0), p['rec_sigma'])
        d *= smoothstep(p['rec_core'][0], p['rec_core'][1], np.abs(d))
        Y1 = Y + p['rec_amount'] * d; ker = np.ones((3, 3), np.uint8)
        Y1 = np.clip(Y1, cv2.erode(Y, ker) - p['rec_clamp'], cv2.dilate(Y, ker) + p['rec_clamp'])
        rgb = rgb + (Y1 - Y)[..., None]
        # 2-3 lens + motion, 4 vignette
        rgb = self.geometry(rgb, k) * self.vig
        # 5 Smart HDR style tone on an edge-aware base layer
        Y = np.clip(luma(rgb), 0, None); ys = cv2.resize(Y, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        base = cv2.resize(cv2.ximgproc.guidedFilter(ys, ys, p['gf_radius'] // 2, p['gf_eps']), (W, H), interpolation=cv2.INTER_LINEAR)
        det = Y - base
        b2 = base + p['lift'] * base * (1 - smoothstep(0.0, p['lift_end'], base)) + p['toe'] * (1 - smoothstep(0.0, 0.12, base))
        kn = p['knee']; hi = b2 > kn; b2[hi] = kn + (1 - kn) * np.tanh((b2[hi] - kn) / (1 - kn))
        Y2 = b2 + (1 + p['local_contrast']) * det
        e = 0.02; rgb = rgb * ((np.clip(Y2, 0, None) + e) / (Y + e))[..., None]
        # 6 color
        rgb[..., 0] *= p['wb_r']; rgb[..., 2] *= p['wb_b']
        Y = luma(rgb); Cb = (rgb[..., 2] - Y) / 1.8556; Cr = (rgb[..., 0] - Y) / 1.5748
        hue = np.degrees(np.arctan2(Cr, Cb)); chroma = np.hypot(Cb, Cr)
        skin = np.exp(-0.5 * ((hue - p['skin_hue']) / p['skin_width']) ** 2) * smoothstep(0.01, 0.03, chroma)
        Cb = Cb * p['sat'] * (1 + (p['skin_cb'] - 1) * skin); Cr = Cr * p['sat'] * (1 + (p['skin_cr'] - 1) * skin)
        sd = 1 - p['shadow_desat'] * (1 - smoothstep(0.03, 0.18, Y)); Cb = Cb * sd; Cr = Cr * sd          # phones desaturate deep shadows
        # 7 ISP edge sharpening (halo kept)
        g = cv2.GaussianBlur(Y, (0, 0), 1.0); grad = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)) / 8
        Y = Y + p['sh_amount'] * smoothstep(p['sh_edge'][0], p['sh_edge'][1], grad) * (Y - cv2.GaussianBlur(Y, (0, 0), p['sh_sigma']))
        # 8 sensor noise (luma heavier in the dark, partly carried over frames; coarser chroma)
        def grain(sig):
            z = cv2.GaussianBlur(self.rng.standard_normal((H, W)).astype(np.float32), (0, 0), sig); return z / (z.std() + 1e-9)
        nz = grain(p['n_grain'])
        if self.prev_noise is not None: nz = p['n_rho'] * self.prev_noise + np.sqrt(1 - p['n_rho'] ** 2) * nz
        self.prev_noise = nz
        Yc = np.clip(Y, 0, 1); Y = Y + nz * (p['n_dark'] * (1 - Yc) ** 2 + p['n_floor']) / 255
        Cb = Cb + grain(p['n_chroma_grain']) * p['n_chroma'] / 255; Cr = Cr + grain(p['n_chroma_grain']) * p['n_chroma'] / 255
        R = Y + 1.5748 * Cr; B = Y + 1.8556 * Cb; G = (Y - 0.2126 * R - 0.0722 * B) / 0.7152
        return np.clip(np.stack([R, G, B], -1), 0, 1)

def picture(src, dst_mov, seed=7, motion=1.0, p=PIC):
    """src video -> dst_mov (HEVC 'camera' file, no audio)"""
    v, _, D = probe(src); n = int(round(D * FPS)) + 2; pic = Picture(n, seed, motion, p)
    vf = f"fps={FPS},scale={W}:{H}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709,format=rgb48le"
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-an', '-vf', vf, '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-vf', 'scale=in_color_matrix=bt709:out_color_matrix=bt709:out_range=tv,format=nv12',
                            *HEVC, '-b:v', f"{p['hevc_kbps']}k", '-tag:v', 'hvc1', '-g', '30',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', dst_mov], stdin=subprocess.PIPE)
    fb = W * H * 3 * 2; k = 0
    while True:
        buf = dec.stdout.read(fb)
        if len(buf) < fb: break
        rgb = np.frombuffer(buf, np.uint16).reshape(H, W, 3).astype(np.float32) / 65535
        enc.stdin.write((pic.frame(rgb, k) * 65535 + 0.5).astype(np.uint16).tobytes()); k += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    json.dump(dict(frames=k, motion_px=dict(std_x=round(float(pic.motion[:k, 0].std()), 3), std_y=round(float(pic.motion[:k, 1].std()), 3),
                                             max=round(float(np.abs(pic.motion[:k, :2]).max()), 2),
                                             frame_rms=round(float(np.sqrt(np.mean(np.sum(np.diff(pic.motion[:k, :2], axis=0) ** 2, 1)))), 3)),
                   roll_deg_std=round(float(np.degrees(pic.motion[:k, 2]).std()), 4)), open(dst_mov + '.json', 'w'))
    return k

# ---------------------------------------------------------------- sound
def load_audio(path, sr):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)
def band_db(x, sr, win=0.01):
    y = sosfiltfilt(butter(4, [300, 4000], 'bandpass', fs=sr, output='sos'), x); h = int(win * sr); n = len(y) // h
    return 10 * np.log10((y[:n * h].reshape(n, h) ** 2).mean(1) + 1e-20)
def peaking(f0, db, q, sr):
    A = 10 ** (db / 40); w = 2 * np.pi * f0 / sr; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A]); return b / a[0], a / a[0]
def high_shelf(f0, db, sr, q=0.7):
    A = 10 ** (db / 40); w = 2 * np.pi * f0 / sr; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)])
    a = np.array([(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al]); return b / a[0], a / a[0]
def lufs_of(x, sr):
    import re
    t = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name; sf.write(t, x.astype(np.float32), sr)
    e = subprocess.run(['ffmpeg', '-nostats', '-i', t, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; os.remove(t)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])
def mic(x, sr, seed=7, m=MIC):
    """mono speech (edit level) -> phone-mic version. Returns (y, info)."""
    rng = np.random.default_rng(seed + 1000); info = {}
    # a noise floor: pink (1/f) + a little more below 200 Hz, calibrated in the 300-4000 Hz band vs the speech level
    n = len(x); wn = rng.standard_normal(n + sr)
    b_p = [0.049922035, -0.095993537, 0.050612699, -0.004408786]; a_p = [1, -2.494956002, 2.017265875, -0.522189400]   # pink filter (Kellet)
    pink = lfilter(b_p, a_p, wn)[sr:]; low = sosfilt(butter(2, 200, 'lowpass', fs=sr, output='sos'), rng.standard_normal(n))
    noise = pink / pink.std() + low / low.std() * 10 ** (m['low_boost_db'] / 20) * 0.5
    sp = band_db(x, sr); speech = np.median(sp[sp > sp.max() - 35])                    # median level of the voiced/speech windows
    nb = np.median(band_db(noise, sr)); noise *= 10 ** ((speech + m['floor_db'] - nb) / 20)
    info['speech_band_db'] = round(float(speech), 1); info['floor_vs_speech_db'] = m['floor_db']
    y = x + noise
    # b mic response, ZERO-PHASE (forward + backward, so orders and dB are halved in the design). A causal 80 Hz high-pass
    #   rotates the low-end phase, raises the crest factor 1.9 dB, and the -1.5 dBTP limiter then shaves the stressed syllables
    #   (stress -0.7 dB, measured). Zero-phase keeps the crest factor and the exact timing.
    y = sosfiltfilt(butter(m['hp_order'] // 2, m['hp_hz'], 'highpass', fs=sr, output='sos'), y)
    b, a = peaking(m['presence_hz'], m['presence_db'] / 2, m['presence_q'], sr); y = filtfilt(b, a, y)
    b, a = high_shelf(m['shelf_hz'], m['shelf_db'] / 2, sr); y = filtfilt(b, a, y)
    y = sosfiltfilt(butter(m['lp_order'] // 2, m['lp_hz'], 'lowpass', fs=sr, output='sos'), y)
    # c AGC: slow phrase-level gain riding
    h = int(0.01 * sr); nf = len(y) // h + 1; yp = np.pad(y, (0, nf * h - len(y)))
    e = 10 * np.log10((yp.reshape(nf, h) ** 2).mean(1) + 1e-20); k = max(1, int(m['agc_win_s'] / 0.01))
    env = 10 * np.log10(np.convolve(10 ** (e / 10), np.ones(k) / k, 'same') + 1e-20)
    act = env > np.percentile(env, 95) - 30; ref = np.median(env[act])
    want = np.where(act, np.clip(-(env - ref) * m['agc_slope'], m['agc_min_db'], m['agc_max_db']), m['agc_pause_db'])
    g = np.zeros(nf); ca, cr = np.exp(-0.01 / m['agc_attack_s']), np.exp(-0.01 / m['agc_release_s']); cur = 0.0
    for i in range(nf):
        c = ca if want[i] < cur else cr; cur = c * cur + (1 - c) * want[i]; g[i] = cur
    gs = np.interp(np.arange(len(y)), np.arange(nf) * h + h / 2, g); y = y * 10 ** (gs / 20)
    info['agc_gain_db'] = dict(min=round(float(g.min()), 2), max=round(float(g.max()), 2), speech_median=round(float(np.median(g[act])), 2))
    return y, info
def finish_audio(y, sr, out_wav, m=MIC):
    t = out_wav + '_pre.wav'; sf.write(t, (y / max(1, np.abs(y).max() * 1.05)).astype(np.float32), sr, subtype='FLOAT')
    gdb = m['lufs'] - lufs_of(y / max(1, np.abs(y).max() * 1.05), sr)
    for _ in range(3):
        sh('ffmpeg', '-v', 'error', '-y', '-i', t, '-af', f"volume={gdb:.3f}dB,alimiter=limit={10 ** (m['tp'] / 20):.4f}:attack=3:release=60:level=false:latency=1,aresample={sr}",
           '-ac', '1', '-c:a', 'pcm_f32le', out_wav)
        err = m['lufs'] - lufs_of(load_audio(out_wav, sr), sr)
        if abs(err) < 0.1: break
        gdb += err
    os.remove(t)

# ---------------------------------------------------------------- main
def run(src, dst, seed=7, video=True, audio=True, motion=1.0, keep=False, info_path=None):
    v, has_a, D = probe(src); tmp = tempfile.mkdtemp(prefix='iphone_pass_'); info = dict(src=src, seed=seed, PIC=PIC, MIC=MIC)
    vid = src
    if video:
        vid = f'{tmp}/camera.mov'; picture(src, vid, seed, motion); info['motion'] = json.load(open(vid + '.json'))
    aud = None
    if has_a:
        x = load_audio(src, MIC['sr'])
        if audio: y, info['mic'] = mic(x, MIC['sr'], seed)
        else: y = x
        aud = f'{tmp}/mic.wav'; finish_audio(y, MIC['sr'], aud) if audio else sf.write(aud, y.astype(np.float32), MIC['sr'], subtype='FLOAT')
    a = ['ffmpeg', '-v', 'error', '-y', '-i', vid]
    if aud: a += ['-i', aud]
    a += ['-map', '0:v'] + (['-map', '1:a'] if aud else []) + ['-t', f'{D:.4f}', '-vf', f'fps={FPS},format=yuv420p',
          '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-b:v', f"{PIC['h264_kbps']}k", '-maxrate', f"{PIC['h264_max_kbps']}k", '-bufsize', f"{2 * PIC['h264_max_kbps']}k",
          '-g', '30', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']
    if aud: a += ['-c:a', 'aac', '-b:a', '160k', '-ar', str(MIC['sr']), '-ac', '2']
    a += ['-movflags', '+faststart', dst]; sh(*a)
    if info_path: json.dump(info, open(info_path, 'w'), indent=1, default=str)
    if keep: print('kept', tmp)
    else: shutil.rmtree(tmp)
    return info

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--seed', type=int, default=7); ap.add_argument('--no-video', action='store_true'); ap.add_argument('--no-audio', action='store_true')
    ap.add_argument('--motion', type=float, default=1.0, help='scale of the hand-held motion (0 = locked)'); ap.add_argument('--keep', action='store_true')
    ap.add_argument('--info', help='write the settings + motion/AGC numbers used to this json')
    a = ap.parse_args(); info = run(a.src, a.dst, a.seed, not a.no_video, not a.no_audio, a.motion, a.keep, a.info)
    print(json.dumps({k: info.get(k) for k in ('motion', 'mic')}))
