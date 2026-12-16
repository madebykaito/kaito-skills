"""captions.py: Centered one-word LIME-YELLOW gradient captions with thick black outline + gold coin pops.

Matched to the vertical blocky 3D rule-world story Short format:
  - One spoken word at a time from words.json, centered horizontally at ~60% height
  - Bright LIME-YELLOW top-to-bottom gradient (#E6F24A -> #F7E23A) with thick black outline (10 px)
  - Keeps money tokens ($1, $3, $6, $9, $0, $200) directly from words.json
  - Glossy 3D-shaded gold $ coins (+$1), white starburst counters ($1/$3/$6), giant $9 coin,
    desaturated silver $0 fail pop, and +$200 / $1,000,000 coin showers synced to shot timings.
"""
import math
import os
import re
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\ariblk.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\impact.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def clean_words(raw_words):
    """Keep exact spoken words & currency tokens from words.json (strip trailing commas/periods; keep ? ! $)."""
    out = []
    for item in raw_words:
        tok = str(item["word"]).strip()
        t0 = float(item["start"])
        t1 = float(item["end"])
        m = re.match(r"^([^A-Za-z0-9$]*)(.*?)([.,?!:;]*)$", tok)
        core = m.group(2) if m else tok
        trail = m.group(3) if m else ""
        clean = core + (trail if trail in ("?", "!") else "")
        if clean:
            out.append({"word": clean, "start": t0, "end": t1})
    return out


class CaptionOverlay:
    def __init__(self, raw_words, pops=None):
        self.words = clean_words(raw_words)
        self.pops = pops or []
        self.font_word = load_font(104)
        self.font_word_pop = load_font(112)
        self.font_pop = load_font(68)
        self.font_pop_big = load_font(84)
        self.font_coin = load_font(50)
        self._word_cache = {}

    def active_word(self, t_sec):
        for w in self.words:
            if w["start"] - 0.015 <= t_sec <= w["end"] + 0.035:
                return w
        return None

    def _draw_outlined_text(self, draw, xy, text, font, fill, stroke_w=10, shadow_off=6):
        x, y = xy
        draw.text(
            (x + shadow_off, y + shadow_off),
            text,
            font=font,
            fill=(0, 0, 0, 195),
            anchor="mm",
            stroke_width=stroke_w,
            stroke_fill=(0, 0, 0, 195),
        )
        draw.text(
            (x, y),
            text,
            font=font,
            fill=fill,
            anchor="mm",
            stroke_width=stroke_w,
            stroke_fill=(0, 0, 0, 255),
        )

    def _render_gradient_word(self, text, pop=False):
        """Render one centered word with exact lime-yellow (#E6F24A -> #F7E23A) vertical gradient & thick black stroke."""
        key = (text, pop)
        if key in self._word_cache:
            return self._word_cache[key]

        font = self.font_word_pop if pop else self.font_word
        stroke_w = 11
        shadow_off = 6
        W, H = 980, 220
        cx, cy = W // 2, H // 2

        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(canvas)
        # Drop shadow + heavy black stroke
        d.text((cx + shadow_off, cy + shadow_off), text, font=font, fill=(0, 0, 0, 195), anchor="mm",
               stroke_width=stroke_w, stroke_fill=(0, 0, 0, 195))
        d.text((cx, cy), text, font=font, fill=(0, 0, 0, 255), anchor="mm",
               stroke_width=stroke_w, stroke_fill=(0, 0, 0, 255))

        # Interior glyph alpha mask (stroke_width=0)
        mask = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(mask)
        dm.text((cx, cy), text, font=font, fill=255, anchor="mm")
        bbox = mask.getbbox()
        if bbox:
            y0, y1 = bbox[1], max(bbox[1] + 1, bbox[3])
            grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(grad)
            c_top = (230, 242, 74)   # #E6F24A lime-yellow top
            c_bot = (247, 226, 58)   # #F7E23A warm yellow bottom
            for y in range(y0, y1 + 1):
                u = (y - y0) / float(y1 - y0)
                r = int(c_top[0] + (c_bot[0] - c_top[0]) * u)
                g = int(c_top[1] + (c_bot[1] - c_top[1]) * u)
                b = int(c_top[2] + (c_bot[2] - c_top[2]) * u)
                gd.line([(bbox[0], y), (bbox[2], y)], fill=(r, g, b, 255))
            grad.putalpha(mask)
            canvas.alpha_composite(grad)

        self._word_cache[key] = canvas
        return canvas

    def _draw_gold_coin(self, draw, cx, cy, r, alpha=255):
        draw.ellipse((cx - r - 4, cy - r + 5, cx + r + 4, cy + r + 9), fill=(110, 62, 4, int(alpha * 0.65)))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 206, 36, alpha), outline=(172, 108, 8, alpha), width=max(4, r // 8))
        ir = int(r * 0.78)
        draw.ellipse((cx - ir, cy - ir, cx + ir, cy + ir), fill=(255, 224, 72, alpha), outline=(255, 246, 175, alpha), width=max(2, r // 16))
        f_sz = max(24, int(r * 1.15))
        draw.text((cx, cy - 2), "$", font=load_font(f_sz), fill=(166, 98, 6, alpha), anchor="mm")

    def _draw_starburst(self, draw, cx, cy, r_outer, r_inner, points=8, fill=(255, 255, 255, 245)):
        pts = []
        for i in range(points * 2):
            ang = math.pi * i / points - math.pi / 2
            r = r_outer if i % 2 == 0 else r_inner
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        draw.polygon(pts, fill=fill, outline=(255, 226, 68, 255))

    def _draw_pop(self, overlay, pop, t_sec):
        t0, t1 = float(pop["start"]), float(pop["end"])
        if not (t0 <= t_sec <= t1):
            return
        u = (t_sec - t0) / max(0.05, t1 - t0)
        ease = 1.0 - (1.0 - min(1.0, u * 1.4)) ** 3
        alpha = int(255 * (1.0 if u < 0.80 else max(0.0, (1.0 - u) / 0.20)))
        cx = int(pop.get("x", 540))
        cy = int(pop.get("y", 420) - ease * 75)
        label = str(pop.get("text", "+$1"))
        kind = pop.get("kind", "coin")
        draw = ImageDraw.Draw(overlay, "RGBA")

        if kind == "starburst":
            # Radiant warm gold/yellow starburst (no white blob) + gold coin + +$1 ONLY (no duplicate $3 caption!)
            sc = 0.76 + 0.30 * math.sin(min(1.0, u * 2.2) * math.pi * 0.5)
            self._draw_starburst(draw, cx, cy + 28, int(152 * sc), int(58 * sc), points=10, fill=(255, 218, 48, min(230, alpha)))
            self._draw_gold_coin(draw, cx, cy + 26, int(44 * sc), alpha)
            self._draw_outlined_text(draw, (cx + 138, cy + 26), "+$1", self.font_pop, (255, 232, 64, alpha), stroke_w=7, shadow_off=4)
        elif kind == "giant_coin":
            self._draw_gold_coin(draw, cx + 170, cy + 88, 92, alpha)
            self._draw_outlined_text(draw, (cx, cy - 30), label, self.font_pop_big, (255, 224, 54, alpha), stroke_w=8, shadow_off=5)
        elif kind == "fail":
            r = 54
            draw.ellipse((cx - 120 - r, cy - r, cx - 120 + r, cy + r), fill=(176, 180, 190, alpha), outline=(52, 56, 66, alpha), width=7)
            draw.text((cx - 120, cy), "$", font=load_font(58), fill=(96, 102, 114, alpha), anchor="mm")
            self._draw_outlined_text(draw, (cx + 35, cy - 22), label, self.font_pop_big, (255, 84, 88, alpha), stroke_w=8, shadow_off=5)
        elif kind == "shower":
            offsets = [(-175, 42), (-90, -28), (0, -60), (92, -24), (175, 46), (-45, 36), (52, 32)]
            for idx, (ox, oy) in enumerate(offsets):
                px = cx + ox
                py = cy + oy - int(20 * math.sin(u * math.pi + idx))
                self._draw_gold_coin(draw, px, py, 36, alpha)
            self._draw_outlined_text(draw, (cx, cy - 104), label, self.font_pop_big, (255, 230, 52, alpha), stroke_w=9, shadow_off=5)
        else:
            self._draw_gold_coin(draw, cx - 88, cy, 44, alpha)
            self._draw_outlined_text(draw, (cx + 36, cy), label, self.font_pop, (255, 232, 54, alpha), stroke_w=7, shadow_off=4)

    def composite_on_frame(self, im: Image.Image, t_sec: float) -> Image.Image:
        overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        for pop in self.pops:
            self._draw_pop(overlay, pop, t_sec)
        w = self.active_word(t_sec)
        if w:
            age = max(0.0, t_sec - w["start"])
            sprite = self._render_gradient_word(w["word"], pop=(age < 0.055))
            # Centered horizontally, sitting at ~60% of frame height
            cx = im.width // 2
            cy = int(im.height * 0.60)
            overlay.alpha_composite(sprite, (cx - sprite.width // 2, cy - sprite.height // 2))
        im.paste(overlay, (0, 0), overlay)
        return im
