"""hud.py: Crisp retro pixel-font top HUD, self-drawn 16x16 pixel chestplate icons, and pixel verdict stamps.

Matches the exact top HUD layout of the pink-studio armor-test format:
  - White 5x7 bitmap pixel title with dark black outline & drop shadow (LEATHER ARMOR / IRON ARMOR / DIAMOND ARMOR)
  - Self-drawn original 16x16 pixel-art chestplate icon centered underneath (brown / silver / cyan)
  - Crisp pixel stamps: red X (FAIL), green checkmark (PASS), and X | [icon + 'or'] | checkmark (AMBIGUOUS)
  - Zero external font downloads or third-party game sprites (100% pure Pillow pixel grids).
"""
import os
from PIL import Image, ImageDraw, ImageFont

HUD_W = 1080
HUD_H = 580

# Original 5x7 crisp bitmap pixel font (A-Z, 0-9, lowercase 'or', space, punctuation)
PIXEL_GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}

# Original 16x16 pixel-art chestplate grid:
#   '.' = transparent, 'K' = dark pixel border, 'H' = highlight, 'B' = base fill, 'D' = shadow, 'A' = accent trim
CHESTPLATE_GRID = [
    "................",
    "..KKKK....KKKK..",
    ".KHHHHK..KHHHHK.",
    "KHHBBBKKKKBBBHHK",
    "KHBBBBBBBBBBBBHK",
    "KBBBBBBBBBBBBBBK",
    "KBBBBBDDDDDBBBBK",
    "KBBKBBBBBBBBKBBK",
    ".KKKBBBBBBBBKKK.",
    "...KBBBBBBBBK...",
    "...KBBDDDDDBK...",
    "...KBBBBBBBBK...",
    "...KBBAAAABBK...",
    "...KDDDDDDDDK...",
    "....KKKKKKKK....",
    "................",
]

# Crisp 15x15 pixel red X stamp
X_GRID = [
    "...............",
    ".KKK.......KKK.",
    "KHHHK.....KHHHK",
    "KHBHHK...KHHBHK",
    ".KBBHHK.KHHBBK.",
    "..KBBBHKHBBBK..",
    "...KBBBBBBBK...",
    "....KBBBBBK....",
    "...KBBBBBBBK...",
    "..KBBBDKDBBBK..",
    ".KBBDDK.KDDBBK.",
    "KBBDDK...KDDBBK",
    "KDDDK.....KDDDK",
    ".KKK.......KKK.",
    "...............",
]

# Crisp 15x15 pixel green checkmark stamp
CHECK_GRID = [
    "...............",
    "...........KKK.",
    "..........KHHHK",
    ".........KHHBHK",
    "........KHHBBK.",
    ".......KHHBBK..",
    ".KKK..KHHBBK...",
    "KHHHK.KBBBBK...",
    "KHBBHKBBBBK....",
    ".KBBBBBBBK.....",
    "..KBBBBBK......",
    "...KDDDK.......",
    "....KKK........",
    "...............",
    "...............",
]

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\ariblk.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _load_font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _hex_to_rgba(val, alpha=255):
    if isinstance(val, (tuple, list)):
        if len(val) == 3:
            return (int(val[0]), int(val[1]), int(val[2]), alpha)
        return tuple(int(c) for c in val)
    s = str(val).lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), alpha)


def _pop_scale(elapsed_s, dur_s=0.16):
    """Snappy elastic pop-in scale curve: 0.25 -> 1.12 -> 1.0."""
    if elapsed_s <= 0.0:
        return 0.0
    if elapsed_s >= dur_s:
        return 1.0
    u = elapsed_s / dur_s
    if u < 0.62:
        t = u / 0.62
        return 0.25 + (1.12 - 0.25) * (1.0 - (1.0 - t) ** 2.4)
    t = (u - 0.62) / 0.38
    return 1.12 - 0.12 * (t * t * (3.0 - 2.0 * t))


def _render_pixel_grid(grid, palette, scale=10):
    """Render an ASCII pixel grid to a sharp NEAREST-scaled RGBA Image."""
    h = len(grid)
    w = len(grid[0])
    small = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = small.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch in palette:
                px[x, y] = palette[ch]
    return small.resize((w * scale, h * scale), Image.Resampling.NEAREST)


def _render_pixel_text(text, pixel_size=11, fill=(255, 255, 255, 255), outline=(22, 16, 24, 255), shadow=(18, 12, 20, 210)):
    """Render crisp bitmap pixel text with 1-px black outline + pixel drop shadow (zero anti-aliasing)."""
    glyphs = [PIXEL_GLYPHS.get(ch, PIXEL_GLYPHS[" "]) for ch in text]
    # Total pixel width with 1-px spacing between glyphs + 2-px padding on all sides
    spacing = 1
    gw = sum(len(g[0]) for g in glyphs) + spacing * max(0, len(glyphs) - 1)
    gh = 7
    pad = 2
    W = gw + pad * 2 + 1
    H = gh + pad * 2 + 1

    # First draw pixel mask
    mask = [[False] * W for _ in range(H)]
    cx = pad
    for g in glyphs:
        for ry, row in enumerate(g):
            for rx, ch in enumerate(row):
                if ch == "1":
                    mask[pad + ry][cx + rx] = True
        cx += len(g[0]) + spacing

    small = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = small.load()

    # Pass 1: 1-px bottom-right shadow
    for y in range(H):
        for x in range(W):
            if mask[y][x] and y + 1 < H and x + 1 < W:
                px[x + 1, y + 1] = shadow
    # Pass 2: 4-connected dark pixel border (crisp retro HUD outline)
    for y in range(H):
        for x in range(W):
            if mask[y][x]:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and not mask[ny][nx]:
                        px[nx, ny] = outline
    # Pass 3: crisp white foreground pixels
    for y in range(H):
        for x in range(W):
            if mask[y][x]:
                px[x, y] = fill

    return small.resize((W * pixel_size, H * pixel_size), Image.Resampling.NEAREST)


def _draw_pixel_chestplate(base_hex, hi_hex, dark_hex, accent_hex, scale=10):
    pal = {
        "K": (20, 14, 18, 255),
        "B": _hex_to_rgba(base_hex),
        "H": _hex_to_rgba(hi_hex),
        "D": _hex_to_rgba(dark_hex),
        "A": _hex_to_rgba(accent_hex),
    }
    return _render_pixel_grid(CHESTPLATE_GRID, pal, scale=scale)


def _draw_pixel_x(scale=10):
    pal = {
        "K": (20, 12, 14, 255),
        "H": (255, 76, 76, 255),
        "B": (235, 32, 36, 255),
        "D": (175, 16, 22, 255),
    }
    return _render_pixel_grid(X_GRID, pal, scale=scale)


def _draw_pixel_check(scale=10):
    pal = {
        "K": (14, 26, 16, 255),
        "H": (132, 255, 118, 255),
        "B": (46, 226, 56, 255),
        "D": (24, 158, 34, 255),
    }
    return _render_pixel_grid(CHECK_GRID, pal, scale=scale)


def _paste_scaled(canvas, sprite, cx, cy, scale=1.0):
    if scale <= 0.02:
        return
    if abs(scale - 1.0) < 0.01:
        resized = sprite
    else:
        nw = max(4, int(round(sprite.width * scale)))
        nh = max(4, int(round(sprite.height * scale)))
        resized = sprite.resize((nw, nh), Image.Resampling.NEAREST)
    canvas.alpha_composite(resized, (int(round(cx - resized.width * 0.5)), int(round(cy - resized.height * 0.5))))


class HudRenderer:
    """Fast cached pixel-art HUD renderer matched 1:1 to orig.mp4."""

    def __init__(self, plan):
        self.plan = plan
        self.tiers = plan["tiers"]
        self.x_sprite = _draw_pixel_x(scale=16)
        self.check_sprite = _draw_pixel_check(scale=16)
        self.or_sprite = _render_pixel_text("or", pixel_size=12)
        self.titles = {}
        self.badges = {}

        for i, t in enumerate(self.tiers):
            title = t["title"].upper()
            # Auto-fit pixel scale so title sits comfortably in ~80% of 1080px width
            px_sz = 11 if len(title) <= 13 else 9
            self.titles[i] = _render_pixel_text(title, pixel_size=px_sz)
            self.badges[i] = _draw_pixel_chestplate(
                base_hex=t.get("badge_color", "#A86230"),
                hi_hex=t.get("badge_hi", "#D4884E"),
                dark_hex=t.get("badge_dark", "#6E3A18"),
                accent_hex=t.get("accent_color", "#562C12"),
                scale=17,
            )

    def _active_tier(self, t_sec):
        for i, t in enumerate(self.tiers):
            if t["start_s"] - 1e-4 <= t_sec < t["end_s"] - 1e-4:
                return i, t
        return len(self.tiers) - 1, self.tiers[-1]

    def render_strip(self, t_sec):
        """Return a 1080x580 RGBA top HUD strip for time t_sec."""
        idx, tier = self._active_tier(t_sec)
        canvas = Image.new("RGBA", (HUD_W, HUD_H), (0, 0, 0, 0))

        # Title crisp from frame 1 of each tier at y = 148
        _paste_scaled(canvas, self.titles[idx], 540, 148, 1.0)

        # Bold ~1.8x pixel chestplate icon centered underneath at y = 354
        badge_cy = 354
        verdict_s = tier.get("verdict_s")
        verdict = tier.get("verdict", "fail").lower()
        in_verdict = verdict_s is not None and t_sec >= verdict_s - 1e-4

        if in_verdict and verdict == "ambiguous":
            v_scale = _pop_scale(t_sec - verdict_s + 0.04, dur_s=0.14)
            _paste_scaled(canvas, self.badges[idx], 540, badge_cy, 1.0)
            _paste_scaled(canvas, self.or_sprite, 540, badge_cy + 6, v_scale)
            _paste_scaled(canvas, self.x_sprite, 248, badge_cy, v_scale)
            _paste_scaled(canvas, self.check_sprite, 832, badge_cy, v_scale)
        else:
            _paste_scaled(canvas, self.badges[idx], 540, badge_cy, 1.0)
            if in_verdict:
                v_scale = _pop_scale(t_sec - verdict_s + 0.04, dur_s=0.14)
                if verdict == "fail":
                    _paste_scaled(canvas, self.x_sprite, 540, badge_cy, v_scale)
                elif verdict == "pass":
                    _paste_scaled(canvas, self.check_sprite, 540, badge_cy, v_scale)

        return canvas

    def composite_on_frame(self, img_rgb, t_sec):
        """Composite the top HUD strip onto a 1080x1920 RGB PIL Image in place."""
        strip = self.render_strip(t_sec)
        top = img_rgb.crop((0, 0, HUD_W, HUD_H)).convert("RGBA")
        top.alpha_composite(strip)
        img_rgb.paste(top.convert("RGB"), (0, 0))
        return img_rgb


def generate_face_atlases(out_dir):
    """Generate crisp stylized face sprite sheets for Rory (6 expressions) and Grit (2 expressions)."""
    os.makedirs(out_dir, exist_ok=True)
    rory_path = os.path.join(out_dir, "rory_faces.png")
    grit_path = os.path.join(out_dir, "grit_faces.png")

    pw, ph = 256, 256
    skin = (232, 180, 140)
    skin_shade = (206, 150, 110)
    hair = (78, 42, 24)
    white = (252, 252, 255)
    iris = (46, 86, 124)
    pupil = (18, 22, 28)
    brow = (68, 36, 22)
    mouth_dark = (88, 42, 36)
    blush = (224, 134, 118)

    img = Image.new("RGB", (pw * 6, ph), skin)

    def draw_rory(idx, fn):
        p = Image.new("RGB", (pw, ph), skin)
        d = ImageDraw.Draw(p)
        d.rectangle([0, 0, pw, 40], fill=hair)
        d.rectangle([0, 0, 26, 76], fill=hair)
        d.rectangle([pw - 26, 0, pw, 76], fill=hair)
        d.polygon([(26, 40), (112, 40), (92, 64), (26, 56)], fill=hair)
        d.rectangle([114, 142, 142, 162], fill=skin_shade)
        d.rectangle([28, 148, 62, 166], fill=blush)
        d.rectangle([pw - 62, 148, pw - 28, 166], fill=blush)
        fn(d)
        img.paste(p, (idx * pw, 0))

    def f_calm(d):
        d.rectangle([42, 82, 102, 94], fill=brow)
        d.rectangle([154, 82, 214, 94], fill=brow)
        d.rectangle([44, 102, 102, 138], fill=white)
        d.rectangle([72, 106, 100, 136], fill=iris)
        d.rectangle([82, 114, 96, 130], fill=pupil)
        d.rectangle([154, 102, 212, 138], fill=white)
        d.rectangle([182, 106, 210, 136], fill=iris)
        d.rectangle([192, 114, 206, 130], fill=pupil)
        d.rectangle([98, 190, 158, 202], fill=mouth_dark)

    def f_nervous(d):
        d.line([(42, 84), (102, 72)], fill=brow, width=11)
        d.line([(154, 72), (214, 84)], fill=brow, width=11)
        d.rectangle([42, 98, 104, 142], fill=white)
        d.rectangle([76, 106, 102, 136], fill=iris)
        d.rectangle([86, 114, 98, 128], fill=pupil)
        d.rectangle([152, 98, 214, 142], fill=white)
        d.rectangle([186, 106, 212, 136], fill=iris)
        d.rectangle([196, 114, 208, 128], fill=pupil)
        d.rectangle([90, 186, 166, 206], fill=mouth_dark)
        d.rectangle([96, 192, 160, 200], fill=white)

    def f_shocked(d):
        d.line([(40, 74), (100, 64)], fill=brow, width=12)
        d.line([(156, 64), (216, 74)], fill=brow, width=12)
        d.rectangle([38, 92, 106, 148], fill=white)
        d.rectangle([68, 110, 92, 132], fill=pupil)
        d.rectangle([150, 92, 218, 148], fill=white)
        d.rectangle([180, 110, 204, 132], fill=pupil)
        d.rounded_rectangle([96, 178, 160, 224], radius=14, fill=mouth_dark)

    def f_dizzy(d):
        d.line([(44, 78), (100, 88)], fill=brow, width=11)
        d.line([(156, 88), (212, 78)], fill=brow, width=11)
        for cx in (72, 184):
            d.line([(cx - 24, 100), (cx + 24, 144)], fill=pupil, width=12)
            d.line([(cx + 24, 100), (cx - 24, 144)], fill=pupil, width=12)
        pts = [(84, 198), (104, 186), (128, 202), (152, 186), (172, 198)]
        d.line(pts, fill=mouth_dark, width=11, joint="curve")

    def f_smug(d):
        d.line([(44, 84), (102, 92)], fill=brow, width=11)
        d.line([(154, 92), (212, 80)], fill=brow, width=11)
        d.rectangle([44, 108, 102, 136], fill=white)
        d.rectangle([70, 110, 96, 134], fill=iris)
        d.rectangle([80, 116, 92, 128], fill=pupil)
        d.rectangle([154, 108, 212, 136], fill=white)
        d.rectangle([180, 110, 206, 134], fill=iris)
        d.rectangle([190, 116, 202, 128], fill=pupil)
        d.line([(94, 196), (132, 198), (168, 182)], fill=mouth_dark, width=11, joint="curve")

    def f_confused(d):
        d.line([(42, 86), (102, 76)], fill=brow, width=11)
        d.line([(154, 82), (214, 90)], fill=brow, width=11)
        d.rectangle([44, 100, 102, 142], fill=white)
        d.rectangle([62, 120, 88, 140], fill=iris)
        d.rectangle([70, 126, 82, 138], fill=pupil)
        d.rectangle([154, 100, 212, 142], fill=white)
        d.rectangle([172, 120, 198, 140], fill=iris)
        d.rectangle([180, 126, 192, 138], fill=pupil)
        d.rounded_rectangle([110, 188, 146, 212], radius=8, fill=mouth_dark)

    for i, fn in enumerate((f_calm, f_nervous, f_shocked, f_dizzy, f_smug, f_confused)):
        draw_rory(i, fn)
    img.save(rory_path)

    g_skin = (208, 164, 126)
    g_shade = (182, 136, 98)
    g_brow = (52, 44, 38)
    g_img = Image.new("RGB", (pw * 2, ph), g_skin)

    def draw_grit(idx, squinting=True):
        p = Image.new("RGB", (pw, ph), g_skin)
        d = ImageDraw.Draw(p)
        d.rectangle([0, 0, pw, 32], fill=(48, 54, 64))
        d.rectangle([116, 140, 140, 162], fill=g_shade)
        if squinting:
            d.line([(42, 88), (104, 98)], fill=g_brow, width=12)
            d.line([(152, 98), (214, 88)], fill=g_brow, width=12)
            d.rectangle([44, 106, 102, 132], fill=white)
            d.rectangle([48, 110, 74, 130], fill=(42, 48, 56))
            d.rectangle([154, 106, 212, 132], fill=white)
            d.rectangle([158, 110, 184, 130], fill=(42, 48, 56))
            d.rectangle([98, 190, 158, 200], fill=(78, 46, 36))
        else:
            d.rectangle([42, 84, 102, 94], fill=g_brow)
            d.rectangle([154, 84, 214, 94], fill=g_brow)
            d.rectangle([44, 102, 102, 136], fill=white)
            d.rectangle([50, 108, 76, 132], fill=(42, 48, 56))
            d.rectangle([154, 102, 212, 136], fill=white)
            d.rectangle([160, 108, 186, 132], fill=(42, 48, 56))
            d.rectangle([102, 192, 154, 200], fill=(78, 46, 36))
        g_img.paste(p, (idx * pw, 0))

    draw_grit(0, True)
    draw_grit(1, False)
    g_img.save(grit_path)
    return rory_path, grit_path
