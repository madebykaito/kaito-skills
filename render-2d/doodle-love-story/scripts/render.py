"""render.py: draw the story's frames in headless Chrome or Edge (no window opens, no sound plays).

    python render.py <story folder> shots                  one still per shot -> build/shots/ + build/shots_sheet.jpg
    python render.py <story folder> shots --at 0.8         the same, 0.8 s into each shot (default: 60% of the way in)
    python render.py <story folder> stills --times 3.2,7.5 exact moments -> build/stills/ + build/stills_sheet.jpg
    python render.py <story folder> frames [--workers 6]   every frame -> build/frames/f00000.jpg ...
    python render.py <story folder> frames --only 300-360  redraw just those frames

Run plan.py first (and again after every edit to story.json). The page is built from the kit's own files:
renderer/sets.js, renderer/cast.js, renderer/engine.js and the fonts in fonts/.
"""
import argparse
import asyncio
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import SKILL, find_browser, load_compiled  # noqa: E402

FONTS = [("Patrick Hand", "PatrickHand-Regular.ttf", "400", "normal"), ("Fira Sans SemiBold", "FiraSans-SemiBold.ttf", "400 700", "normal")]


def url(p):
    return "file:///" + os.path.abspath(p).replace("\\", "/")


def build_page(folder):
    b = os.path.join(folder, "build")
    story = os.path.join(b, "story.js")
    if not os.path.exists(story):
        sys.exit("no build/story.js: run plan.py first")
    faces = "\n".join('@font-face{font-family:"%s";src:url("%s");font-weight:%s;font-style:%s;}' % (fam, url(os.path.join(SKILL, "fonts", f)), wt, st)
                      for fam, f, wt, st in FONTS)
    loads = ",".join("document.fonts.load('400 40px \"%s\"')" % fam for fam, *_ in FONTS)
    R = lambda n: url(os.path.join(SKILL, "renderer", n))  # noqa: E731
    html = """<!doctype html><html><head><meta charset="utf-8"><style>%s
html,body{margin:0;padding:0;background:#000;overflow:hidden}canvas{display:block}</style></head>
<body><canvas id="c"></canvas>
<script>window.READY=false;window.ERR=null;window.onerror=function(m,s,l,c,e){window.ERR=String(m)+' line '+l+(e&&e.stack?'\\n'+e.stack:'');};</script>
<script src="%s"></script><script src="%s"></script><script src="%s"></script>
<script>
Promise.all([%s, document.fonts.load('600 44px "Fira Sans SemiBold"')]).then(function(){
  var s=document.createElement('script'); s.src=%s; s.onload=function(){window.READY=true;}; s.onerror=function(){window.ERR='engine.js failed to load';};
  document.body.appendChild(s);
});
</script></body></html>""" % (faces, url(story), R("sets.js"), R("cast.js"), loads, json.dumps(R("engine.js")))
    page = os.path.join(b, "render.html")
    open(page, "w", encoding="utf-8").write(html)
    return page


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Tab:
    def __init__(self, page, w, h, profile):
        self.page, self.w, self.h, self.profile = page, w, h, profile
        self.port = free_port()
        chrome = find_browser()
        if not chrome:
            sys.exit("no Chrome or Edge found: run setup.py")
        self.proc = subprocess.Popen([chrome, "--headless=new", "--mute-audio", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                                      "--no-default-browser-check", "--force-device-scale-factor=1", "--allow-file-access-from-files",
                                      "--disable-background-timer-throttling", "--remote-debugging-port=%d" % self.port,
                                      "--user-data-dir=" + profile, "--window-size=%d,%d" % (w, h), "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.i = 0

    async def open(self):
        import websockets
        for _ in range(100):
            try:
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % self.port, timeout=2))
                ws_url = [t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"]
                break
            except Exception:
                await asyncio.sleep(0.2)
        else:
            raise RuntimeError("Chrome did not start")
        self.ws = await websockets.connect(ws_url, max_size=200_000_000)
        await self.call("Emulation.setDeviceMetricsOverride", {"width": self.w, "height": self.h, "deviceScaleFactor": 1, "mobile": False})
        await self.call("Page.navigate", {"url": url(self.page)})
        t0 = time.time()
        while True:
            r = await self.eval("[window.READY, window.ERR]")
            if r and r[1]:
                raise RuntimeError("page error: " + r[1])
            if r and r[0]:
                break
            if time.time() - t0 > 90:
                raise RuntimeError("page did not get ready in 90 s")
            await asyncio.sleep(0.25)

    async def call(self, method, params=None):
        self.i += 1
        my = self.i
        await self.ws.send(json.dumps({"id": my, "method": method, "params": params or {}}))
        while True:
            m = json.loads(await self.ws.recv())
            if m.get("id") == my:
                if "error" in m:
                    raise RuntimeError(str(m["error"]))
                return m.get("result", {})

    async def eval(self, expr):
        r = await self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        if r.get("exceptionDetails"):
            raise RuntimeError("JS error: " + json.dumps(r["exceptionDetails"])[:1500])
        return r.get("result", {}).get("value")

    async def shot(self, t, path, quality=93):
        await self.eval("setT(%.6f)" % t)
        err = await self.eval("window.ERR")
        if err:
            raise RuntimeError(err)
        r = await self.call("Page.captureScreenshot", {"format": "jpeg", "quality": quality})
        open(path, "wb").write(base64.b64decode(r["data"]))

    async def close(self):
        try:
            await self.ws.close()
        except Exception:
            pass
        self.proc.terminate()
        try:
            self.proc.wait(10)
        except Exception:
            self.proc.kill()
        # the browser's throwaway profile is about 80 MB: remove it (Windows can hold files a moment after exit)
        for _ in range(10):
            shutil.rmtree(self.profile, ignore_errors=True)
            if not os.path.exists(self.profile):
                break
            time.sleep(0.3)


def sheet(paths, labels, out, cols=4, width=480, crop=False):
    """crop=True keeps the band from the series card to the handle (y 500 to 1420), where everything happens."""
    from PIL import Image, ImageDraw
    ims = [Image.open(p) for p in paths]
    if not ims:
        return
    if crop:
        ims = [im.crop((0, 500, im.size[0], 1420)) for im in ims]
    w0, h0 = ims[0].size
    th = int(width * h0 / w0)
    rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * width, rows * (th + 22)), (20, 20, 20))
    d = ImageDraw.Draw(S)
    for i, (im, lb) in enumerate(zip(ims, labels)):
        x, y = (i % cols) * width, (i // cols) * (th + 22)
        S.paste(im.resize((width, th)), (x, y + 22))
        d.text((x + 6, y + 4), lb, fill=(255, 220, 120))
    S.save(out, quality=88)


async def run_times(page, w, h, jobs, profile_root, workers):
    """jobs: list of (t, path). Split over `workers` Chrome instances."""
    workers = max(1, min(workers, len(jobs)))
    chunks = [jobs[i * len(jobs) // workers:(i + 1) * len(jobs) // workers] for i in range(workers)]
    t0 = time.time()
    done = [0]

    async def worker(i, chunk):
        tab = Tab(page, w, h, os.path.join(profile_root, "chrome_%d" % i))
        try:
            await tab.open()
            for t, p in chunk:
                await tab.shot(t, p)
                done[0] += 1
                if done[0] % 60 == 0:
                    el = time.time() - t0
                    print("  %d/%d frames, %.0f s, about %.0f s left" % (done[0], len(jobs), el, el / done[0] * (len(jobs) - done[0])), flush=True)
        finally:
            await tab.close()
    await asyncio.gather(*[worker(i, c) for i, c in enumerate(chunks)])
    try:
        os.rmdir(profile_root)
    except OSError:
        pass
    return time.time() - t0


def parse_only(s):
    out = set()
    for part in s.split(","):
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("mode", choices=["shots", "stills", "frames"])
    ap.add_argument("--times", default="")
    ap.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 4) - 2)))
    ap.add_argument("--only", default="")
    ap.add_argument("--at", type=float, default=None, help="shots mode: seconds into each shot (default 60%% of the shot)")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    page = build_page(folder)
    story = load_compiled(folder)
    W, H, fps = story["format"]["w"], story["format"]["h"], story["format"].get("fps", 30)
    B = os.path.join(folder, "build")
    profiles = os.path.join(B, "chrome_profiles")
    dur = story["duration"]
    if a.mode in ("shots", "stills"):
        if a.mode == "shots":
            times = []
            for s in story["shots"]:
                lt = min(s["dur"] - 0.04, a.at) if a.at is not None else s["dur"] * 0.6
                times.append(round(min(dur - 0.04, s["t0"] + lt), 3))
        else:
            times = [float(x) for x in a.times.split(",") if x.strip()]
            if not times:
                sys.exit("give --times 1.5,4.2")
        d = os.path.join(B, a.mode)
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
        jobs = [(t, os.path.join(d, "%02d_%06.2f.jpg" % (i + 1, t))) for i, t in enumerate(times)]
        el = asyncio.run(run_times(page, W, H, jobs, profiles, min(a.workers, 4)))
        out = os.path.join(B, a.mode + "_sheet.jpg")
        sheet([p for _, p in jobs], ["%d  %.2f s" % (i + 1, t) for i, (t, _) in enumerate(jobs)], out, cols=5, width=360, crop=True)
        print("%d stills in %.0f s -> %s" % (len(jobs), el, out))
        return
    d = os.path.join(B, "frames")
    os.makedirs(d, exist_ok=True)
    n = int(round(dur * fps))
    idx = sorted(parse_only(a.only)) if a.only else list(range(n))
    if not a.only:
        for f in os.listdir(d):
            if f.endswith(".jpg") and int(f[1:6]) >= n:
                os.remove(os.path.join(d, f))
    jobs = [(k / fps, os.path.join(d, "f%05d.jpg" % k)) for k in idx if k < n]
    print("rendering %d frames (%dx%d, %d fps, %.1f s) with %d workers" % (len(jobs), W, H, fps, dur, a.workers))
    el = asyncio.run(run_times(page, W, H, jobs, profiles, a.workers))
    print("done: %d frames in %.0f s (%.2f s per frame per worker)" % (len(jobs), el, el * a.workers / max(1, len(jobs))))


if __name__ == "__main__":
    main()
