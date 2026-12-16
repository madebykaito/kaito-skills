"""make.py: every stage of a pop-up book film, run from the book folder with the Python that setup.py printed.

  PY engine/make.py doctor            is the toolchain working? draws one small still of the example book (about 20 s)
  PY engine/make.py plan              checks book.json, the art files and sources.md before anything is drawn
  PY engine/make.py still 3           one full-size still of spread 3 in both cuts (stills/9x16, stills/7x8): the fast loop while drawing
  PY engine/make.py stills            the cover + every spread in both cuts, and the two contact sheets (STOP: show them, wait for go)
  PY engine/make.py scan              the whole film at low resolution, a picture every 0.5 s, as one sheet per cut (about 2 min)
  PY engine/make.py render            every frame of both cuts; safe to stop and run again, frames on disk are skipped
  PY engine/make.py render --spread 2  one spread again after a fix: every frame it can be seen in, both cuts, plus sheets of its two page turns
  PY engine/make.py render --frames 150-210 --force     chosen frames again (both cuts; add --fmt 9x16 for one)
  PY engine/make.py sound             the music box, swishes and pops -> out/<slug>_audio.wav
  PY engine/make.py encode            both mp4 files and the cover pictures
  PY engine/make.py check             frame, file and audio checks -> check/report.md (PASS or FAIL per line)
  PY engine/make.py all               render, sound, encode, check
  PY engine/make.py clean             delete frames/ (several GB) once the film is approved
Options: --workers N (renderers at once; default by CPU cores, at most 3), --fmt 9x16|7x8, and for still/stills only, to look without changing book.json:
--turn left-to-right (the mirrored book), --wing 64 (how far the scenes swing open during a page turn; --times shows a moment of a turn).
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

from common import ENGINE, ROOT, SIZES, FPS, book, slug

PY = sys.executable


def run(script, *args, check=True):
    r = subprocess.run([PY, str(ENGINE / script), *map(str, args)], cwd=str(ROOT))
    if check and r.returncode != 0:
        sys.exit(f"{script} {' '.join(map(str, args))} failed (exit {r.returncode})")
    return r.returncode


class Server:
    """the local http server, started for a stage and stopped after it"""

    def __enter__(self):
        for n in (".server_port", ".server_pid"):
            try:
                (ROOT / n).unlink()
            except OSError:
                pass
        self.p = subprocess.Popen([PY, str(ENGINE / "serve.py")], cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if (ROOT / ".server_port").exists():
                return self
            time.sleep(0.1)
        sys.exit("the local server did not start")

    def __exit__(self, *a):
        self.p.terminate()
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()
        for n in (".server_port", ".server_pid"):
            try:
                (ROOT / n).unlink()
            except OSError:
                pass


def default_workers():
    c = os.cpu_count() or 4
    return max(1, min(3, c // 4))


def total_frames():
    import json
    tl = json.loads((ROOT / "out" / "timeline.json").read_text(encoding="utf-8"))
    return int(round(tl["total"] * FPS))


def missing(fmt, n):
    d = ROOT / "frames" / fmt
    return [k for k in range(n) if not (d / f"f{k:05d}.png").exists() or (d / f"f{k:05d}.png").stat().st_size < 1000]


def spread_range(n):
    """the frames in which spread n (1 = the first) can be seen: from the moment the page that uncovers it starts to lift
    until the page that covers it has landed (its flat layers ride on those pages), with a few frames to spare"""
    import json
    p = ROOT / "out" / "timeline.json"
    if not p.exists():
        sys.exit("out/timeline.json is missing: run `make.py stills` once first")
    tl = json.loads(p.read_text(encoding="utf-8"))
    last, total = len(tl["spreads"]), int(round(tl["total"] * FPS))
    if not 1 <= n <= last:
        sys.exit(f"spread {n}: the book has spreads 1 to {last}")
    a = 0 if n == 1 else max(0, round(tl["turns"][n - 2]["t"] * FPS) - 3)
    b = total - 1 if n == last else min(total - 1, round((tl["turns"][n - 1]["t"] + tl["turns"][n - 1]["dur"]) * FPS) + 6)
    return a, b


def render(a, fmts):
    lock = ROOT / "frames" / ".render.lock"
    (ROOT / "frames").mkdir(exist_ok=True)
    if lock.exists() and time.time() - lock.stat().st_mtime < 120:
        sys.exit("a render of this book is already running (frames/.render.lock is fresh). One render at a time.")
    workers = a.workers or default_workers()
    with Server():
        for fmt in fmts:
            t0 = time.time()
            extra = []
            if a.frames:
                extra += ["--frames", a.frames]
            if a.force:
                extra += ["--force"]
            logs = [open(ROOT / "frames" / f"render_{fmt}_w{w}.log", "w", encoding="utf-8") for w in range(workers)]
            procs = [subprocess.Popen([PY, str(ENGINE / "render.py"), "--fmt", fmt, "--worker", str(w), "--workers", str(workers), *extra],
                                      cwd=str(ROOT), stdout=logs[w], stderr=subprocess.STDOUT) for w in range(workers)]
            print(f"render {fmt}: {workers} renderer(s) started; progress is in frames/render_{fmt}_w*.log", flush=True)
            last, told = -1, 0.0
            while any(p.poll() is None for p in procs):
                lock.write_text(str(os.getpid()))
                time.sleep(2)
                if time.time() - told < 15:
                    continue
                told = time.time()
                d = ROOT / "frames" / fmt
                names = [f for f in os.listdir(d) if f.endswith(".png")] if d.exists() else []
                new = sum(1 for f in names if (d / f).stat().st_mtime >= t0 - 1)     # drawn in this run (a re-render replaces frames, the total stays the same)
                if new != last:
                    print(f"  {fmt}: {new} frames drawn in this run, {len(names)} on disk, {time.time() - t0:.0f} s", flush=True)
                    last = new
            for f in logs:
                f.close()
            bad = [w for w, p in enumerate(procs) if p.returncode != 0]
            if bad:
                try:
                    lock.unlink()
                except OSError:
                    pass
                for w in bad:
                    print(f"--- frames/render_{fmt}_w{w}.log (last lines)")
                    print("".join(open(ROOT / "frames" / f"render_{fmt}_w{w}.log", encoding="utf-8").readlines()[-12:]))
                sys.exit(f"render {fmt}: renderer(s) {bad} stopped with an error. Fix it and run the render again: finished frames are kept.")
            n = total_frames()
            m = missing(fmt, n)
            print(f"render {fmt} done in {time.time() - t0:.0f} s: {n - len(m)} of {n} frames on disk" + (f", missing {m[:20]}" if m else ", none missing"), flush=True)
            if m and not a.frames:
                sys.exit("frames are missing: run the render again")
    try:
        lock.unlink()
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["doctor", "plan", "still", "stills", "scan", "render", "sound", "encode", "check", "all", "clean"])
    ap.add_argument("n", nargs="?", type=int, default=0, help="still: the spread number (1 = the first)")
    ap.add_argument("--fmt", default="", choices=["", "9x16", "7x8"])
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--frames", default="")
    ap.add_argument("--spread", type=int, default=0, help="render: only the frames this spread can be seen in (1 = the first), drawn again")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--turn", default="")
    ap.add_argument("--wing", default="")
    ap.add_argument("--times", default="", help="still: these moments in seconds instead of the tag moment, e.g. 5.2,5.5 (into check/moments)")
    a = ap.parse_args()
    fmts = [a.fmt] if a.fmt else list(SIZES)
    turn = (["--turn", a.turn] if a.turn else []) + (["--wing", a.wing] if a.wing else [])

    if a.stage == "doctor":
        with Server():
            run("render.py", "--fmt", "9x16", "--book", "example", "--stills", "--spread", "1", "--scale", "0.4", "--out", "check/doctor")
        print("doctor: OK, the example book's first spread is in check/doctor/ (open it: it should show a paper Great Wall)")
    elif a.stage == "plan":
        run("plan_check.py")
    elif a.stage == "still":
        if not a.n and not a.times:
            sys.exit("which spread? e.g. make.py still 1")
        with Server():
            for fmt in fmts:
                if a.times:      # chosen moments, e.g. the middle of a page turn
                    run("render.py", "--fmt", fmt, "--times", a.times, "--out", f"check/moments_{fmt}", "--lenient", *turn)
                else:
                    run("render.py", "--fmt", fmt, "--stills", "--spread", a.n, "--lenient", *turn)   # spreads that are not drawn yet show as grey placeholders
    elif a.stage == "stills":
        run("plan_check.py")
        with Server():
            for fmt in fmts:
                d = ROOT / "stills" / fmt
                if d.exists():
                    for f in d.glob("still_*.png"):
                        f.unlink()
                run("render.py", "--fmt", fmt, "--stills", *turn)
        for fmt in fmts:
            run("sheet.py", "stills", fmt)
        print("STOP here: show stills/contact_sheet_9x16.png and stills/contact_sheet_7x8.png with the fact list, and wait for a go before the full render.")
    elif a.stage == "scan":
        import json
        with Server():
            for fmt in fmts:
                d = ROOT / "check" / f"scan_{fmt}"
                if d.exists():
                    shutil.rmtree(d)
                run("render.py", "--fmt", fmt, "--times", "0", "--scale", "0.3", "--out", f"check/scan_{fmt}")   # writes out/timeline.json
                tl = json.loads((ROOT / "out" / "timeline.json").read_text(encoding="utf-8"))
                times = ",".join(f"{i * 0.5:.2f}" for i in range(1, int(tl["total"] / 0.5) + 1))
                run("render.py", "--fmt", fmt, "--times", times, "--scale", "0.3", "--out", f"check/scan_{fmt}")
        for fmt in fmts:
            run("sheet.py", "scan", fmt)
    elif a.stage == "render":
        run("plan_check.py")
        if a.spread:
            fa, fb = spread_range(a.spread)
            a.frames, a.force = f"{fa}-{fb}", True
            print(f"spread {a.spread}: frames {fa} to {fb} ({fa / FPS:.2f} to {fb / FPS:.2f} s) are drawn again in {' and '.join(fmts)}", flush=True)
        render(a, fmts)
        if a.spread:
            for fmt in fmts:      # the page turns into and out of the spread, every third frame, to look at
                run("sheet.py", "range", fmt, fa, min(fa + 87, fb), 3)
                run("sheet.py", "range", fmt, max(fb - 87, fa), fb, 3)
            print("look at the check/range_* sheets above, then: make.py encode, make.py check, and make.py stills (so the contact sheets match the film)")
    elif a.stage == "sound":
        run("sound.py")
    elif a.stage == "encode":
        run("encode.py", a.fmt or "all")
    elif a.stage == "check":
        sys.exit(run("check.py", check=False))
    elif a.stage == "all":
        run("plan_check.py")
        render(a, fmts)
        run("sound.py")
        run("encode.py", "all")
        sys.exit(run("check.py", check=False))
    elif a.stage == "clean":
        for fmt in SIZES:
            d = ROOT / "frames" / fmt
            if d.exists():
                shutil.rmtree(d)
                print("deleted", d)


if __name__ == "__main__":
    main()
