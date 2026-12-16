"""Contact sheets.

  python engine/sheet.py stills 9x16            labelled sheet of the stills (cover + one per spread) -> stills/contact_sheet_9x16.png
  python engine/sheet.py scan 9x16              sheet of the low-resolution scan of the whole film (make.py scan) -> check/scan_9x16.png
  python engine/sheet.py frames 9x16 [step_s]   a rendered frame every step_s seconds (default 0.5) -> check/every_0.5s_9x16.png
  python engine/sheet.py range 9x16 a b [every] every frame (or every n-th) from frame a to b -> check/range_a_b_9x16.png
  python engine/sheet.py full 9x16 a b          frames a..b at full size, 8 to a row, 16 to a sheet (JPEG)
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from common import ROOT, FPS, book, frame_path


def font(size):
    for name in ("segoeuib.ttf", "arialbd.ttf", "arial.ttf", "Arial Bold.ttf", "Arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        for folder in (os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"), "/System/Library/Fonts/Supplemental", "/Library/Fonts", "/usr/share/fonts/truetype/dejavu"):
            try:
                return ImageFont.truetype(os.path.join(folder, name), size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def sheet(items, out, cols, tile_w, title=""):
    ims = [(Image.open(p).convert("RGB"), label) for p, label in items]
    if not ims:
        sys.exit("no pictures for this sheet")
    w0, h0 = ims[0][0].size
    tile_h = round(tile_w * h0 / w0)
    lab_h, pad = max(26, tile_w // 9), 10
    rows = (len(ims) + cols - 1) // cols
    head = 44 if title else 0
    W, H = pad + cols * (tile_w + pad), head + pad + rows * (tile_h + lab_h + pad)
    sh = Image.new("RGB", (W, H), (28, 24, 22))
    d = ImageDraw.Draw(sh)
    if title:
        d.text((pad, 8), title, font=font(24), fill=(240, 230, 210))
    for i, (im, label) in enumerate(ims):
        x, y = pad + (i % cols) * (tile_w + pad), head + pad + (i // cols) * (tile_h + lab_h + pad)
        sh.paste(im.resize((tile_w, tile_h), Image.LANCZOS), (x, y + lab_h))
        size = max(13, lab_h - 10)
        f = font(size)
        while size > 10 and d.textlength(label, font=f) > tile_w - 4:
            size -= 1
            f = font(size)
        d.text((x + 2, y + 2), label, font=f, fill=(250, 240, 220))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if str(out).lower().endswith(".jpg"):
        sh.save(out, quality=90, subsampling=0)
    else:
        sh.save(out)
    print(out, sh.size)
    return out


def frame_items(fmt, ks, label):
    return [(str(frame_path(fmt, k)), label(k)) for k in ks if frame_path(fmt, k).exists()]


def main():
    mode, fmt = sys.argv[1], sys.argv[2]
    title = str(book().get("title", "pop-up book"))
    if mode == "stills":
        files = sorted(glob.glob(str(ROOT / "stills" / fmt / "still_*.png")))
        items = [(p, os.path.basename(p)[9:-4].replace("_", " ").upper() if i else "COVER (t = 0)") for i, p in enumerate(files)]
        sheet(items, str(ROOT / "stills" / f"contact_sheet_{fmt}.png"), 4, 420 if fmt == "9x16" else 460, f"{title}  stills  {fmt}  (cover + one per spread, at the moment its tag is readable)")
    elif mode == "scan":
        files = sorted(glob.glob(str(ROOT / "check" / f"scan_{fmt}" / "t_*.png")))
        items = [(p, os.path.basename(p)[2:-4].replace("_", ".").lstrip("0").rjust(4, "0") + " s") for p in files]
        sheet(items, str(ROOT / "check" / f"scan_{fmt}.png"), 12, 150 if fmt == "9x16" else 170, f"{title}  {fmt}: the whole film at low resolution, a picture every 0.5 s")
    elif mode == "frames":
        step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
        n = len(glob.glob(str(ROOT / "frames" / fmt / "f*.png")))
        ks = [round(i * step * FPS) for i in range(int(n / FPS / step) + 2) if round(i * step * FPS) < n]
        sheet(frame_items(fmt, ks, lambda k: f"{k / FPS:.1f} s"), str(ROOT / "check" / f"every_{step}s_{fmt}.png"), 12, 150 if fmt == "9x16" else 170, f"{title}  {fmt}: a frame every {step} s")
    elif mode == "range":
        a, b = int(sys.argv[3]), int(sys.argv[4])
        ev = int(sys.argv[5]) if len(sys.argv) > 5 else 1
        sheet(frame_items(fmt, range(a, b + 1, ev), lambda k: f"f{k} {k / FPS:.2f}s"), str(ROOT / "check" / f"range_{a}_{b}_{fmt}.png"), 10, 180 if fmt == "9x16" else 200, f"{title}  {fmt}: frames {a} to {b}")
    elif mode == "full":
        a, b = int(sys.argv[3]), int(sys.argv[4])
        ks = [k for k in range(a, b + 1) if frame_path(fmt, k).exists()]
        w0 = Image.open(frame_path(fmt, ks[0])).size[0]
        for n in range(0, len(ks), 16):
            part = ks[n:n + 16]
            sheet(frame_items(fmt, part, lambda k: f"frame {k}   {k / FPS:.3f} s"), str(ROOT / "check" / f"fullsize_{fmt}_f{part[0]:04d}_f{part[-1]:04d}.jpg"), 8, w0, f"{fmt}: frames {part[0]} to {part[-1]} at full size")


if __name__ == "__main__":
    main()
