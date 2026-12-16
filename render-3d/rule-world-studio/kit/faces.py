"""faces.py: Generate 100% original geometric cartoon face PNGs and Sound Town signs via Pillow.

Zero third-party game avatar faces/logos. Run before Blender (Blender's Python lacks Pillow).
"""
import os
from PIL import Image, ImageDraw
import captions


def _draw_face(expr, out_path, skin=(253, 224, 194)):
    W, H = 512, 512
    im = Image.new("RGB", (W, H), skin)
    d = ImageDraw.Draw(im)
    ink = (26, 28, 36)
    blush = (248, 158, 152)

    if expr in ("neutral", "happy", "smug", "wink", "calm_smile"):
        d.ellipse((74, 284, 144, 328), fill=blush)
        d.ellipse((368, 284, 438, 328), fill=blush)

    lx, rx, ey = 172, 340, 214
    if expr == "squint":
        d.line([(lx - 38, ey - 10), (lx + 34, ey + 4), (lx - 38, ey + 18)], fill=ink, width=14, joint="curve")
        d.line([(rx + 38, ey - 10), (rx - 34, ey + 4), (rx + 38, ey + 18)], fill=ink, width=14, joint="curve")
    elif expr == "calm_smile":
        d.arc((lx - 34, ey - 14, lx + 34, ey + 26), 195, 345, fill=ink, width=14)
        d.arc((rx - 34, ey - 14, rx + 34, ey + 26), 195, 345, fill=ink, width=14)
    elif expr == "wink":
        d.ellipse((lx - 26, ey - 30, lx + 26, ey + 30), fill=ink)
        d.ellipse((lx - 12, ey - 18, lx + 2, ey - 4), fill=(255, 255, 255))
        d.arc((rx - 36, ey - 20, rx + 36, ey + 26), 195, 345, fill=ink, width=14)
    elif expr == "shocked":
        for x in (lx, rx):
            d.ellipse((x - 44, ey - 44, x + 44, ey + 44), fill=(255, 255, 255), outline=ink, width=10)
            d.ellipse((x - 16, ey - 16, x + 16, ey + 16), fill=ink)
    elif expr == "angry":
        for x in (lx, rx):
            d.ellipse((x - 32, ey - 32, x + 32, ey + 32), fill=(255, 255, 255), outline=ink, width=10)
            d.ellipse((x - 12, ey - 12, x + 12, ey + 12), fill=ink)
    else:
        for x in (lx, rx):
            d.ellipse((x - 24, ey - 28, x + 24, ey + 28), fill=ink)
            d.ellipse((x - 10, ey - 18, x + 4, ey - 4), fill=(255, 255, 255))

    # Eyebrows
    if expr in ("determined", "angry"):
        d.line([(lx - 38, ey - 60), (lx + 38, ey - 36)], fill=ink, width=16)
        d.line([(rx - 38, ey - 36), (rx + 38, ey - 60)], fill=ink, width=16)
    elif expr == "smug":
        d.line([(lx - 36, ey - 54), (lx + 36, ey - 42)], fill=ink, width=14)
        d.line([(rx - 36, ey - 40), (rx + 36, ey - 62)], fill=ink, width=14)
    elif expr in ("sad", "worried"):
        d.line([(lx - 34, ey - 38), (lx + 34, ey - 62)], fill=ink, width=14)
        d.line([(rx - 34, ey - 62), (rx + 34, ey - 38)], fill=ink, width=14)
    elif expr == "shocked":
        d.arc((lx - 42, ey - 86, lx + 42, ey - 36), 190, 350, fill=ink, width=12)
        d.arc((rx - 42, ey - 86, rx + 42, ey - 36), 190, 350, fill=ink, width=12)
    else:
        d.line([(lx - 30, ey - 54), (lx + 30, ey - 54)], fill=ink, width=12)
        d.line([(rx - 30, ey - 54), (rx + 30, ey - 54)], fill=ink, width=12)

    # Mouth
    if expr == "happy":
        d.chord((174, 286, 338, 408), 0, 180, fill=(214, 72, 82), outline=ink, width=11)
        d.rectangle((196, 344, 316, 366), fill=(255, 255, 255))
    elif expr == "smug":
        d.arc((192, 294, 346, 376), 10, 155, fill=ink, width=14)
    elif expr == "sad":
        d.arc((186, 336, 326, 424), 200, 340, fill=ink, width=14)
    elif expr in ("worried", "shocked"):
        d.ellipse((208, 316, 304, 412), fill=(62, 32, 46), outline=ink, width=12)
    elif expr == "angry":
        d.rectangle((196, 332, 316, 374), fill=(255, 255, 255), outline=ink, width=11)
    elif expr == "squint":
        d.line([(212, 348), (300, 348)], fill=ink, width=13)
    else:
        d.arc((198, 296, 314, 368), 15, 165, fill=ink, width=13)

    im.save(out_path)


def _draw_sign(out_path, bg, border, lines, text_colors=None, W=1024, H=512):
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    d.rectangle((14, 14, W - 14, H - 14), outline=border, width=16)
    n = len(lines)
    step = (H - 56) // max(1, n)
    for i, text in enumerate(lines):
        fsize = 92 if n == 1 else (78 if n == 2 else (60 if n == 3 else 48))
        font = captions.load_font(fsize)
        col = (text_colors[i] if text_colors and i < len(text_colors) else (255, 232, 56))
        cy = 28 + step * i + step // 2
        d.text((W // 2, cy), text, font=font, fill=col, anchor="mm", stroke_width=4, stroke_fill=(10, 10, 16))
    im.save(out_path)


def generate_story_textures(tex_dir):
    """Generate all expression faces and Sound Town signs into tex_dir."""
    os.makedirs(tex_dir, exist_ok=True)
    exprs = ["neutral", "happy", "smug", "sad", "worried", "shocked", "squint", "wink", "determined", "angry", "calm_smile"]
    paths = {}
    for ex in exprs:
        p = os.path.join(tex_dir, f"face_{ex}.png")
        _draw_face(ex, p)
        paths[f"face_{ex}"] = p

    signs = {
        "sign_bank_before": (
            (16, 20, 30), (242, 198, 44),
            ["SOUND BANK", "#1 CLICK   $840K", "#2 LAUGH   $490K", "#3 GRUNT   $210K", "#4 YAWN    $95K"],
            [(255, 255, 255), (255, 224, 54), (240, 244, 255), (220, 232, 248), (190, 208, 232)],
        ),
        "sign_bank_after": (
            (16, 20, 30), (242, 198, 44),
            ["SOUND BANK", "#1 ME  $1,000,000", "#2 LAUGH   $120K", "#3 CLICK      $0"],
            [(255, 255, 255), (90, 255, 130), (255, 224, 54), (255, 92, 92)],
        ),
        "sign_bank_door": (
            (28, 22, 16), (242, 198, 44),
            ["$1,000,000"],
            [(255, 226, 56)],
        ),
        "sign_party": (
            (32, 14, 62), (255, 82, 184),
            ["LAUGH'S PARTY"],
            [(255, 248, 255)],
        ),
        "sign_quiz": (
            (22, 26, 36), (220, 228, 242),
            ["GREEN   vs   MAYOR", "50  -  0"],
            [(130, 255, 165), (255, 230, 56)],
        ),
        "sign_library": (
            (248, 236, 208), (224, 172, 38),
            ["WORLD'S BIGGEST", "LIBRARY"],
            [(46, 32, 20), (206, 126, 16)],
        ),
        "sign_mall": (
            (252, 172, 212), (242, 74, 152),
            ["LAUGH MALL", "OPEN NOW!"],
            [(255, 255, 255), (255, 238, 92)],
        ),
    }
    for key, (bg, border, lines, cols) in signs.items():
        p = os.path.join(tex_dir, f"{key}.png")
        _draw_sign(p, bg, border, lines, cols)
        paths[key] = p

    # Cute original pink shop sign with our own geometric rosy-cheek smiley emblem
    mall_face_p = os.path.join(tex_dir, "sign_mall_banner.png")
    W, H = 1024, 420
    im = Image.new("RGB", (W, H), (252, 164, 210))
    d = ImageDraw.Draw(im)
    d.rectangle((14, 14, W - 14, H - 14), outline=(255, 240, 248), width=14)
    # Left title text
    f1 = captions.load_font(86)
    f2 = captions.load_font(54)
    d.text((340, 148), "LAUGH MALL", font=f1, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(196, 36, 114))
    d.text((340, 272), "NEW!  SHOPS", font=f2, fill=(255, 238, 78), anchor="mm", stroke_width=4, stroke_fill=(140, 22, 80))
    # Right cute original circular smiling mascot badge
    cx, cy, r = 805, 210, 128
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 226, 198), outline=(255, 255, 255), width=12)
    d.ellipse((cx - 88, cy + 12, cx - 44, cy + 40), fill=(252, 138, 158))
    d.ellipse((cx + 44, cy + 12, cx + 88, cy + 40), fill=(252, 138, 158))
    d.ellipse((cx - 56, cy - 42, cx - 24, cy - 6), fill=(32, 28, 42))
    d.ellipse((cx + 24, cy - 42, cx + 56, cy - 6), fill=(32, 28, 42))
    d.arc((cx - 44, cy + 4, cx + 44, cy + 66), 10, 170, fill=(32, 28, 42), width=10)
    im.save(mall_face_p)
    paths["sign_mall_banner"] = mall_face_p
    return paths
