"""rate_prep.py: get an explainer reel ready for Claude to rate (the explainer reel rater).

    python rate_prep.py reel.mp4                             -> rate_reel/ next to the video
    python rate_prep.py reel.mp4 --face 130,1490,240,240     also cuts the presenter's mouth area (x,y,w,h in the video's pixels)
    python rate_prep.py reel.mp4 --out my_folder

It writes, into the output folder:
    first_frame.jpg   frame 0 at full size (what the feed shows before anyone taps)
    feed_thumb.jpg    frame 0 at phone-feed size (360 px wide)
    hook.jpg          the first 3 seconds, one frame every 0.5 s
    sheet_1.jpg ...   the whole reel, one frame every 0.5 s, 48 per sheet (sheet k, tile n = second 24(k-1) + 0.5n)
    ending.jpg        the last 4 seconds, one frame every 0.5 s
    lips_1.jpg, lips_2.jpg  (with --face) the mouth area at 10 frames a second for 2.4 s, twice; the words said are in metrics.md
    metrics.json / metrics.md   length, pace, cuts, still stretches, loudness, voice clarity, timed words
Then open Claude Code in that folder and paste RATER_PROMPT.md.

Free: needs numpy and ffmpeg (pip install numpy imageio-ffmpeg). The transcript needs faster-whisper
(pip install faster-whisper); without it those lines are left out."""
import json, os, re, shutil, subprocess, sys
import numpy as np


def ffmpeg():
    if os.environ.get("FFMPEG"): return os.environ["FFMPEG"]
    if shutil.which("ffmpeg"): return shutil.which("ffmpeg")
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found: pip install imageio-ffmpeg")


FF = ffmpeg()


def run(args, text=True):
    return subprocess.run([FF, "-hide_banner"] + args, capture_output=True, text=text)


def info(path):
    e = run(["-i", path]).stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    v = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", e)
    fps = re.search(r"([\d.]+) fps", e)
    return {"duration_s": round(int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)), 2),
            "width": int(v.group(1)), "height": int(v.group(2)), "fps": float(fps.group(1)) if fps else None,
            "has_audio": "Audio:" in e, "size_mb": round(os.path.getsize(path) / 1e6, 2)}


def tiles(path, out, start, every, count, width, cols, crop=None):
    rows = max(1, -(-count // cols))
    vf = (f"crop={crop}," if crop else "") + f"fps=1/{every},scale={width}:-2,tile={cols}x{rows}:padding=4:color=white"
    run(["-y", "-loglevel", "error", "-ss", f"{max(0, start):.2f}", "-t", f"{count * every:.2f}", "-i", path, "-vf", vf, "-frames:v", "1", out])


def motion(path):
    """mean frame-to-frame change at 10 fps on a small grey copy: cuts, motion, still stretches"""
    w, h = 54, 96
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-vf", f"fps=10,scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
    t = (np.arange(len(d)) + 1) / 10
    cuts = t[d > 14].tolist()
    merged = []
    for c in cuts:
        if not merged or c - merged[-1] > 0.25: merged.append(round(c, 1))
    still = d < 0.35
    runs, start = [], None
    for i, s in enumerate(np.append(still, False)):
        if s and start is None: start = i
        if not s and start is not None:
            if (i - start) / 10 >= 1.5: runs.append([round(start / 10, 1), round((i - start) / 10, 1)])
            start = None
    dur = len(f) / 10
    return {"cuts": len(merged), "cuts_per_10s": round(len(merged) / max(dur, 1) * 10, 2),
            "seconds_with_motion_pct": round(100 * float((d > 1.0).mean()), 1),
            "still_stretches_over_1.5s": runs, "longest_still_s": max([r[1] for r in runs], default=0.0)}


def audio(path):
    a = {}
    e = run(["-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    p = re.findall(r"Peak:\s+(-?[\d.inf]+) dBFS", e)
    a["loudness_lufs"] = float(i[-1]) if i else None
    a["true_peak_dbfs"] = float(p[-1]) if p and p[-1] not in ("-inf", "inf") else None
    e = run(["-i", path, "-af", "silencedetect=noise=-40dB:d=0.4", "-f", "null", "-"]).stderr
    a["silent_gaps_over_0.4s"] = len(re.findall(r"silence_start", e))
    return a


def transcript(path):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {"transcript": "not available (pip install faster-whisper to add it)"}
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    m = WhisperModel("base.en", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(x, language="en", word_timestamps=True, beam_size=1)
    segs = list(segs)
    words = [w for s in segs for w in s.words]
    if not words:
        return {"transcript": "", "words": 0, "speech_note": "no speech found: the reel has no voice"}
    dur = len(x) / 16000
    return {"transcript": "".join(w.word for w in words).strip(), "words": len(words),
            "words_per_minute": round(len(words) / (words[-1].end - words[0].start) * 60),
            "first_word_s": round(words[0].start, 2), "spoken_in_first_3s": "".join(w.word for w in words if w.start < 3.0).strip(),
            "last_4s_spoken": "".join(w.word for w in words if w.start > dur - 4).strip(),
            "seconds_after_voice": round(dur - words[-1].end, 2),
            "clarity_mean_word_prob": round(float(np.mean([w.probability for w in words])), 3),
            "_words": [(w.word.strip(), round(w.start, 2), round(w.end, 2)) for w in words],
            "_timed": [f"[{s.start:5.1f} s] {s.text.strip()}" for s in segs]}


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    src = os.path.abspath(a[0])
    out = a[a.index("--out") + 1] if "--out" in a else os.path.join(os.path.dirname(src), "rate_" + os.path.splitext(os.path.basename(src))[0])
    face = a[a.index("--face") + 1] if "--face" in a else None
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".jpg"): os.remove(os.path.join(out, f))
    m = {"file": os.path.basename(src)}
    m.update(info(src))
    dur = m["duration_s"]
    run(["-y", "-loglevel", "error", "-i", src, "-frames:v", "1", "-q:v", "2", os.path.join(out, "first_frame.jpg")])
    run(["-y", "-loglevel", "error", "-i", src, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "3", os.path.join(out, "feed_thumb.jpg")])
    tiles(src, os.path.join(out, "hook.jpg"), 0, 0.5, 6, 270, 6)
    k, s = 1, 0.0
    while s < dur:
        tiles(src, os.path.join(out, f"sheet_{k}.jpg"), s, 0.5, min(48, int((dur - s) / 0.5) + 1), 170, 8)
        s += 24; k += 1
    m["sheets"] = f"sheet_1.jpg to sheet_{k - 1}.jpg: sheet k, tile n (from 0, left to right, top to bottom) = second 24(k-1) + 0.5n"
    tiles(src, os.path.join(out, "ending.jpg"), dur - 4, 0.5, 8, 220, 8)
    m.update(motion(src))
    words = []
    if m["has_audio"]:
        m.update(audio(src))
        tr = transcript(src)
        words, timed = tr.pop("_words", []), tr.pop("_timed", [])
        m.update(tr)
    else:
        m["speech_note"] = "the file has no audio track"; timed = []
    lips_txt = []
    if face:
        x, y, w, h = [int(v) for v in face.split(",")]
        for n, t0 in enumerate([dur * 0.18, dur * 0.55], 1):
            tiles(src, os.path.join(out, f"lips_{n}.jpg"), t0, 0.1, 24, 200, 8, crop=f"{w}:{h}:{x}:{y}")
            said = [f"{wd} {st:.2f}" for wd, st, en in words if t0 <= st < t0 + 2.4]
            lips_txt.append(f"- lips_{n}.jpg: {t0:.1f} to {t0 + 2.4:.1f} s, tile n = {t0:.1f} s + 0.1n. Words starting in it: " + (", ".join(said) or "none"))
    json.dump(m, open(os.path.join(out, "metrics.json"), "w", encoding="utf-8"), indent=1)
    lines = [f"# metrics: {m['file']}", ""] + [f"- **{k}**: {v}" for k, v in m.items() if k != "file"]
    if lips_txt: lines += ["", "## lip-sync strips"] + lips_txt
    if timed: lines += ["", "## transcript, timed (faster-whisper; small mishearings are possible)", ""] + timed
    if words: lines += ["", "## every word with its start time (s)", "", " ".join(f"{wd}@{st:.1f}" for wd, st, en in words)]
    open(os.path.join(out, "metrics.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"ready: {out}\nnow ask Claude Code to rate it with RATER_PROMPT.md")


if __name__ == "__main__":
    main()
