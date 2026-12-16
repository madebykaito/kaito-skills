"""Frame renderer: Playwright + headless Chromium drawing on the CPU (SwiftShader). make.py runs it for you.

  python engine/render.py --fmt 9x16 --worker 0 --workers 3       full render, interleaved frames, skips frames already on disk
  python engine/render.py --fmt 9x16 --stills                     one still per spread (tag readable) plus the cover
  python engine/render.py --fmt 9x16 --times 0,0.5,1.0 --out dbg  free times, for checks
  python engine/render.py --fmt 9x16 --frames 0-60,300 --force    chosen frames again
"""
import argparse
import base64
import json
import os
import re
import sys
import time

from common import ROOT, SIZES, FPS, launch

from playwright.sync_api import sync_playwright  # noqa: E402


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def save(data_url, path):
    b = base64.b64decode(data_url.split(",", 1)[1])
    tmp = str(path) + ".part"
    with open(tmp, "wb") as f:
        f.write(b)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fmt", default="9x16", choices=list(SIZES))
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=-1)
    ap.add_argument("--frames", default="", help="explicit frame list, e.g. 0-60,300,400-420")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--spread", type=int, default=0, help="with --stills: only this spread (1 = the first)")
    ap.add_argument("--times", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--ss", type=float, default=1.5)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--turn", default="", help="override book.json turn: right-to-left or left-to-right (check stills only)")
    ap.add_argument("--book", default="", help="draw the book in this sub-folder instead (example = the tested 7 Wonders book)")
    ap.add_argument("--lenient", action="store_true", help="grey placeholders for art that is not drawn yet, instead of an error")
    ap.add_argument("--wing", default="", help="override book.json wing, in degrees (check stills only): 38 default, 64 double doors, 0 the first engine")
    a = ap.parse_args()

    port = a.port or int((ROOT / ".server_port").read_text().strip())
    w, h = SIZES[a.fmt]
    w, h = round(w * a.scale), round(h * a.scale)
    url = f"http://127.0.0.1:{port}/engine/scenes.html?render=1&fmt={a.fmt}&s={a.scale}&ss={a.ss}"
    if a.turn:
        url += f"&turn={a.turn}"
    if a.book:
        url += f"&book={a.book}"
    if a.lenient:
        url += "&lenient=1"
    if a.wing:
        url += f"&wing={a.wing}"

    with sync_playwright() as pw:
        br = launch(pw)
        page = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        # the browser's own "GPU stall due to ReadPixels" note is expected (every frame is read back) and is not shown
        page.on("console", lambda m: m.type in ("error", "warning") and "ReadPixels" not in m.text and print(f"[console {m.type}] {m.text}", flush=True))
        page.on("pageerror", lambda e: print(f"[pageerror] {e}", flush=True))
        page.goto(url, wait_until="load", timeout=180000)
        page.wait_for_function("window.READY !== undefined", timeout=240000)
        errs = page.evaluate("window.ERRORS")
        if errs:
            print("PAGE ERRORS:", flush=True)
            for e in errs:
                print("  ", e, flush=True)
            if page.evaluate("window.READY") != True:  # noqa: E712
                br.close()
                sys.exit(2)
        total = page.evaluate("window.TOTAL")
        if a.worker == 0 and not a.turn and not a.book and not a.wing:  # the timeline the sound and the checks are cut to
            (ROOT / "out").mkdir(exist_ok=True)
            (ROOT / "out" / "timeline.json").write_text(json.dumps(page.evaluate("window.TIMELINE"), indent=1), encoding="utf-8")
        nframes = int(round(total * FPS))

        if a.stills or a.times:
            out = ROOT / (a.out or os.path.join("stills", a.fmt))
            out.mkdir(parents=True, exist_ok=True)
            if a.stills:
                names = page.evaluate("window.NAMES")
                tl = page.evaluate("window.TIMELINE")
                jobs = [(0.0, "still_00_cover")] + [(sp["still"], f"still_{i + 1:02d}_{slugify(n)}") for i, (sp, n) in enumerate(zip(tl["spreads"], names))]
                if a.spread:
                    jobs = [jobs[a.spread]]
            else:
                jobs = [(float(t), f"t_{float(t):06.2f}".replace(".", "_")) for t in a.times.split(",") if t.strip()]
            for t, name in jobs:
                t0 = time.time()
                save(page.evaluate("t => window.grab(t)", t), out / (name + ".png"))
                print(f"{name} t={t:.2f} {time.time() - t0:.1f}s", flush=True)
        else:
            out = ROOT / (a.out or os.path.join("frames", a.fmt))
            out.mkdir(parents=True, exist_ok=True)
            if a.frames:
                ks = []
                for part in a.frames.split(","):
                    if "-" in part:
                        x, y = part.split("-")
                        ks += list(range(int(x), int(y) + 1))
                    elif part.strip():
                        ks.append(int(part))
                ks = [k for k in ks if 0 <= k < nframes]
            else:
                ks = list(range(a.start, nframes if a.end < 0 else min(a.end, nframes)))
            ks = [k for k in ks if k % a.workers == a.worker]
            done = 0
            t0 = time.time()
            for k in ks:
                path = out / f"f{k:05d}.png"
                if not a.force and path.exists() and path.stat().st_size > 1000:
                    continue
                save(page.evaluate("k => window.grab(k / 30)", k), path)
                done += 1
                if done % 20 == 0:
                    print(f"w{a.worker} {a.fmt} frame {k} ({done} new, {(time.time() - t0) / done:.2f}s/frame)", flush=True)
            print(f"w{a.worker} {a.fmt} done: {done} new frames of {len(ks)} in {time.time() - t0:.0f}s", flush=True)
        errs = page.evaluate("window.ERRORS")
        if errs:
            print("PAGE ERRORS:", errs, flush=True)
            br.close()
            sys.exit(2)
        br.close()


if __name__ == "__main__":
    main()
