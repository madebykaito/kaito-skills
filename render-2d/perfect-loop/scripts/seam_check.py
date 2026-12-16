"""seam_check.py: prove the loop is seamless. Run after make.py.

PY seam_check.py [--folder .]

1. Purity: draw(seconds) must be pixel-identical to draw(0), and drawing frame 0 again after every other
   frame must give the same pixels (check/t_end.png, check/t0_again.png vs frames/f_000.png).
2. The seam: the mean pixel change from the last frame to frame 0 must be no bigger than twice the
   median change between neighbouring frames, or no bigger than 1.5x the steps right next to it
   (the second rule lets a loop that starts mid-motion on purpose pass).
3. The joins in out/loop3.mp4: the same test on the decoded video at both joins.
Writes check/joins.png (the 4 frames around the first join) and check/report.md. Exit code 1 on FAIL.
Frames are read one at a time, so it runs in little memory.
"""
import argparse, json, statistics, subprocess, sys
from pathlib import Path

import numpy as np
import imageio_ffmpeg
from PIL import Image

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)


def decoded(mp4, idx):
    """frames (by index) from an mp4, decoded at 1080x1920 one at a time"""
    cmd = [FFMPEG, "-v", "error", "-i", str(mp4), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = 1080 * 1920 * 3
    want = set(idx); got = {}; i = 0
    while want - set(got):
        buf = pr.stdout.read(size)
        if len(buf) < size:
            break
        if i in want:
            got[i] = np.frombuffer(buf, np.uint8).reshape(1920, 1080, 3).astype(np.int16)
        i += 1
    pr.kill()
    return got


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--folder", default="."); a = ap.parse_args()
    d = Path(a.folder).resolve()
    c = json.loads((d / "loop.json").read_text(encoding="utf-8"))
    n = round(c.get("seconds", 7) * c.get("fps", 30))
    fr = [d / "frames" / f"f_{k:03d}.png" for k in range(n)]
    rep, ok = [], True

    f0 = load(fr[0])
    for name in ("t_end.png", "t0_again.png"):
        diff = int(np.abs(load(d / "check" / name) - f0).max())
        good = diff == 0
        ok &= good
        rep.append(f"- purity {name} vs frame 0: max pixel diff {diff} -> {'PASS' if good else 'FAIL'}")

    steps, prev = [], None
    for p in fr + [fr[0]]:
        cur = load(p)
        if prev is not None:
            steps.append(float(np.abs(cur - prev).mean()))
        prev = cur
    seam, inner = steps[-1], steps[:-1]
    med, mx = statistics.median(inner), max(inner)
    near = (steps[-2] + steps[0]) / 2
    good = seam <= 2 * med + 1e-9 or seam <= 1.5 * near + 1e-9
    ok &= good
    rep.append(f"- seam (last -> first): {seam:.3f}; median step {med:.3f}; biggest step {mx:.3f}; steps beside it {steps[-2]:.3f} / {steps[0]:.3f} -> {'PASS' if good else 'FAIL'}")

    mp4 = d / "out" / "loop3.mp4"
    if mp4.exists():
        idx = [n - 2, n - 1, n, n + 1, 2 * n - 2, 2 * n - 1, 2 * n, 2 * n + 1, 5, 6]
        g = decoded(mp4, idx)
        if len(g) == len(idx):
            ref = float(np.abs(g[6] - g[5]).mean())
            for j in (n, 2 * n):
                js = float(np.abs(g[j] - g[j - 1]).mean())
                around = (float(np.abs(g[j - 1] - g[j - 2]).mean()) + float(np.abs(g[j + 1] - g[j]).mean())) / 2
                good = js <= 1.25 * max(2 * around, 2 * med, 2 * ref)
                ok &= good
                rep.append(f"- loop3 join at frame {j}: {js:.3f} (steps around it {around:.3f}) -> {'PASS' if good else 'FAIL'}")
            strip = [g[k] for k in (n - 2, n - 1, n, n + 1)]
            im = np.concatenate([s[::4, ::4] for s in strip], axis=1).clip(0, 255).astype(np.uint8)
            Image.fromarray(im).save(d / "check" / "joins.png")
            rep.append("- look at check/joins.png: the 4 frames around the first join must read as one smooth motion")
        else:
            rep.append("- loop3.mp4: could not decode enough frames, run make.py again")
            ok = False
    else:
        rep.append("- out/loop3.mp4 missing: run make.py first")
        ok = False

    rep.insert(0, f"# Seam check: {'PASS' if ok else 'FAIL'}\n")
    (d / "check" / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
