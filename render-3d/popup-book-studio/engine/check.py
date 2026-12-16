"""check.py: the checks a film must pass before it is called done. Writes check/report.md, one PASS or FAIL per line,
and the sheets to look at. Exit code 1 if anything fails.

Frames (both cuts): every frame is on disk and opens; no black or blank frame; no frozen frame (two frames in a row
the same); no one-frame flicker (a frame that differs from both its neighbours while they agree with each other):
over the whole picture in the whole film, and in each of 48 tiles while the camera drifts over a standing spread
(during page turns real motion is too fast to tell a small fault from it: those you check by eye on the sheets);
the book really opens in the first second.
Files: size, frame rate, frame count, length, pixel format and colour tags of both mp4 files; the X cut under 10 MB;
frames decoded from the files against the rendered PNGs (no colour or brightness shift).
Sound: length, loudness (-14 LUFS), true peak, clipping, silence, a paper swish inside every page turn, a pop on every
landmark, and the loudness read back from both mp4 files.
Nobody has listened: say so when you hand the film over.

  python engine/check.py            everything
  python engine/check.py frames     only the frame checks (after a render, before the encode)
"""
import os
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

from common import ROOT, SIZES, FPS, book, slug, timeline, ffmpeg, frame_path, n_frames

# Thresholds, set from the tested 7 Wonders render (clean) and from faults put into it on purpose (reference/gotchas.md has the numbers).
# The flicker measure for a frame k: step = the smaller of |k - (k-1)| and |(k+1) - k|, skip = |(k+1) - (k-1)|, in grey levels at quarter size.
# In real motion the neighbours differ at least as much as one step (skip >= step). In a one-frame fault they agree and the step is big.
BLACK_MEAN = 18.0        # mean grey level under this = a black frame (the darkest real frame of the test film is over 60)
BLANK_STD = 6.0          # spread of grey levels under this = a blank, one-colour frame
FROZEN = 0.02            # mean difference to the frame before under this = a frozen frame (the camera never stands still)
FLICK_FRAME = (4.0, 1.4)  # whole picture, whole film: step - skip over 4 AND step / skip over 1.4 (clean film: 2.0 and 1.07; a black frame: 114 and 6.6)
FLICK_TILE = 1.0         # one of 48 tiles, only while the camera drifts over a standing spread: step - skip over 1 (clean film: 0.12; a 60 px patch that pops for one frame: 2 to 26)
OPEN_DIFF = 6.0          # frame 0 against the frame at 1.0 s

rows = []
fails = 0


def line(ok, what, detail=""):
    global fails
    if not ok:
        fails += 1
    rows.append(("PASS" if ok else "FAIL", what, detail))
    print(("PASS " if ok else "FAIL ") + what + (": " + detail if detail else ""), flush=True)


def note(what, detail=""):
    rows.append(("NOTE", what, detail))
    print("NOTE " + what + (": " + detail if detail else ""), flush=True)


def small(fmt, k, div=4):
    im = Image.open(frame_path(fmt, k)).convert("L")
    return np.asarray(im.resize((im.width // div, im.height // div), Image.BOX), dtype=np.float32)


def calm_frames(tl, total):
    """frames of the hold: every layer stands, the tag is up and the camera only drifts. Nothing moves fast there, so a small local
    flicker can be told from motion. The camera's dive before the hold is left out on purpose: evenly spaced marks (a ruler, a row of
    windows) that move half their spacing per frame line up two frames apart and score like a fault."""
    calm = np.zeros(total, bool)
    for sp in tl["spreads"]:
        a, b = round(max(sp["tag"] + 0.5, sp["stay"][0] - 0.15) * FPS), round((sp["fold"] - 0.1) * FPS)
        calm[max(a, 0):min(b, total - 1) + 1] = True
    return calm


def strip(fmt, k, box=None):
    """the frame before, the frame and the frame after, side by side (cropped to a tile if given), for looking at a FAIL"""
    ims = [Image.open(frame_path(fmt, q)).convert("RGB") for q in (k - 1, k, k + 1)]
    if box:
        ims = [im.crop(box) for im in ims]
    w, h = ims[0].size
    sh = Image.new("RGB", (3 * w + 16, h + 8), (20, 20, 20))
    for i, im in enumerate(ims):
        sh.paste(im, (4 + i * (w + 4), 4))
    out = ROOT / "check" / f"flicker_{fmt}_f{k:05d}.png"
    out.parent.mkdir(exist_ok=True)
    sh.save(out)
    return out.name


def check_frames(fmt, total, tl):
    n = n_frames(fmt)
    miss = [k for k in range(total) if not frame_path(fmt, k).exists() or frame_path(fmt, k).stat().st_size < 1000]
    line(n == total and not miss, f"{fmt} frames on disk", f"{n} of {total}" + (f", missing {miss[:12]}" if miss else ""))
    if miss:
        return
    ty, tx = 8, 6
    calm = calm_frames(tl, total)
    black, blank, frozen, flick, tiles = [], [], [], [], []
    worst_frame, worst_tile = (-99.0, 0.0, -1), (-99.0, -1, 0, 0)
    try:
        f0 = small(fmt, 0)
        prev2 = f0
        prev1 = small(fmt, 1)
    except Exception as e:  # noqa: BLE001
        line(False, f"{fmt} frames open", str(e))
        return
    H, W = f0.shape
    sl = [(slice(j * H // ty, (j + 1) * H // ty), slice(i * W // tx, (i + 1) * W // tx), i, j) for j in range(ty) for i in range(tx)]
    for k, f in ((0, prev2), (1, prev1)):
        if f.mean() < BLACK_MEAN:
            black.append(k)
        elif f.std() < BLANK_STD:
            blank.append(k)
    if np.abs(prev1 - prev2).mean() < FROZEN:
        frozen.append(1)
    open_diff = None
    for k in range(2, total):
        try:
            cur = small(fmt, k)
        except Exception as e:  # noqa: BLE001
            line(False, f"{fmt} frames open", f"frame {k}: {e}")
            return
        if cur.mean() < BLACK_MEAN:
            black.append(k)
        elif cur.std() < BLANK_STD:
            blank.append(k)
        a, b, c = np.abs(prev1 - prev2), np.abs(cur - prev1), np.abs(cur - prev2)   # frame k-1 against its two neighbours
        if b.mean() < FROZEN:
            frozen.append(k)
        step, skip = min(a.mean(), b.mean()), c.mean()
        ex, ra = float(step - skip), float(step / (skip + 0.25))
        if ex > worst_frame[0]:
            worst_frame = (ex, ra, k - 1)
        if ex > FLICK_FRAME[0] and ra > FLICK_FRAME[1]:
            flick.append((k - 1, round(ex, 1), round(ra, 2)))
        if calm[k - 2] and calm[k - 1] and calm[k]:
            for ys, xs, i, j in sl:
                gt = float(min(a[ys, xs].mean(), b[ys, xs].mean()) - c[ys, xs].mean())
                if gt > worst_tile[0]:
                    worst_tile = (gt, k - 1, i, j)
                if gt > FLICK_TILE:
                    tiles.append((k - 1, i, j, round(gt, 1)))
        if k == FPS:
            open_diff = float(np.abs(cur - f0).mean())
        prev2, prev1 = prev1, cur
    line(not black, f"{fmt} no black frames", f"frames {black[:12]}" if black else f"{total} frames looked at")
    line(not blank, f"{fmt} no blank frames", f"frames {blank[:12]}" if blank else "")
    line(not frozen, f"{fmt} no frozen frames", f"frames {frozen[:12]} are the same as the frame before" if frozen else "")
    if flick:
        pics = [strip(fmt, k) for k, _, _ in flick[:4]]
        line(False, f"{fmt} no one-frame flicker, whole picture", f"(frame, step - skip, step / skip) {flick[:8]}; look at check/{pics[0]}")
    else:
        line(True, f"{fmt} no one-frame flicker, whole picture", f"largest step - skip {worst_frame[0]:.2f} (ratio {worst_frame[1]:.2f}) at frame {worst_frame[2]}; a fault needs over {FLICK_FRAME[0]} and a ratio over {FLICK_FRAME[1]}")
    if tiles:
        pics = [strip(fmt, k, (i * 4 * W // tx, j * 4 * H // ty, (i + 1) * 4 * W // tx, (j + 1) * 4 * H // ty)) for k, i, j, _ in tiles[:4]]
        line(False, f"{fmt} no one-frame flicker in a part of the picture (standing spreads)", f"(frame, tile x of 6, tile y of 8, size) {tiles[:8]}; look at check/{pics[0]}")
    else:
        line(True, f"{fmt} no one-frame flicker in a part of the picture (standing spreads)", f"{int(calm.sum())} frames, 48 tiles each: largest {worst_tile[0]:.2f} at frame {worst_tile[1]} (limit {FLICK_TILE})")
    if open_diff is not None:
        line(open_diff > OPEN_DIFF, f"{fmt} the book opens in the first second", f"frame 0 against frame {FPS}: {open_diff:.1f} grey levels (over {OPEN_DIFF})")


def sheets(fmt, tl):
    def run(*a):
        subprocess.run([sys.executable, str(ROOT / "engine" / "sheet.py"), *map(str, a)], cwd=str(ROOT), stdout=subprocess.DEVNULL)
    run("frames", fmt, 0.5)
    if fmt == "9x16":
        run("range", fmt, 0, 60, 2)
        t = tl["turns"][0]
        a = round((t["t"] - 0.9) * FPS)
        run("range", fmt, a, a + 87, 3)
        n = int(round(tl["total"] * FPS))
        run("range", fmt, n - 84, n - 1, 3)


# ---------------- files ----------------
def probe(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    return r.stderr


def count_frames(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"frame=\s*(\d+)", r.stderr)
    return int(m[-1]) if m else -1


def raw_frame(path, k, w, h):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", str(path), "-vf", f"select=eq(n\\,{k})", "-vframes", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True)
    y = np.frombuffer(r.stdout[:w * h], dtype=np.uint8).reshape(h, w)
    c = (w // 2) * (h // 2)
    u = np.frombuffer(r.stdout[w * h:w * h + c], dtype=np.uint8).reshape(h // 2, w // 2)
    v = np.frombuffer(r.stdout[w * h + c:w * h + 2 * c], dtype=np.uint8).reshape(h // 2, w // 2)
    Y = (y.astype(np.float32) - 16) / 219
    U = np.repeat(np.repeat((u.astype(np.float32) - 128) / 224, 2, 0), 2, 1)
    V = np.repeat(np.repeat((v.astype(np.float32) - 128) / 224, 2, 0), 2, 1)
    rgb = np.clip(np.stack([Y + 1.5748 * V, Y - 0.1873 * U - 0.4681 * V, Y + 1.8556 * U], 2) * 255, 0, 255)   # BT.709, TV range -> RGB
    return int(y.min()), int(y.max()), rgb


def check_file(fmt, path, total, limit=None):
    w, h = SIZES[fmt]
    name = path.name
    if not path.exists():
        line(False, f"{name} exists")
        return
    info = probe(path)
    size = path.stat().st_size
    v = next((l for l in info.splitlines() if "Video:" in l), "")
    au = next((l for l in info.splitlines() if "Audio:" in l), "")
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else -1
    line(f"{w}x{h}" in v and "h264" in v and "yuv420p" in v and re.search(r"\b30 fps", v) is not None, f"{name} is {w}x{h}, 30 fps, H.264 yuv420p", v.split("Video:")[-1].strip()[:110])
    line("tv" in v and "bt709" in v, f"{name} colour tags: TV range, bt709")
    nf = count_frames(path)
    line(nf == total and abs(dur - total / FPS) < 0.08, f"{name} length", f"{nf} frames, {dur:.2f} s (the film is {total} frames, {total / FPS:.2f} s)")
    line("aac" in au and "stereo" in au, f"{name} has stereo AAC sound", au.split("Audio:")[-1].strip()[:80])
    if limit:
        line(size < limit, f"{name} is under 10 MB", f"{size} bytes = {size / 1e6:.2f} MB")
    else:
        note(f"{name} size", f"{size} bytes = {size / 1e6:.2f} MB")
    ks = sorted({0, 15, total // 6, total // 3, total // 2, 2 * total // 3, total - 30, total - 1})
    diffs, shifts, lo, hi = [], [], 255, 0
    for k in ks:
        ymin, ymax, rgb = raw_frame(path, k, w, h)
        src = np.asarray(Image.open(frame_path(fmt, k)).convert("RGB"), dtype=np.float32)
        lo, hi = min(lo, ymin), max(hi, ymax)
        diffs.append(float(np.abs(rgb - src).mean()))
        shifts.append(float(rgb.mean() - src.mean()))
    line(max(diffs) < 7 and max(abs(s) for s in shifts) < 2.5, f"{name} decodes to the rendered frames", f"mean difference {np.mean(diffs):.2f} of 255 (worst {max(diffs):.2f}), brightness shift {max(shifts, key=abs):+.2f}, luma {lo}..{hi}")


# ---------------- sound ----------------
def k_weight(x, fs):
    n = len(x) + fs
    X = np.fft.rfft(x, n)
    z = np.exp(-1j * 2 * np.pi * np.fft.rfftfreq(n, 1 / fs) / fs)
    h1 = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z * z) / (1 - 1.69065929318241 * z + 0.73248077421585 * z * z)
    h2 = (1.0 - 2.0 * z + z * z) / (1 - 1.99004745483398 * z + 0.99007225036621 * z * z)
    return np.fft.irfft(X * h1 * h2, n)[:len(x)]


def lufs(st, fs):
    k = np.stack([k_weight(st[:, 0], fs), k_weight(st[:, 1], fs)], 1)
    blk, hop = int(0.4 * fs), int(0.1 * fs)
    z = np.array([(k[i:i + blk] ** 2).mean(0).sum() for i in range(0, len(k) - blk + 1, hop)])
    l = -0.691 + 10 * np.log10(z + 1e-12)
    z1 = z[l > -70]
    rel = -0.691 + 10 * np.log10(z1.mean()) - 10
    return -0.691 + 10 * np.log10(z[(l > -70) & (l > rel)].mean())


def true_peak_db(st):
    up = np.fft.irfft(np.fft.rfft(st, axis=0), 4 * len(st), axis=0) * 4
    return 20 * np.log10(np.abs(up).max() + 1e-12)


def check_sound(tl, wav):
    if not wav.exists():
        line(False, f"{wav.name} exists")
        return
    with wave.open(str(wav)) as w:
        fs = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2) / 32768.0
    L, tp = lufs(x, fs), true_peak_db(x)
    line(abs(len(x) / fs - tl["total"]) < 0.05, "sound length", f"{len(x) / fs:.3f} s (the film is {tl['total']:.3f} s)")
    line(abs(L + 14) < 0.5, "sound loudness", f"{L:.2f} LUFS integrated (target -14)")
    line(tp <= -0.9, "sound true peak", f"{tp:.2f} dBTP (at most -1)")
    clipped = int((np.abs(x) > 0.999).sum())
    line(clipped == 0, "sound is not clipped", f"{clipped} clipped samples")
    sec = [20 * np.log10(np.sqrt((x[i * fs:(i + 1) * fs] ** 2).mean()) + 1e-9) for i in range(int(len(x) / fs))]
    line(min(sec) > -55, "no silent second", f"quietest second {min(sec):.0f} dBFS, loudest {max(sec):.0f} dBFS")
    bal = 20 * np.log10(np.sqrt((x[:, 0] ** 2).mean()) / np.sqrt((x[:, 1] ** 2).mean()))
    line(abs(bal) < 3, "left and right are balanced", f"left is {bal:+.2f} dB against right")

    def band_env(lo, hi, win):
        X = np.fft.rfft(x.mean(1))
        f = np.fft.rfftfreq(len(x), 1 / fs)
        X[(f < lo) | (f > hi)] = 0
        y = np.fft.irfft(X, len(x)) ** 2
        n = int(win * fs)
        return np.sqrt(np.convolve(y, np.ones(n) / n, mode="same"))

    hi = band_env(5000, 12000, 0.05)   # paper noise lives here, the music box does not
    base = np.median(hi)
    ev = [("the cover opening", tl["open"])] + [(f"page turn {i + 1}", t) for i, t in enumerate(tl["turns"])] + [("the book closing", tl["close"])]
    lv = []
    for name, e in ev:
        a, b = int(e["t"] * fs), int((e["t"] + e["dur"]) * fs)
        lv.append((20 * np.log10(hi[a:b].max() / base), name))
    line(min(lv)[0] > 8, "a paper swish inside every page turn", f"weakest: {min(lv)[1]}, {min(lv)[0]:.1f} dB over the film's median in the 5-12 kHz band ({len(lv)} turns)")
    lo = band_env(180, 420, 0.02)
    pv = []
    for sp in tl["spreads"]:
        a, b = int((sp["pop"] - 0.05) * fs), int((sp["pop"] + 0.2) * fs)
        c, d = int((sp["pop"] - 0.5) * fs), int((sp["pop"] - 0.1) * fs)
        pv.append((20 * np.log10(lo[a:b].max() / (lo[c:d].mean() + 1e-9)), sp["name"]))
    line(min(pv)[0] > 6, "a pop when every landmark stands up", f"weakest: {min(pv)[1]}, {min(pv)[0]:.1f} dB over the half second before ({len(pv)} pops)")


def check_file_sound(path):
    if not path.exists():
        return
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "2", "-ar", "48000", "-f", "s16le", "-"], capture_output=True)
    st = np.frombuffer(r.stdout, dtype="<i2").reshape(-1, 2) / 32768.0
    if len(st) < 48000:
        line(False, f"{path.name} sound read back", "no sound in the file")
        return
    L = lufs(st, 48000)
    line(abs(L + 14) < 0.8, f"{path.name} sound read back", f"{L:.2f} LUFS, {len(st) / 48000:.2f} s, sample peak {20 * np.log10(np.abs(st).max() + 1e-9):.2f} dBFS")


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else "all"
    tl = timeline()
    total = int(round(tl["total"] * FPS))
    s = slug()
    for fmt in SIZES:
        check_frames(fmt, total, tl)
    for fmt in SIZES:
        if n_frames(fmt) == total:
            sheets(fmt, tl)
    if only != "frames":
        check_file("9x16", ROOT / "out" / f"{s}_9x16.mp4", total)
        check_file("7x8", ROOT / "out" / f"{s}_x_7x8.mp4", total, 10_000_000)
        check_sound(tl, ROOT / "out" / f"{s}_audio.wav")
        check_file_sound(ROOT / "out" / f"{s}_9x16.mp4")
        check_file_sound(ROOT / "out" / f"{s}_x_7x8.mp4")
        for fmt in SIZES:
            line((ROOT / "out" / f"{s}_cover_{fmt}.jpg").exists(), f"cover picture {fmt}", f"out/{s}_cover_{fmt}.jpg")
    verdict = "FAIL" if fails else "PASS"
    title = book().get("title", "")
    text = [f"# check report: {title}: {verdict}", "", f"{total} frames per cut, {tl['total']:.2f} s, {len(tl['spreads'])} spreads, pages turn {tl.get('turn', '')}.", "",
            "| result | check | measured |", "|---|---|---|"]
    text += [f"| {r} | {w} | {d} |" for r, w, d in rows]
    text += ["", "Sheets to look at (the numbers above cannot see a wrong picture):",
             "- `check/every_0.5s_9x16.png`, `check/every_0.5s_7x8.png`: a frame every half second",
             "- `check/range_0_60_9x16.png`: the first 2 seconds",
             "- `check/range_*_9x16.png`: the first page turn and the last 2.8 seconds",
             "", "Not checked by anyone: how it sounds. The levels and the positions of the sounds are measured; nobody has listened.", ""]
    (ROOT / "check").mkdir(exist_ok=True)
    (ROOT / "check" / ("report.md" if only != "frames" else "report_frames.md")).write_text("\n".join(text), encoding="utf-8")
    print(f"check: {verdict} ({fails} failed) -> check/{'report.md' if only != 'frames' else 'report_frames.md'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
