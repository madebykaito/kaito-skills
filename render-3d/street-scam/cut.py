#!/usr/bin/env python3
"""cut.py: the editor for 3D street-scam explainer shorts (from the pov-story kit).

  python3 cut.py build edit.json [--preview] [--out final.mp4]   assemble the short
  python3 cut.py sync edit.json words.json                       time each shot to its line of narration
  python3 cut.py words script.txt --seconds 60 --out words.json  even word timings when there's no voice yet
  python3 cut.py sfx engine|siren|whoosh|hit|heartbeat|riser --seconds 4 --out x.wav
  python3 cut.py music drive|tense|emotional --seconds 70 --out bed.wav
  python3 cut.py sheet video.mp4 --every 1.0                     contact sheet to check the cut

Needs ffmpeg + ffprobe (ffmpeg built with libass; a Homebrew ffmpeg may lack it: set FFMPEG=/path or pip install imageio-ffmpeg), numpy, scipy. Fonts come from assets/fonts.
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "assets", "fonts")
SR = 48000


def _find_ffmpeg():
    """ffmpeg with the libass `subtitles` filter: $FFMPEG, then ffmpeg on PATH, then the one imageio-ffmpeg ships."""
    def has_subs(p):
        try:
            return b" subtitles " in subprocess.run([p, "-hide_banner", "-filters"], capture_output=True).stdout
        except OSError:
            return False
    exe = os.environ.get("FFMPEG") or "ffmpeg"
    if has_subs(exe):
        return exe
    try:
        import imageio_ffmpeg
        alt = imageio_ffmpeg.get_ffmpeg_exe()
        if has_subs(alt):
            return alt
    except Exception:
        pass
    return exe


FFMPEG = _find_ffmpeg()


def run(cmd, quiet=True):
    r = subprocess.run(cmd, stdout=subprocess.PIPE if quiet else None, stderr=subprocess.PIPE if quiet else None, text=True)
    if r.returncode:
        sys.stderr.write((r.stderr or "")[-3000:])
        raise SystemExit(f"command failed: {' '.join(cmd[:6])} ...")
    return r


def probe_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def rel(base, p):
    if p is None or p.startswith("synth:") or os.path.isabs(p):
        return p
    return os.path.normpath(os.path.join(base, p))

# ───────────────────────── audio synth (free SFX + music) ─────────────────────────

def _lp(x, hz):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, hz, "lowpass", fs=SR, output="sos"), x)


def _bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def _norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1
    return (x / m * peak).astype(np.float32)


def sfx(kind, seconds=3.0, seed=1):
    rng = np.random.default_rng(seed)
    n = int(SR * seconds); t = np.arange(n) / SR
    if kind == "engine":  # sport bike at speed: firing pulse + gear whine + wind
        rpm = 9000 + 900 * np.sin(2 * np.pi * 0.11 * t) + 400 * np.sin(2 * np.pi * 0.37 * t)
        f = rpm / 60 * 2  # 4 cyl
        ph = 2 * np.pi * np.cumsum(f) / SR
        pulse = np.sign(np.sin(ph)) * 0.5 + np.sin(ph * 0.5) * 0.4 + np.sin(ph * 2) * 0.2
        pulse = _lp(pulse, 1800)
        wind = _bp(rng.standard_normal(n), 300, 3000) * 0.35
        whine = np.sin(ph * 3.02) * 0.05
        x = pulse * 0.6 + wind + whine
    elif kind == "siren":  # US wail, slight doppler-ish swell
        f = 900 + 450 * np.sin(2 * np.pi * t / 3.6 - np.pi / 2)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
        x = _lp(x, 5000) * (0.55 + 0.45 * np.clip(t / max(seconds * 0.6, 0.1), 0, 1))
    elif kind == "whoosh":
        noise = rng.standard_normal(n)
        env = np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** 2
        lo = _bp(noise, 200, 900); hi = _bp(noise, 900, 5000)
        mix = np.clip(t / seconds, 0, 1)
        x = (lo * (1 - mix) + hi * mix) * env
    elif kind == "hit":  # cinematic low impact
        x = np.sin(2 * np.pi * (55 * t - 20 * t * t)) * np.exp(-t * 4.5)
        x += _lp(rng.standard_normal(n), 900) * np.exp(-t * 14) * 0.6
        x += np.sin(2 * np.pi * 110 * t) * np.exp(-t * 9) * 0.3
    elif kind == "heartbeat":
        x = np.zeros(n)
        for b in np.arange(0, seconds, 0.85):
            for d, a in ((0, 1.0), (0.22, 0.7)):
                s0 = int((b + d) * SR)
                tt = np.arange(min(int(0.25 * SR), n - s0)) / SR
                if len(tt) > 0:
                    x[s0:s0 + len(tt)] += a * np.sin(2 * np.pi * 48 * tt) * np.exp(-tt * 18)
        x = _lp(x, 300)
    elif kind == "riser":
        f = 200 * (4 ** (t / seconds))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(ph) * 0.4 + _bp(rng.standard_normal(n), 500, 6000) * 0.5) * (t / seconds) ** 2
    else:
        raise SystemExit("unknown sfx " + kind)
    fade = min(n, int(0.03 * SR))
    x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    return _norm(x)


def music(mood="drive", seconds=60.0, bpm=None):
    """Simple royalty-free underscore: drive (pulsing, tense chase), tense (dark pulse), emotional (soft piano + pad)."""
    n = int(SR * seconds); t = np.arange(n) / SR
    x = np.zeros(n)
    prog = {"drive": [57, 53, 60, 55], "tense": [52, 52, 53, 50], "emotional": [60, 55, 57, 53]}[mood]
    bpm = bpm or {"drive": 124, "tense": 96, "emotional": 72}[mood]
    beat = 60 / bpm; bar = beat * 4
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    for i, root in enumerate([prog[k % len(prog)] for k in range(int(seconds / bar) + 2)]):
        b0 = i * bar
        s0, s1 = int(b0 * SR), min(n, int((b0 + bar) * SR))
        if s0 >= n:
            break
        tt = t[s0:s1] - b0
        chord = [root, root + (3 if mood != "emotional" else 4), root + 7]
        pad = sum(np.sin(2 * np.pi * hz(m) * tt) + 0.5 * np.sin(2 * np.pi * hz(m) * 2.003 * tt) for m in chord)
        pad *= (1 - np.exp(-tt * 3)) * (0.25 if mood != "emotional" else 0.35)
        x[s0:s1] += pad
        if mood in ("drive", "tense"):
            step = beat / 2
            for k in range(8):
                p0 = int((b0 + k * step) * SR); p1 = min(n, p0 + int(step * SR))
                if p0 >= n:
                    break
                ttt = t[p0:p1] - (b0 + k * step)
                bass = np.sign(np.sin(2 * np.pi * hz(root - 24) * ttt)) * np.exp(-ttt * 9)
                x[p0:p1] += _lp(bass, 600) * 0.5
            if mood == "drive":
                for k in range(4):  # kick on the beat
                    p0 = int((b0 + k * beat) * SR); p1 = min(n, p0 + int(0.3 * SR))
                    if p0 >= n:
                        break
                    ttt = t[p0:p1] - (b0 + k * beat)
                    x[p0:p1] += np.sin(2 * np.pi * (50 + 80 * np.exp(-ttt * 30)) * ttt) * np.exp(-ttt * 10) * 0.9
        else:  # soft piano arpeggio
            for k, m in enumerate([chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[1] + 12]):
                p0 = int((b0 + k * beat) * SR); p1 = min(n, p0 + int(beat * 2 * SR))
                if p0 >= n:
                    break
                ttt = t[p0:p1] - (b0 + k * beat)
                x[p0:p1] += (np.sin(2 * np.pi * hz(m) * ttt) + 0.3 * np.sin(4 * np.pi * hz(m) * ttt)) * np.exp(-ttt * 2.5) * 0.35
    x = _lp(x, 7000)
    fade = int(min(2.0, seconds / 4) * SR)
    x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    return _norm(x, 0.8)


def write_wav(path, x):
    import wave
    st = np.repeat((np.clip(x, -1, 1) * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
    return path

# ───────────────────────── captions ─────────────────────────

def load_words(path):
    data = json.load(open(path))
    out = []
    for w in data:
        word = (w.get("w") or w.get("word") or "").strip()
        if word:
            out.append({"w": word, "s": float(w.get("s", w.get("start", 0))), "e": float(w.get("e", w.get("end", 0)))})
    return out


def even_words(text, seconds, start=0.3):
    """Fake word timings spread by syllable count (for silent cuts or drafts before the voice exists)."""
    words = text.split()
    syl = [max(1, len(re.findall(r"[aeiouy]+", w.lower()))) + (0.6 if re.search(r"[.,!?;:]$", w) else 0) for w in words]
    unit = (seconds - start - 0.3) / sum(syl)
    t = start; out = []
    for w, s in zip(words, syl):
        d = s * unit
        out.append({"w": w, "s": round(t, 3), "e": round(t + d * 0.92, 3)})
        t += d
    return out


def chunks(words, max_words=2, max_chars=14):
    out, cur = [], []
    for w in words:
        text = " ".join(x["w"] for x in cur + [w])
        if cur and (len(cur) >= max_words or len(text) > max_chars):
            out.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.,!?;:\"”]$", w["w"]):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def ass_time(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass_color(hexs, alpha=0):
    h = hexs.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def write_ass(words, path, W, H, cfg):
    size = int(cfg.get("size", 86) * W / 1080)
    y = int(H * cfg.get("y", 0.73))
    font = cfg.get("font", "Inter Medium")
    hl = [h.lower() for h in cfg.get("highlight", [])]
    hlc = ass_color(cfg.get("highlight_color", "#ffd21f"))
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
             "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
             f"Style: Cap,{font},{size},{ass_color(cfg.get('color', '#ffffff'))},&H000000FF,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,{cfg.get("outline", max(3, size // 12))},{cfg.get("shadow", max(2, size // 22))},5,40,40,0,1",
             "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    cs = chunks(words, cfg.get("max_words", 2), cfg.get("max_chars", 14))
    case = cfg.get("case", "as_is")
    for i, c in enumerate(cs):
        s = c[0]["s"]
        e = cs[i + 1][0]["s"] if i + 1 < len(cs) else c[-1]["e"] + 0.4
        e = min(e, c[-1]["e"] + 0.8)
        parts = []
        for w in c:
            tx = w["w"]
            tx = tx.upper() if case == "upper" else tx.lower() if case == "lower" else tx
            key = re.sub(r"[^\w']", "", w["w"]).lower()
            parts.append(("{\\c" + hlc + "}" + tx + "{\\c" + ass_color(cfg.get("color", "#ffffff")) + "}") if key in hl else tx)
        pop = "{\\fscx118\\fscy118\\t(0,90,\\fscx100\\fscy100)}" if cfg.get("pop", True) else ""
        lines.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{{\\pos({W // 2},{y})}}{pop}{' '.join(parts)}")
    open(path, "w").write("\n".join(lines) + "\n")
    return path

# ───────────────────────── build ─────────────────────────

def norm_shot(sh, base, W, H, fps, out, preview):
    src = rel(base, sh["src"])
    trim = sh.get("trim", 0.0)
    speed = sh.get("speed", 1.0)
    dur = sh.get("dur")
    inp = []
    if "%" in src or "*" in src:  # image sequence
        sfps = sh.get("fps", 24)
        if "*" in src:
            inp = ["-framerate", str(sfps), "-pattern_type", "glob", "-i", src]
        else:
            inp = ["-framerate", str(sfps), "-start_number", str(sh.get("start", 1)), "-i", src]
    elif src.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        inp = ["-loop", "1", "-framerate", str(fps), "-i", src]
        dur = dur or 2.0
    else:
        inp = ["-i", src]
    vf = [f"setpts=(PTS-STARTPTS)/{speed}"]
    if trim:
        vf.insert(0, f"trim=start={trim}")
    if sh.get("zoom"):  # slow push on a still or clip: zoom from 1 to 1+zoom
        z = sh["zoom"]
        vf.append(f"scale={W}*{1 + z}:-2,crop={W}:ih:(iw-{W})/2:0")
    vf += [f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos", f"crop={W}:{H}", f"fps={fps}", "setsar=1"]
    if sh.get("reverse"):
        vf.append("reverse")
    cmd = [FFMPEG, "-v", "error", "-y"] + inp
    if dur:
        cmd += ["-t", str(dur / speed + trim + 0.5)]
    cmd += ["-vf", ",".join(vf)]
    if dur:
        cmd += ["-t", str(dur)]
    cmd += ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16" if not preview else "24", "-pix_fmt", "yuv420p", out]
    run(cmd)
    return probe_dur(out)


def build(edit_path, preview=False, out=None):
    E = json.load(open(edit_path))
    base = os.path.dirname(os.path.abspath(edit_path))
    W, H = E.get("frame", [1080, 1920])
    if preview:
        W, H = W // 2, H // 2
    fps = E.get("fps", 30)
    tmp = tempfile.mkdtemp(prefix="cut_")
    parts, t, cuts = [], 0.0, []
    for i, sh in enumerate(E["shots"]):
        p = os.path.join(tmp, f"s{i:03d}.mp4")
        d = norm_shot(sh, base, W, H, fps, p, preview)
        parts.append(p); cuts.append(t); t += d
    total = t
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    joined = os.path.join(tmp, "joined.mp4")
    run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    # ── audio ──
    audio_in, filters, labels = [], [], []
    idx = 1
    vo = rel(base, E.get("vo"))
    if vo:
        audio_in += ["-i", vo]; filters.append(f"[{idx}:a]aresample={SR},volume={E.get('vo_volume', 1.0)},asplit=2[vo][vokey]"); labels.append("[vo]"); idx += 1
    mus = E.get("music")
    if mus:
        if mus.startswith("synth:"):
            mp = write_wav(os.path.join(tmp, "music.wav"), music(mus.split(":")[1], total + 1))
        else:
            mp = rel(base, mus)
        audio_in += ["-stream_loop", "-1", "-i", mp]
        mv = E.get("music_volume", 0.22)
        filters.append(f"[{idx}:a]aresample={SR},volume={mv},atrim=0:{total}[mraw]")
        if vo:
            filters.append("[mraw][vokey]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[mus]")
        else:
            filters.append("[mraw]anull[mus]")
        labels.append("[mus]"); idx += 1
    elif vo:
        filters.append("[vokey]anullsink")
    sfx_list = list(E.get("sfx", []))
    if E.get("whoosh_on_cuts"):
        for c in cuts[1:]:
            sfx_list.append({"src": "synth:whoosh", "at": max(0, c - 0.25), "dur": 0.5, "vol": E.get("whoosh_on_cuts")})
    for k, fx in enumerate(sfx_list):
        src = fx["src"]
        if src.startswith("synth:"):
            src = write_wav(os.path.join(tmp, f"fx{k}.wav"), sfx(src.split(":")[1], fx.get("dur", 2.0), seed=k + 1))
        else:
            src = rel(base, src)
        audio_in += ["-i", src]
        ms = int(fx.get("at", 0) * 1000)
        fade = fx.get("fade", 0.15)
        d = fx.get("dur")
        trimf = f",atrim=0:{d},afade=t=out:st={max(0, d - fade)}:d={fade}" if d else ""
        filters.append(f"[{idx}:a]aresample={SR}{trimf},volume={fx.get('vol', 0.5)},adelay={ms}|{ms}[fx{k}]")
        labels.append(f"[fx{k}]"); idx += 1
    # ── captions ──
    ass = None
    cap = E.get("captions", {})
    words = None
    if E.get("words"):
        words = load_words(rel(base, E["words"]))
    elif E.get("script"):
        words = even_words(E["script"], total)
    if words and cap.get("enabled", True):
        cfg = dict(cap)
        ass = write_ass(words, os.path.join(tmp, "caps.ass"), W, H, cfg)
    # ── video finishing ──
    g = E.get("grade", {})
    vf = [f"eq=contrast={g.get('contrast', 1.04)}:saturation={g.get('saturation', 1.12)}:gamma={g.get('gamma', 1.0)}"]
    if g.get("sharpen", 0.5):
        vf.append(f"unsharp=5:5:{g.get('sharpen', 0.5)}:5:5:0")
    if g.get("vignette", 0.2):
        vf.append(f"vignette=angle={0.35 + g.get('vignette', 0.2)}")
    if g.get("grain"):
        vf.append(f"noise=alls={int(g['grain'] * 12)}:allf=t")
    if ass:
        vf.append(f"subtitles='{ass}':fontsdir='{FONTS}'")
    out = out or os.path.join(base, "final_preview.mp4" if preview else "final.mp4")
    cmd = [FFMPEG, "-v", "error", "-y", "-i", joined] + audio_in
    fc = ";".join(filters)
    if labels:
        fc += (";" if fc else "") + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,alimiter=limit=0.95,loudnorm=I={E.get('lufs', -14)}:TP=-1.5:LRA=11[aout]"
        cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[aout]"]
    cmd += ["-vf", ",".join(vf), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20" if not preview else "26",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", f"{total:.3f}"]
    if labels:
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd.append(out)
    run(cmd)
    if labels:  # single-pass loudnorm drifts on short clips: measure and correct
        r = subprocess.run([FFMPEG, "-i", out, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
        if m:
            gain = E.get("lufs", -14) - float(m[-1])
            if abs(gain) > 0.7:
                fixed = out + ".tmp.mp4"
                run([FFMPEG, "-v", "error", "-y", "-i", out, "-c:v", "copy", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", fixed])
                os.replace(fixed, out)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{out}  {total:.1f}s  {W}x{H}  {len(E['shots'])} shots")
    return out


def sync(edit_path, words_path):
    """Each shot with a 'say' phrase starts when that phrase starts; its dur runs to the next 'say' shot.
    Shots without 'say' keep their dur and sit inside the previous shot's time."""
    E = json.load(open(edit_path)); words = load_words(words_path)
    toks = [re.sub(r"[^\w']", "", w["w"]).lower() for w in words]
    def find(phrase, after):
        p = [re.sub(r"[^\w']", "", x).lower() for x in phrase.split()][:4]
        for i in range(after, len(toks) - len(p) + 1):
            if toks[i:i + len(p)] == p:
                return i
        return None
    pos, starts = 0, []
    for i, sh in enumerate(E["shots"]):
        if sh.get("say"):
            k = find(sh["say"], pos)
            if k is None:
                print("not found in narration:", sh["say"]); continue
            starts.append((i, words[k]["s"])); pos = k + 1
    end = words[-1]["e"] + 0.6
    for j, (i, s) in enumerate(starts):
        nxt = starts[j + 1][1] if j + 1 < len(starts) else end
        span = nxt - (0 if j == 0 else s)
        if j == 0:
            span = nxt  # first shot covers from 0
        k = i + 1; extra = 0.0
        while k < len(E["shots"]) and not E["shots"][k].get("say"):
            extra += E["shots"][k].get("dur", 1.0); k += 1
        E["shots"][i]["dur"] = round(max(0.4, span - extra), 3)
    json.dump(E, open(edit_path, "w"), indent=2)
    print("synced", len(starts), "shots to the narration; total", round(end, 2), "s")


def sheet(video, every=1.0, out=None):
    out = out or os.path.splitext(video)[0] + "_sheet.jpg"
    d = probe_dur(video)
    n = max(1, int(d / every))
    cols = 8
    run([FFMPEG, "-v", "error", "-y", "-i", video, "-vf", f"fps=1/{every},scale=200:-2,tile={cols}x{math.ceil(n / cols)}", "-frames:v", "1", out])
    print(out)


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("edit"); b.add_argument("--preview", action="store_true"); b.add_argument("--out")
    s = sp.add_parser("sync"); s.add_argument("edit"); s.add_argument("words")
    w = sp.add_parser("words"); w.add_argument("script"); w.add_argument("--seconds", type=float, required=True); w.add_argument("--out", default="words.json")
    f = sp.add_parser("sfx"); f.add_argument("kind"); f.add_argument("--seconds", type=float, default=3); f.add_argument("--out", required=True)
    m = sp.add_parser("music"); m.add_argument("mood"); m.add_argument("--seconds", type=float, default=60); m.add_argument("--out", required=True)
    h = sp.add_parser("sheet"); h.add_argument("video"); h.add_argument("--every", type=float, default=1.0); h.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.edit, a.preview, a.out)
    elif a.cmd == "sync":
        sync(a.edit, a.words)
    elif a.cmd == "words":
        json.dump(even_words(open(a.script).read(), a.seconds), open(a.out, "w"), indent=1); print(a.out)
    elif a.cmd == "sfx":
        write_wav(a.out, sfx(a.kind, a.seconds)); print(a.out)
    elif a.cmd == "music":
        write_wav(a.out, music(a.mood, a.seconds)); print(a.out)
    elif a.cmd == "sheet":
        sheet(a.video, a.every, a.out)


if __name__ == "__main__":
    main()
