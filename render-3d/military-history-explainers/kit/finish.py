"""finish.py: rendered frames + narration -> the finished Short (captions, name pills, whip cuts, sound, MP4).

    python kit/finish.py STORY                      -> STORY/final.mp4
    python kit/finish.py STORY --music bed.mp3      a music bed you are allowed to use, kept low under the voice
    python kit/finish.py STORY --no-captions        frames + sound only

Reads STORY/frames/f_00000.jpg..., STORY/timing.json (kit/voice.py), STORY/shots.json (kit/render.py),
STORY/voice.wav and, if present, STORY/plan.json:
  {"pills": [{"text": "Roland Garros · April 1915", "beat": "garros", "seconds": 3.2}],
   "cuts": {"default": "whip", "copy": "cut"},          # how each shot starts: whip (fast blurred slide) or cut
   "music_db": -21}                                      # music level under the voice
Captions: 1-3 words at a time at 62% height, heavy white type with a soft shadow; *key* words orange, +key+ words green.
"""
import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KIT = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
ORANGE = (247, 147, 30)
GREEN = (61, 220, 106)
WHITE = (255, 255, 255)


def env():
    p = os.path.join(KIT, "env.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def ffmpeg_exe():
    e = env().get("ffmpeg")
    if e and os.path.exists(e):
        return e
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def load_font(size, path=None):
    path = path or env().get("font")
    if path and os.path.exists(path):
        f = ImageFont.truetype(path, size)
        try:
            f.set_variation_by_name("ExtraBold")
        except Exception:
            try:
                f.set_variation_by_axes([800])
            except Exception:
                pass
        return f
    for cand in ("C:/Windows/Fonts/seguibl.ttf", "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(cand):
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()


# ------------------------------------------------------------------ captions
def chunk_words(words, max_words=3, max_chars=17):
    """group the timed words into short caption chunks: break after punctuation, keep key words short"""
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end_here = (
            nxt is None
            or re.search(r"[.,:;!?]$", w["w"])
            or len(cur) >= max_words
            or len(text) + 1 + len(nxt["w"]) > max_chars
            or nxt["beat"] != w["beat"]
            or (w.get("key") and len(cur) >= 2)
            or (nxt.get("key") and len(cur) >= 2)
        )
        if end_here:
            chunks.append(cur)
            cur = []
    out = []
    for k, c in enumerate(chunks):
        start = c[0]["start"]
        nxt_start = chunks[k + 1][0]["start"] if k + 1 < len(chunks) else c[-1]["end"] + 0.6
        end = min(nxt_start, c[-1]["end"] + 0.45)
        out.append({"words": c, "start": start, "end": max(end, start + 0.2)})
    return out


def caption_layer(chunk, font, age):
    """RGBA layer with one caption chunk; age (s) drives a short pop-in"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    words = [(re.sub(r"[*+]", "", w["w"]), w.get("key")) for w in chunk["words"]]
    space = font.getlength(" ")
    widths = [font.getlength(t) for t, _ in words]
    total = sum(widths) + space * (len(words) - 1)
    scale = 1.0
    if total > W * 0.86:
        scale = W * 0.86 / total
    pop = 0.86 + 0.14 * min(1.0, age / 0.09)
    s = scale * pop
    f = font if abs(s - 1.0) < 0.01 else font.font_variant(size=max(10, int(font.size * s)))
    if f is not font:
        try:
            f.set_variation_by_name("ExtraBold")
        except Exception:
            pass
        widths = [f.getlength(t) for t, _ in words]
        space = f.getlength(" ")
        total = sum(widths) + space * (len(words) - 1)
    x = (W - total) / 2
    y = int(H * 0.62)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    d = ImageDraw.Draw(layer)
    xx = x
    for (t, key), wdt in zip(words, widths):
        sd.text((xx + 3, y + 5), t, font=f, fill=(0, 0, 0, 170), anchor="ls")
        xx += wdt + space
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    xx = x
    for (t, key), wdt in zip(words, widths):
        fill = ORANGE if key == "orange" else GREEN if key == "green" else WHITE
        d.text((xx, y), t, font=f, fill=fill + (255,), anchor="ls", stroke_width=max(2, int(f.size * 0.035)), stroke_fill=(20, 20, 20, 150))
        xx += wdt + space
    return Image.alpha_composite(shadow, layer)


def pill_layer(text, font, alpha):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    tw = font.getlength(text)
    pad_x, ph = 30, int(font.size * 1.75)
    x0 = (W - tw) / 2 - pad_x
    y0 = int(H * 0.2)
    a = int(255 * alpha)
    d.rounded_rectangle((x0, y0, x0 + tw + 2 * pad_x, y0 + ph), radius=ph // 2, fill=(14, 14, 14, int(225 * alpha)), outline=(255, 255, 255, a), width=3)
    d.text((W / 2, y0 + ph / 2), text, font=font, fill=(255, 255, 255, a), anchor="mm")
    return layer


# ------------------------------------------------------------------ whips
def box_blur_x(arr, radius):
    if radius < 1:
        return arr
    r = int(radius)
    pad = np.pad(arr.astype(np.float32), ((0, 0), (r + 1, r), (0, 0)), mode="edge")
    c = np.cumsum(pad, axis=1)
    out = (c[:, 2 * r + 1:, :] - c[:, :-2 * r - 1, :]) / (2 * r + 1)
    return out[:, :arr.shape[1], :]


def whip(img, d, half):
    """d = frames from the cut (negative before, 0.. after). The outgoing shot slides left fast and blurs,
    the incoming slides in from the right and settles."""
    k = 1.0 - (abs(d + 0.5) - 0.5) / (half + 0.5)
    k = max(0.0, min(1.0, k))
    if k <= 0:
        return img
    arr = np.asarray(img)
    blur = box_blur_x(arr, k * k * W * 0.09)
    shift = int((k ** 1.5) * W * 0.22) * (-1 if d < 0 else 1)
    idx = np.clip(np.arange(W) - shift, 0, W - 1)   # slide without wrapping round
    blur = blur[:, idx, :]
    return Image.fromarray(np.clip(blur, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--music", help="a music file you have the rights to (optional)")
    ap.add_argument("--music-db", type=float, default=None)
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()
    story = os.path.abspath(a.story)
    T = json.load(open(os.path.join(story, "timing.json"), encoding="utf-8"))
    shots = json.load(open(os.path.join(story, "shots.json"), encoding="utf-8"))
    plan = {}
    if os.path.exists(os.path.join(story, "plan.json")):
        plan = json.load(open(os.path.join(story, "plan.json"), encoding="utf-8"))
    frames_dir = os.path.join(story, "frames")
    n = int(round(T["duration"] * FPS))
    missing = [f for f in range(n) if not os.path.exists(os.path.join(frames_dir, f"f_{f:05d}.jpg"))]
    if missing:
        sys.exit(f"{len(missing)} frames missing (first f_{missing[0]:05d}.jpg): run kit/render.py STORY first")
    beats = {b["id"]: b for b in T["beats"]}
    chunks = [] if a.no_captions else chunk_words(T["words"])
    cap_font = load_font(74)
    pill_font = load_font(40)
    pills = []
    for p in plan.get("pills", []):
        t0 = beats[p["beat"]]["start"] + float(p.get("delay", 0.25)) if "beat" in p else float(p["at"])
        pills.append((p["text"], t0, t0 + float(p.get("seconds", 3.0))))
    cuts_cfg = plan.get("cuts", {})
    default_cut = cuts_cfg.get("default", "whip")
    half = int(plan.get("whip_frames", 3))
    cut_frames = []
    for s in shots[1:]:
        kind = cuts_cfg.get(s["name"], default_cut)
        if kind == "whip":
            cut_frames.append(int(round(s["start"] * FPS)))
    out = a.out or os.path.join(story, "final.mp4")
    silent = out[:-4] + "_picture.mp4"
    ff = ffmpeg_exe()
    enc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent],
                           stdin=subprocess.PIPE)
    cache = {}
    for f in range(n):
        t = f / FPS
        img = Image.open(os.path.join(frames_dir, f"f_{f:05d}.jpg")).convert("RGB")
        if img.size != (W, H):
            img = img.resize((W, H), Image.LANCZOS)
        for c in cut_frames:
            d = f - c
            if -half <= d <= half:
                img = whip(img, d, half)
                break
        img = img.convert("RGBA")
        for ci, ch in enumerate(chunks):
            if ch["start"] <= t < ch["end"]:
                age = t - ch["start"]
                key = (ci, min(3, int(age * FPS)))
                if key not in cache:
                    cache.clear() if len(cache) > 40 else None
                    cache[key] = caption_layer(ch, cap_font, age)
                img = Image.alpha_composite(img, cache[key])
                break
        for (text, t0, t1) in pills:
            if t0 <= t < t1:
                al = min(1.0, (t - t0) / 0.15, (t1 - t) / 0.2)
                img = Image.alpha_composite(img, pill_layer(text, pill_font, max(0.0, al)))
        enc.stdin.write(img.convert("RGB").tobytes())
        if f % 300 == 0:
            print(f"  frame {f}/{n}", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg could not encode the picture")
    # sound: the voice (and an optional quiet music bed), loudness to -16 LUFS for phones
    voice = os.path.join(story, "voice.wav")
    music = a.music or plan.get("music")
    if music and not os.path.isabs(music):
        music = os.path.join(story, music)
    mdb = a.music_db if a.music_db is not None else float(plan.get("music_db", -21))
    dur = n / FPS
    if music and os.path.exists(music):
        fc = (f"[1:a]aresample=48000,apad[v];[2:a]aresample=48000,volume={mdb}dB,aloop=loop=-1:size=2e9,atrim=0:{dur:.3f},"
              f"afade=t=out:st={max(0, dur - 1.5):.3f}:d=1.5[m];[v][m]amix=inputs=2:duration=first:normalize=0,"
              f"atrim=0:{dur:.3f},loudnorm=I=-16:TP=-1.5:LRA=11[a]")
        cmd = [ff, "-y", "-loglevel", "error", "-i", silent, "-i", voice, "-i", music, "-filter_complex", fc]
    else:
        fc = f"[1:a]aresample=48000,apad,atrim=0:{dur:.3f},loudnorm=I=-16:TP=-1.5:LRA=11[a]"
        cmd = [ff, "-y", "-loglevel", "error", "-i", silent, "-i", voice, "-filter_complex", fc]
    cmd += ["-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out]
    if subprocess.run(cmd).returncode != 0:
        sys.exit("ffmpeg could not add the sound")
    os.remove(silent)
    print(f"FINISHED: {out} ({dur:.1f} s, {len(chunks)} captions, {len(pills)} pills, {len(cut_frames)} whips)")


if __name__ == "__main__":
    main()
