"""webgl_test.py <browser path | playwright>: can this browser draw the book? Used by setup.py.
Opens a blank page headless with the renderer's flags, makes a WebGL2 canvas, draws a colour and reads it back."""
import os
import sys
from pathlib import Path

HOME = Path(os.environ.get("POPUP_BOOK_HOME", Path.home() / ".cache" / "popup-book-studio"))
ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--mute-audio"]
JS = """() => {
  const c = document.createElement('canvas'); c.width = 64; c.height = 64;
  const gl = c.getContext('webgl2', { preserveDrawingBuffer: true });
  if (!gl) return { ok: false, why: 'no WebGL2' };
  gl.clearColor(0.2, 0.6, 0.9, 1); gl.clear(gl.COLOR_BUFFER_BIT);
  const px = new Uint8Array(4); gl.readPixels(32, 32, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const name = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'unknown renderer';
  const samples = gl.getParameter(gl.MAX_SAMPLES);
  const two = document.createElement('canvas').getContext('2d');
  const ok = Math.abs(px[0] - 51) < 3 && Math.abs(px[1] - 153) < 3 && Math.abs(px[2] - 230) < 3 && samples >= 4 && !!two;
  return { ok, why: ok ? 'WebGL2 works (' + name + ', ' + samples + 'x multisampling)' : 'WebGL2 drew the wrong picture (' + Array.from(px).join(',') + ', samples ' + samples + ')' };
}"""


def main():
    browser = sys.argv[1] if len(sys.argv) > 1 else "playwright"
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print("playwright is not installed:", e)
        return 1
    if browser == "playwright":   # must be set before Playwright's driver starts
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(HOME / "pw-browsers")
    try:
        with sync_playwright() as pw:
            if browser == "playwright":
                br = pw.chromium.launch(headless=True, args=ARGS)
            else:
                br = pw.chromium.launch(headless=True, executable_path=browser, args=ARGS)
            page = br.new_page(viewport={"width": 200, "height": 200})
            page.set_content("<html><body></body></html>")
            res = page.evaluate(JS)
            ver = br.version
            br.close()
    except Exception as e:  # noqa: BLE001
        print("could not start it:", str(e).splitlines()[0][:200])
        return 1
    print(("OK: " if res["ok"] else "FAILED: ") + res["why"] + f", browser version {ver}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
