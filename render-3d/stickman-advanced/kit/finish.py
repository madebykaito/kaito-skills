"""finish.py STORY : story/frames/*.jpg + story/voice.wav (+ story/music.* if you add one) -> story/final.mp4

- Captions: 1 to 3 words at a time (never more than 14 letters), white heavy rounded font with a thick black outline,
  centred about 70% down the frame, on the spoken word, with a small pop as each chunk lands.
- Sound: the narration. If you put your own free music file in the story folder as music.mp3 / music.wav / music.m4a
  (for example from the YouTube Audio Library or Pixabay Music, both free), it is mixed in quietly under the voice
  (about 18 dB lower, faded out at the end). Nothing is generated in code.
- Loudness: -14 LUFS, true peak -1.5 dBFS. Video: H.264, 1080x1920, 30 fps, yuv420p.
- v2 dissolves: when story/edit.json lists dissolves and story/frames_h/ has their handle frames (kit/render.py --handles),
  the two moving shots are cross-faded over each dissolve before the captions go on. A missing handle frame falls back
  to a hard cut there (and says so).
- v2 grade (on by default, --no-grade to skip, --grade 0.6 to soften): a soft bloom on highlights, warm highlights and
  cool violet shadows, +10% saturation, a gentle S contrast and a 12% vignette, before the captions go on.
Options: --no-captions, --no-dissolves, --no-grade, --grade 1.0, --music-db -18, --out final.mp4,
--frames-dir NAME (v3c: read STORY/NAME and STORY/NAME_h instead of frames/ and frames_h/)"""
import glob, json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

KIT = os.path.dirname(os.path.abspath(__file__))
ENV = json.load(open(os.path.join(KIT, "env.json"), encoding="utf-8"))
FF = ENV["ffmpeg"]
argv = sys.argv[1:]
story = argv[0]
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
FPS = 30
W, H = 1080, 1920
CAP_Y = 0.695          # centre of the caption line, fraction of the height
CAP_PX = 84            # font size: capital letters about 3% of the frame height
STROKE = 8


def font(size):
    f = ENV.get("font") or ""
    try:
        ft = ImageFont.truetype(f, size)
        try:
            axes = ft.get_variation_axes()
            ft.set_variation_by_axes([min(a["maximum"], 900) if "eight" in str(a.get("name", "")).lower() or a.get("minimum", 0) >= 100 else a["default"] for a in axes])
        except Exception:
            pass
        return ft
    except Exception:
        for alt in (r"C:\Windows\Fonts\ariblk.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(alt): return ImageFont.truetype(alt, size)
        return ImageFont.load_default()


def chunks(words, max_chars=14, max_words=3):
    """group words into caption chunks; a chunk ends at punctuation, at max_words, or when it would pass max_chars"""
    out, cur = [], []
    for w in words:
        txt = w["text"]
        if cur and (len(" ".join(x["text"] for x in cur + [w])) > max_chars or len(cur) >= max_words):
            out.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.,!?;:]$", txt):
            out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, c in enumerate(out):
        s = c[0]["s"]
        e = out[i + 1][0]["s"] if i + 1 < len(out) else c[-1]["e"] + 0.35
        res.append({"text": " ".join(x["text"] for x in c), "s": s, "e": min(e, c[-1]["e"] + 0.6)})
    return res


def caption_words(timing):
    ws = []
    for line in timing["lines"]:
        texts = line["text"].split()
        for k, w in enumerate(line["words"]):
            t = texts[k] if k < len(texts) and len(texts) == len(line["words"]) else w["w"]
            t = t.strip("\"\u201c\u201d")
            ws.append({"text": t, "s": w["s"], "e": w["e"]})
    return ws


_cache = {}


def render_caption(text, scale):
    key = (text, round(scale, 2))
    if key in _cache: return _cache[key]
    ft = font(int(CAP_PX * scale))
    pad = 40
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), text, font=ft, stroke_width=int(STROKE * scale))
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    while tw > W * 0.86 and ft.size > 40:
        ft = font(ft.size - 4); bb = tmp.textbbox((0, 0), text, font=ft, stroke_width=int(STROKE * scale)); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # a soft drop shadow, then the outlined white word
    d.text((pad - bb[0] + 3, pad - bb[1] + 5), text, font=ft, fill=(0, 0, 0, 110), stroke_width=int(STROKE * scale), stroke_fill=(0, 0, 0, 110))
    d.text((pad - bb[0], pad - bb[1]), text, font=ft, fill=(255, 255, 255, 255), stroke_width=int(STROKE * scale), stroke_fill=(10, 10, 12, 255))
    _cache[key] = im
    return im


def grade(im, k=1.0):
    """the v2 finish grade (what the top channels do in the compositor): soft bloom on highlights, warm highlights and cool violet
    shadows, +10% saturation, a gentle S contrast and a 12% vignette. k scales all of it (0 = off)."""
    a = np.asarray(im, dtype=np.float32) / 255.0
    h, w, _ = a.shape
    L = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    lum = a @ L
    hi = np.clip((lum - 0.72) / 0.28, 0, 1)[..., None] * a
    small = Image.fromarray((hi * 255).astype(np.uint8)).resize((w // 6, h // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9))
    bloom = np.asarray(small.resize((w, h), Image.BILINEAR), dtype=np.float32) / 255.0
    a = a + 0.22 * k * bloom * (1 - a)
    l3 = lum[..., None]
    sh = np.clip(1 - l3 / 0.45, 0, 1); hl = np.clip((l3 - 0.55) / 0.45, 0, 1)
    a = a + k * (sh * np.array([0.010, -0.004, 0.030], dtype=np.float32) + hl * np.array([0.028, 0.010, -0.022], dtype=np.float32))
    l2 = (a @ L)[..., None]
    a = np.clip(l2 + (a - l2) * (1 + 0.10 * k), 0, 1)
    a = a + 0.22 * k * (a * a * (3 - 2 * a) - a)
    a = a * _vignette(h, w, k)[..., None]
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))


_VIG = {}


def _vignette(h, w, k):
    if (h, w, k) not in _VIG:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx - w / 2) / (w / 2)) ** 2 * 0.6 + ((yy - h / 2) / (h / 2)) ** 2 * 0.4
        _VIG[(h, w, k)] = 1 - 0.12 * k * np.clip(r2, 0, 1.4)
    return _VIG[(h, w, k)]


def dissolve_plan(story):
    """frame number -> (handle frame path, its weight). Over a dissolve of n frames around edit frame E the incoming shot's
    weight rises (k + 0.5) / n: before E the main frame is the outgoing shot and the handle the incoming one, from E on
    the main frame is the incoming shot and the handle the outgoing one."""
    ep = os.path.join(story, "edit.json"); hd = os.path.join(story, opt("--frames-dir", "frames") + "_h")       # v3c: --frames-dir NAME reads STORY/NAME and STORY/NAME_h
    if not os.path.exists(ep): return {}
    edits = json.load(open(ep, encoding="utf-8")).get("edits", [])
    plan, missing = {}, 0
    for e in edits:
        if e.get("kind") != "dissolve": continue
        n = e["frames"]; E = e["edit"]; pre = n // 2
        rows = {}
        for k in range(n):
            f = E - pre + k
            hp = os.path.join(hd, f"{f:04d}.jpg")
            if not os.path.exists(hp): rows = None; break
            w_in = (k + 0.5) / n
            rows[f] = (hp, w_in if f < E else 1 - w_in)
        if rows is None:
            missing += 1; continue
        plan.update(rows)
    nd = sum(1 for e in edits if e.get("kind") == "dissolve")
    print(f"dissolves: {nd - missing} of {nd} cross-faded" + (f" ({missing} without handle frames: hard cuts there)" if missing else ""))
    return plan


def main():
    timing = json.load(open(os.path.join(story, "timing.json"), encoding="utf-8"))
    frames = sorted(glob.glob(os.path.join(story, opt("--frames-dir", "frames"), "*.jpg")))
    if not frames: sys.exit("no frames in story/frames: render first")
    n = len(frames)
    caps = [] if "--no-captions" in argv else chunks(caption_words(timing))
    json.dump(caps, open(os.path.join(story, "captions.json"), "w", encoding="utf-8"), indent=0)
    out = os.path.join(story, opt("--out", "final.mp4"))
    music = next(iter(sorted(glob.glob(os.path.join(story, "music.*")))), None)
    mdb = float(opt("--music-db", "-18"))
    dur = n / FPS
    cmd = [FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", os.path.join(story, "voice.wav")]
    # the Kokoro voice peaks near 0 dBTP at about -20 LUFS, so a one-pass loudnorm stops short of -14 at its peak ceiling:
    # a peak limiter, a measuring pass, then a linear second pass that lands on -14
    def chain(v, m, tail):
        lim = "alimiter=limit=0.3:attack=2:release=50:level=disabled"
        if music:
            return (f"[{m}:a]volume={mdb}dB,afade=t=out:st={max(0, dur - 1.5):.2f}:d=1.5,atrim=0:{dur:.3f}[m];"
                    f"[{v}:a][m]amix=inputs=2:duration=first:normalize=0,{lim},{tail}")
        return f"[{v}:a]{lim},{tail}"
    ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
    mcmd = [FF, "-hide_banner", "-nostats", "-i", os.path.join(story, "voice.wav")] + (["-stream_loop", "-1", "-i", music] if music else [])
    mcmd += ["-filter_complex", chain(0, 1, ln + ":print_format=json"), "-t", f"{dur:.3f}", "-f", "null", "-"]
    err = subprocess.run(mcmd, capture_output=True, text=True).stderr
    try:
        js = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
        ln += (f":measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
               f":measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    except Exception as e:
        print("loudness measuring pass failed, one-pass loudnorm:", e)
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
    af = chain(1, 2, ln + ",aresample=48000[a]")
    cmd += ["-filter_complex", af, "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", "-movflags", "+faststart", out]
    blend = dissolve_plan(story) if "--no-dissolves" not in argv else {}
    gk = 0.0 if "--no-grade" in argv else float(opt("--grade", 1.0))
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    ci = 0
    for i, fp in enumerate(frames):
        t = i / FPS
        im = Image.open(fp).convert("RGB")
        if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
        fnum = int(os.path.splitext(os.path.basename(fp))[0])
        if fnum in blend:
            other, w_other = blend[fnum]
            ob = Image.open(other).convert("RGB")
            if ob.size != (W, H): ob = ob.resize((W, H), Image.LANCZOS)
            a = np.asarray(im, dtype=np.float32); b = np.asarray(ob, dtype=np.float32)
            im = Image.fromarray(np.clip(a * (1 - w_other) + b * w_other + 0.5, 0, 255).astype(np.uint8))
        if gk > 0: im = grade(im, gk)
        while ci < len(caps) and t >= caps[ci]["e"]: ci += 1
        if ci < len(caps) and caps[ci]["s"] <= t < caps[ci]["e"]:
            age = t - caps[ci]["s"]
            scale = 1.0 + 0.14 * max(0.0, 1 - age / 0.1)
            c = render_caption(caps[ci]["text"], scale)
            im.paste(c, (int(W / 2 - c.width / 2), int(H * CAP_Y - c.height / 2)), c)
        p.stdin.write(im.tobytes())
        if i % 300 == 0: print(f"frame {i}/{n}", flush=True)
    p.stdin.close(); p.wait()
    if p.returncode != 0: sys.exit("ffmpeg failed")
    print(f"FINISH DONE: {out} ({dur:.2f} s, {len(caps)} caption chunks{', music: ' + os.path.basename(music) if music else ', voice only'})")


main()
