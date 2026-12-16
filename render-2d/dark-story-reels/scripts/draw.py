"""draw.py: route (a), Claude's own drawings. Renders every scene in STORY/scenes.js to STORY/drawings/<id>.png
(2048 x 3072, from a 1024 x 1536 SVG at 2x) in headless Chrome, Edge or Chromium. CPU only, a few seconds a drawing.

  PY draw.py STORY                    draw every scene (finished ones whose code didn't change are kept)
  PY draw.py STORY --only d03,d07     draw these again
  PY draw.py STORY --sheet            also write out/sheet_<slug>_drawings.jpg (all drawings with their ids)

scenes.js defines  SCENES = { d01: () => K.scene(K.wall(...), K.head({...}), ...), ... }  with the kit in ../kit/sketch.js.
"""
import asyncio, base64, hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _common import SKILL, env  # noqa: E402

try:                                  # emoji titles on a Windows console
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

KIT = os.path.join(SKILL, "kit", "sketch.js")
W, H, DPR = 1024, 1536, 2


def file_url(p):
    return "file:///" + os.path.abspath(p).replace("\\", "/").lstrip("/")


def page(sd):
    scenes = os.path.join(sd, "scenes.js")
    if not os.path.exists(scenes):
        sys.exit("missing %s: write the scenes first (see SKILL.md, route a)" % scenes)
    html = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#000;overflow:hidden;width:%dpx;height:%dpx}svg{display:block}</style></head><body>
<svg id="s" xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"></svg>
<script src="%s"></script><script src="%s"></script>
<script>window.draw = function (k) { const fn = SCENES[k]; if (!fn) throw new Error("no scene " + k);
  document.getElementById("s").innerHTML = fn(); return true; };
window.ids = function () { return Object.keys(SCENES); };</script></body></html>""" % (W, H, W, H, W, H, file_url(KIT), file_url(scenes))
    out = os.path.join(sd, "build", "draw_page.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(html)
    return out


class Chrome:
    """A headless browser with its own profile and DevTools port, so two renders never talk to each other's pages."""
    def __init__(self):
        exe = env().get("chrome")
        if not exe or not os.path.exists(exe):
            sys.exit("No browser found: run setup.py again (it installs a free Chromium if there's no Chrome or Edge).")
        self.prof = tempfile.mkdtemp(prefix="dark_story_chrome_")
        self.proc = subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=%d" % DPR,
                                      "--allow-file-access-from-files", "--no-first-run", "--no-default-browser-check",
                                      "--remote-debugging-port=0", "--user-data-dir=" + self.prof, "--window-size=%d,%d" % (W, H), "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pf = os.path.join(self.prof, "DevToolsActivePort")
        for _ in range(200):
            try:
                port = int(open(pf).read().split()[0])
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % port, timeout=1))
                self.ws = [t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"]
                return
            except Exception:
                time.sleep(0.1)
        raise RuntimeError("the browser did not start")

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except Exception:
            self.proc.kill()
        shutil.rmtree(self.prof, ignore_errors=True)


async def run(ch, url, ids, outdir):
    import websockets
    async with websockets.connect(ch.ws, max_size=400_000_000) as ws:
        n = 0

        async def call(method, params=None):
            nonlocal n
            n += 1
            await ws.send(json.dumps({"id": n, "method": method, "params": params or {}}))
            while True:
                m = json.loads(await ws.recv())
                if m.get("id") == n:
                    if "error" in m:
                        raise RuntimeError("%s: %s" % (method, m["error"]))
                    return m.get("result", {})
        await call("Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": DPR, "mobile": False})
        await call("Page.enable")
        await call("Page.navigate", {"url": url})
        for _ in range(200):
            r = await call("Runtime.evaluate", {"expression": "typeof window.draw === 'function' && typeof SCENES === 'object'", "returnByValue": True})
            if r.get("result", {}).get("value"):
                break
            await asyncio.sleep(0.05)
        if ids is None:
            ids = (await call("Runtime.evaluate", {"expression": "ids()", "returnByValue": True}))["result"]["value"]
        for k in ids:
            r = await call("Runtime.evaluate", {"expression": "draw(%s)" % json.dumps(k), "returnByValue": True})
            if "exceptionDetails" in r:
                raise RuntimeError("scene %s: %s" % (k, r["exceptionDetails"].get("exception", {}).get("description", r["exceptionDetails"])))
            await asyncio.sleep(0.05)
            shot = await call("Page.captureScreenshot", {"format": "png"})
            open(os.path.join(outdir, k + ".png"), "wb").write(base64.b64decode(shot["data"]))
            print("  drew", k, flush=True)
        return ids


def sheet(sd, ids):
    from PIL import Image, ImageDraw
    st = json.load(open(os.path.join(sd, "story.json"), encoding="utf-8"))
    tw, th, cols = 200, 300, 9
    rows = (len(ids) + cols - 1) // cols
    g = Image.new("RGB", (cols * tw, rows * th))
    for i, k in enumerate(ids):
        p = os.path.join(sd, "drawings", k + ".png")
        if os.path.exists(p):
            g.paste(Image.open(p).convert("RGB").resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
            ImageDraw.Draw(g).text(((i % cols) * tw + 5, (i // cols) * th + 4), k, fill=(255, 60, 60))
    os.makedirs(os.path.join(sd, "out"), exist_ok=True)
    out = os.path.join(sd, "out", "sheet_%s_drawings.jpg" % st.get("slug", "story"))
    g.save(out, quality=88)
    print("sheet:", out)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sd = os.path.abspath(sys.argv[1])
    outdir = os.path.join(sd, "drawings")
    os.makedirs(outdir, exist_ok=True)
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    key = hashlib.sha1(open(KIT, "rb").read() + open(os.path.join(sd, "scenes.js"), "rb").read()).hexdigest()[:12]
    kf = os.path.join(sd, "build", "draw.key")
    stale = not os.path.exists(kf) or open(kf).read().strip() != key
    t0 = time.time()
    ch = Chrome()
    try:
        ids = only
        if not only and not stale:
            print("drawings are up to date (scenes.js and the kit didn't change); --only to redraw some")
            ids = []
        if ids == []:
            done = asyncio.run(run(ch, file_url(page(sd)), [], outdir))
        else:
            done = asyncio.run(run(ch, file_url(page(sd)), ids, outdir))
    finally:
        ch.close()
    if not only:
        open(kf, "w").write(key)
    print("drew %d in %.0f s" % (len(done or []), time.time() - t0))
    if "--sheet" in sys.argv:
        st = json.load(open(os.path.join(sd, "story.json"), encoding="utf-8"))
        sheet(sd, [s["id"] for l in st["lines"] for s in l["shots"]])


if __name__ == "__main__":
    main()
