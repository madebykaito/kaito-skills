"""make.py: render loop.html frame by frame, synthesize the sound, encode every cut.

PY make.py [--folder .] [--frames-only | --encode-only]

Reads loop.json (seconds, fps, sound cues, cover time). Writes:
  frames/f_000.png ... (seconds*fps frames; the frame at t = seconds is NOT rendered, it equals frame 0)
  check/t_end.png, check/t0_again.png   (purity test: draw(seconds) and a second draw(0))
  loop.wav           silent at both ends, so the sound loops too
  out/loop.mp4       1080x1920, exactly <seconds> s (Shorts, Reels, TikTok)
  out/loop3.mp4      the frames and the WAV looped 3 times (for checking the joins)
  out/loop_x_7x8.mp4 1008x1152, 3 loops, under 10 MB (X's two-item tile)
  out/cover.jpg      the frame at cover_at
"""
import argparse, base64, json, os, re, subprocess, sys, wave
from pathlib import Path

import numpy as np
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 44100
HOME = Path(os.environ.get("PERFECT_LOOP_HOME", Path.home() / ".cache" / "perfect-loop"))


def cfg_of(folder):
    c = json.loads((folder / "loop.json").read_text(encoding="utf-8"))
    c.setdefault("seconds", 7.0); c.setdefault("fps", 30); c.setdefault("sounds", []); c.setdefault("cover_at", c["seconds"] / 2)
    return c


def launch(p):
    exe = ""
    bt = HOME / "browser.txt"
    if bt.exists():
        exe = bt.read_text(encoding="utf-8").strip()
    if not exe:                              # no browser.txt (e.g. PERFECT_LOOP_HOME differs from setup): look again
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from setup import find_browser
        exe = find_browser()
    if exe:
        return p.chromium.launch(headless=True, executable_path=exe)
    return p.chromium.launch(headless=True)


def render(folder, c):
    from playwright.sync_api import sync_playwright
    n = round(c["seconds"] * c["fps"])
    fr = folder / "frames"; fr.mkdir(exist_ok=True)
    for old in fr.glob("f_*.png"):
        old.unlink()
    ck = folder / "check"; ck.mkdir(exist_ok=True)
    grab = "t => { window.draw(t); return document.getElementById('c').toDataURL('image/png'); }"
    with sync_playwright() as p:
        b = launch(p)
        page = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto((folder / "loop.html").resolve().as_uri() + "?render=1")
        page.wait_for_function("typeof window.draw === 'function'")
        for k in range(n):
            png = page.evaluate(grab, k / c["fps"])
            (fr / f"f_{k:03d}.png").write_bytes(base64.b64decode(png.split(",", 1)[1]))
            if k % 60 == 0:
                print(f"frame {k}/{n}", flush=True)
        (ck / "t_end.png").write_bytes(base64.b64decode(page.evaluate(grab, float(c["seconds"])).split(",", 1)[1]))
        (ck / "t0_again.png").write_bytes(base64.b64decode(page.evaluate(grab, 0.0).split(",", 1)[1]))
        b.close()
    if errs:
        sys.exit("PAGE ERRORS: " + " | ".join(errs[:5]))
    print(f"rendered {n} frames")


def lowpass(x, a):
    y = np.zeros_like(x)
    for i in range(1, len(x)):
        y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    return y


def synth(c):
    secs = c["seconds"]
    n = int(round(SR * secs))
    t = np.arange(n) / SR
    out = np.zeros(n)
    rng = np.random.default_rng(7)
    for s in c["sounds"]:
        k = s.get("kind")
        if k == "pop":                      # pitch-dropping sine + a breath of noise
            t0 = s["at"]; m = (t >= t0) & (t < t0 + 0.35); u = t[m] - t0
            f = 180 + 620 * np.exp(-u / 0.035)
            env = (1 - np.exp(-u / 0.003)) * np.exp(-u / 0.06)
            out[m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * env * 0.55
            out[m] += lowpass(rng.standard_normal(m.sum()), 0.12) * np.exp(-u / 0.03) * 0.5
        elif k == "tick":                   # short bright click
            t0 = s["at"]; m = (t >= t0) & (t < t0 + 0.08); u = t[m] - t0
            out[m] += np.sin(2 * np.pi * 1800 * u) * np.exp(-u / 0.012) * 0.35
        elif k == "whoosh":                 # band-passed noise that swells and fades
            w0, w1 = s["from"], s["to"]; m = (t >= w0) & (t < w1); u = (t[m] - w0) / (w1 - w0)
            nz = rng.standard_normal(m.sum())
            band = lowpass(nz, 0.25) - lowpass(nz, 0.03)
            out[m] += band / (np.abs(band).max() + 1e-9) * np.sin(np.pi * u) ** 2 * 0.32
    edge, fade = int(0.2 * SR), int(0.15 * SR)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fade))
    out[:edge] = 0; out[-edge:] = 0          # silent at both ends: the sound loops with the picture
    out[edge:edge + fade] *= ramp            # and fades in and out of that silence, so nothing clicks
    out[-edge - fade:-edge] *= ramp[::-1]
    return (np.clip(out, -0.98, 0.98) * 32767).astype("<i2")


def write_wav(path, pcm):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


def ff(*args):
    r = subprocess.run([FFMPEG, "-hide_banner", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])


def encode(folder, c):
    out = folder / "out"; out.mkdir(exist_ok=True)
    fps, secs = c["fps"], c["seconds"]
    pcm = synth(c)
    write_wav(folder / "loop.wav", pcm)
    write_wav(folder / "loop3.wav", np.tile(pcm, 3))
    v = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]
    seq = str(folder / "frames" / "f_%03d.png")
    ff("-framerate", str(fps), "-i", seq, "-i", str(folder / "loop.wav"), "-map", "0:v", "-map", "1:a",
       *v, "-crf", "18", "-t", f"{secs:.3f}", str(out / "loop.mp4"))
    ff("-stream_loop", "2", "-framerate", str(fps), "-i", seq, "-i", str(folder / "loop3.wav"), "-map", "0:v", "-map", "1:a",
       *v, "-crf", "18", "-t", f"{3 * secs:.3f}", str(out / "loop3.mp4"))
    # X's two-item tile is 7:8: crop the middle 1080x1234 and scale to 1008x1152, keep it under 10 MB
    for crf in (20, 23, 26, 29):
        ff("-stream_loop", "2", "-framerate", str(fps), "-i", seq, "-i", str(folder / "loop3.wav"), "-map", "0:v", "-map", "1:a",
           "-vf", "crop=1080:1234:0:343,scale=1008:1152", *v, "-crf", str(crf), "-maxrate", "3500k", "-bufsize", "7000k",
           "-t", f"{3 * secs:.3f}", str(out / "loop_x_7x8.mp4"))
        if (out / "loop_x_7x8.mp4").stat().st_size < 9.5e6:
            break
    k = min(round(c["cover_at"] * fps), round(secs * fps) - 1)
    ff("-i", str(folder / "frames" / f"f_{k:03d}.png"), "-q:v", "3", str(out / "cover.jpg"))
    for f in ("loop.mp4", "loop3.mp4", "loop_x_7x8.mp4"):
        err = subprocess.run([FFMPEG, "-hide_banner", "-i", str(out / f)], capture_output=True, text=True).stderr
        d = re.search(r"Duration: (\S+),", err).group(1)
        print(f"{f}: {d}, {(out / f).stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=".")
    ap.add_argument("--frames-only", action="store_true")
    ap.add_argument("--encode-only", action="store_true")
    a = ap.parse_args()
    folder = Path(a.folder).resolve()
    c = cfg_of(folder)
    if not a.encode_only:
        render(folder, c)
    if not a.frames_only:
        encode(folder, c)
