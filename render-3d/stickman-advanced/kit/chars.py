"""chars.py STORY_DIR : draws the flat 2D cast from STORY_DIR/cast.json into STORY_DIR/cast/<name>/ (PNG parts + meta.json).

Every character is a set of transparent PNG parts that studio.py stands up in the 3D set as camera-facing cut-outs:
  head.png (head + hair + hat), face_<expression>_<0|1>.png (1 = mouth open), body.png, arm.png, leg_l.png / leg_r.png
Plus gags/ (steam, sweat, question, exclaim, zzz, stars, sparkle, heart) shared by everyone.

cast.json:
{
  "chars": {
    "sergeant": {"outfit": "#b8322a", "trim": "#f2c14e", "hat": "shako", "hair": "short", "hair_color": "#4a2f1b",
                 "extras": ["cross_straps", "buttons", "belt"], "facial": "mustache", "height": 1.0},
    "mayor":    {"outfit": "#2d3e66", "hat": "top_hat", "extras": ["vest", "bowtie"], "facial": "beard"}
  },
  "crowd": {"count": 8, "seed": 3, "hats": ["flat_cap", "bowler", "none"], "outfits": ["#7a4b2a", "#3f6e4f", "#8c6f3c"]},
  "groups": {"rifleman": {"count": 12, "seed": 2, "base": {"outfit": "#2f4a2f", "hat": "shako", "extras": ["cross_straps", "belt"]},
                          "vary": {"hair_color": ["#3b2a1e", "#6b4423", "#a8743c"], "facial": ["none", "mustache", "stubble"]}}}
}
groups: a uniformed team (soldiers, workers, a choir) named rifleman_01, rifleman_02, ... Each copies "base" and picks a
random value from every list in "vary".
Options:
  hat:    none flat_cap bowler top_hat shako crown hard_hat police_cap chef beret helmet tricorn straw_hat headscarf
  hair:   none short side_part spiky curly bun long ponytail     hair_color: any colour
  facial: none mustache beard stubble       glasses: true/false
  extras: buttons belt cross_straps vest tie bowtie apron lab_coat sash collar badge epaulettes dress stripes
  height: body scale (1.0 = adult, 0.75 = child)
Expressions drawn for everyone: neutral happy grin smug angry shocked worried sad laugh sleep determined
The style is the 2.5D stick-figure look: big white round head with a thin black outline, small black face,
a bean-shaped body in one strong colour, thin black limbs. All designs here are original."""
import json, math, os, random, sys, zlib
from PIL import Image, ImageDraw, ImageFilter

PPM = 1000            # pixels per metre in the parts
SS = 2                # supersampling factor
INK = (22, 20, 24, 255)
WHITE = (250, 249, 245, 255)
EXPR = ["neutral", "happy", "grin", "smug", "angry", "shocked", "worried", "sad", "laugh", "sleep", "determined", "whistle", "dizzy"]

# body proportions in metres (height 1.0)
HEAD_D = 0.60
BODY_W, BODY_H = 0.44, 0.60
LEG_L = 0.56
ARM_L = 0.44
LIMB_W = 0.032
OUT_W = 0.0125        # outline width (v2: 0.0075 -> 0.0125: about 7 px at 2 m through a 15 mm lens; the format draws about 8)


def hexc(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def shade(c, k):
    """k < 1 darker, k > 1 lighter"""
    if k < 1:
        return tuple(int(v * k) for v in c[:3]) + (c[3],)
    return tuple(int(v + (255 - v) * (k - 1)) for v in c[:3]) + (c[3],)


class Canvas:
    """a supersampled RGBA canvas in metres; origin at (ox, oy) metres from the top-left, y up"""

    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.im = Image.new("RGBA", (int(w * PPM * SS), int(h * PPM * SS)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y):
        return ((self.ox + x) * PPM * SS, (self.oy - y) * PPM * SS)

    def s(self, v):
        return v * PPM * SS

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, width=0.0):
        a = self.p(cx - rx, cy + ry); b = self.p(cx + rx, cy - ry)
        self.d.ellipse([a, b], fill=fill, outline=outline, width=max(0, int(self.s(width))))

    def poly(self, pts, fill=None, outline=None, width=0.0):
        P = [self.p(x, y) for x, y in pts]
        self.d.polygon(P, fill=fill)
        if outline and width > 0:
            self.d.line(P + [P[0]], fill=outline, width=int(self.s(width)), joint="curve")

    def line(self, pts, fill=INK, width=LIMB_W, round_cap=True):
        P = [self.p(x, y) for x, y in pts]
        wpx = int(self.s(width))
        self.d.line(P, fill=fill, width=wpx, joint="curve")
        if round_cap:
            r = wpx / 2
            for x, y in (P[0], P[-1]):
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def arc(self, cx, cy, rx, ry, a0, a1, width, fill=INK):
        """a0, a1 in degrees, 0 = right, counter-clockwise (y up)"""
        n = 24
        pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.line(pts, fill=fill, width=width)

    def rrect(self, x0, y0, x1, y1, r, fill=None, outline=None, width=0.0):
        a = self.p(x0, y1); b = self.p(x1, y0)
        self.d.rounded_rectangle([a, b], radius=self.s(r), fill=fill, outline=outline, width=max(0, int(self.s(width))))

    def save(self, path):
        im = self.im.resize((int(self.w * PPM), int(self.h * PPM)), Image.LANCZOS)
        im.save(path)
        return im.size


# ------------------------------------------------------------------ head, hair, hats

def draw_hair_back(c, spec, R):
    hc = hexc(spec.get("hair_color", "#3b2a1e"))
    hair = spec.get("hair", "short")
    if hair == "long":
        c.rrect(-R * 1.02, -R * 0.95, R * 1.02, R * 0.4, R * 0.5, fill=hc, outline=INK, width=OUT_W)
    if hair == "ponytail":
        c.ellipse(-R * 1.0, R * 0.05, R * 0.28, R * 0.5, fill=hc, outline=INK, width=OUT_W)
    if hair == "bun":
        c.ellipse(-R * 0.25, R * 1.05, R * 0.3, R * 0.26, fill=hc, outline=INK, width=OUT_W)


def draw_hair_front(c, spec, R, hat):
    hc = hexc(spec.get("hair_color", "#3b2a1e"))
    hair = spec.get("hair", "short")
    if hair in ("none", None) or hat in ("crown_full",):
        return
    if hair in ("short", "side_part", "bun", "ponytail", "long"):
        # a cap of hair over the top and back of the head; the fringe curves down toward the back (-x)
        pts = []
        for i in range(25):
            a = math.radians(205 - 160 * i / 24)
            pts.append((R * 1.02 * math.cos(a), R * 1.02 * math.sin(a)))
        drop = 0.1 if hair == "side_part" else 0.0
        for i in range(13):
            u = i / 12
            x = R * (0.72 - 1.62 * u)
            y = R * (0.70 - drop - 0.42 * u * u) - R * 0.08 * math.sin(math.pi * u)
            pts.append((x, y))
        if hair == "long":
            pts += [(-R * 1.0, -R * 0.25)]
        c.poly(pts, fill=hc, outline=INK, width=OUT_W)
    elif hair == "spiky":
        pts = []
        for i in range(9):
            a = math.radians(195 - 170 * i / 8)
            r = R * (1.22 if i % 2 else 0.98)
            pts.append((r * math.cos(a), r * math.sin(a)))
        pts += [(R * 0.7, R * 0.55), (0, R * 0.62), (-R * 0.8, R * 0.3)]
        c.poly(pts, fill=hc, outline=INK, width=OUT_W)
    elif hair == "curly":
        for i in range(9):
            a = math.radians(200 - 165 * i / 8)
            c.ellipse(R * 0.92 * math.cos(a), R * 0.92 * math.sin(a), R * 0.24, R * 0.24, fill=hc, outline=INK, width=OUT_W)
        c.ellipse(0, R * 0.78, R * 0.6, R * 0.25, fill=hc)


def draw_hat(c, spec, R):
    hat = spec.get("hat", "none")
    col = hexc(spec.get("hat_color", {"flat_cap": "#6b5b4b", "bowler": "#26262b", "top_hat": "#1f1f24", "shako": "#1e2a44",
                                       "crown": "#e8b730", "hard_hat": "#f0b429", "police_cap": "#1f2d4d", "chef": "#ffffff",
                                       "beret": "#b33a3a", "helmet": "#6c7a63", "tricorn": "#2b2420", "straw_hat": "#e3c27a",
                                       "headscarf": "#c25b4a"}.get(hat, "#333333")))
    trim = hexc(spec.get("trim", "#f2c14e"))
    O = dict(outline=INK, width=OUT_W)
    if hat == "flat_cap":
        c.poly([(-R * 0.95, R * 0.45), (-R * 0.8, R * 0.95), (R * 0.2, R * 1.12), (R * 0.95, R * 0.85), (R * 1.35, R * 0.55), (R * 0.9, R * 0.5)], fill=col, **O)
        for k in range(4):
            x = -R * 0.6 + k * R * 0.38
            c.line([(x, R * 0.55), (x + R * 0.12, R * 1.0)], fill=shade(col, 0.75), width=0.012)
    elif hat == "bowler":
        c.ellipse(0, R * 0.62, R * 1.15, R * 0.16, fill=col, **O)
        c.poly([(-R * 0.8, R * 0.66), (-R * 0.75, R * 1.05), (-R * 0.45, R * 1.32), (R * 0.45, R * 1.32), (R * 0.75, R * 1.05), (R * 0.8, R * 0.66)], fill=col, **O)
        c.line([(-R * 0.7, R * 0.78), (R * 0.7, R * 0.78)], fill=shade(col, 1.6), width=0.02)
    elif hat == "top_hat":
        c.ellipse(0, R * 0.66, R * 1.2, R * 0.15, fill=col, **O)
        c.rrect(-R * 0.68, R * 0.66, R * 0.68, R * 1.85, R * 0.06, fill=col, **O)
        c.rrect(-R * 0.68, R * 0.74, R * 0.68, R * 0.98, 0.01, fill=hexc(spec.get("band", "#7a1f1f")))
    elif hat == "shako":
        c.rrect(-R * 0.62, R * 0.6, R * 0.62, R * 1.7, R * 0.08, fill=col, **O)
        c.rrect(-R * 0.62, R * 1.55, R * 0.62, R * 1.7, R * 0.05, fill=trim)
        c.ellipse(R * 0.0, R * 1.12, R * 0.2, R * 0.22, fill=trim, **O)
        c.ellipse(0, R * 1.95, R * 0.17, R * 0.3, fill=hexc(spec.get("plume", "#f4f1ea")), **O)
        c.poly([(-R * 0.1, R * 0.6), (R * 1.05, R * 0.52), (R * 0.95, R * 0.7), (-R * 0.1, R * 0.74)], fill=shade(col, 0.6), **O)
    elif hat == "crown":
        pts = [(-R * 0.75, R * 0.62), (-R * 0.85, R * 1.35), (-R * 0.45, R * 1.0), (0, R * 1.5), (R * 0.45, R * 1.0), (R * 0.85, R * 1.35), (R * 0.75, R * 0.62)]
        c.poly(pts, fill=col, **O)
        for x in (-R * 0.4, 0, R * 0.4):
            c.ellipse(x, R * 0.78, R * 0.09, R * 0.09, fill=hexc("#c0392b"), **O)
    elif hat == "crown_v3":          # v3 pass 3: an imperial crown (velvet cap, arches with pearls, a jewelled band, an orb and cross)
        gold = hexc(spec.get("hat_color", "#e2b43a")); dk = shade(gold, 0.74); lt = shade(gold, 1.22)
        dome = [(R * 0.76 * math.cos(math.radians(a)), R * 0.8 + R * 0.84 * math.sin(math.radians(a))) for a in range(180, -1, -12)]
        c.poly(dome, fill=hexc("#b3262e"), **O)
        c.poly([(R * 0.5 * math.cos(math.radians(a)), R * 0.8 + R * 0.84 * math.sin(math.radians(a))) for a in range(180, -1, -12)], fill=hexc("#8f1c26"))
        for sx in (-1, 0, 1):
            arch = [(sx * R * 0.56 * math.cos(math.radians(a)), R * 0.84 + R * 0.8 * math.sin(math.radians(a))) for a in range(0, 91, 10)]
            c.line(arch, fill=INK, width=0.05); c.line(arch, fill=gold, width=0.03)
            for a in (25, 50, 72):
                if sx == 0 and a != 50: continue
                px, py = sx * R * 0.56 * math.cos(math.radians(a)), R * 0.84 + R * 0.8 * math.sin(math.radians(a))
                c.ellipse(px, py if sx else R * 1.3, R * 0.06, R * 0.06, fill=hexc("#f6f1e4"), outline=INK, width=OUT_W * 0.5)
        for x in (-R * 0.6, -R * 0.2, R * 0.2, R * 0.6):
            c.poly([(x - R * 0.12, R * 0.84), (x, R * 1.1), (x + R * 0.12, R * 0.84)], fill=gold, **O)
            c.ellipse(x, R * 1.12, R * 0.055, R * 0.055, fill=hexc("#f6f1e4"), outline=INK, width=OUT_W * 0.5)
        c.rrect(-R * 0.84, R * 0.54, R * 0.84, R * 0.88, R * 0.05, fill=gold, **O)
        c.rrect(-R * 0.78, R * 0.58, R * 0.78, R * 0.655, 0.005, fill=dk)
        c.line([(-R * 0.74, R * 0.835), (R * 0.74, R * 0.835)], fill=lt, width=0.014)
        for x, jc in ((-R * 0.6, "#c0392b"), (-R * 0.3, "#2f6fb8"), (0, "#c0392b"), (R * 0.3, "#2f8a4a"), (R * 0.6, "#c0392b")):
            c.ellipse(x, R * 0.735, R * 0.075, R * 0.085, fill=hexc(jc), outline=INK, width=OUT_W * 0.6)
            c.ellipse(x - R * 0.02, R * 0.76, R * 0.022, R * 0.026, fill=hexc("#ffffff"))
        c.ellipse(0, R * 1.74, R * 0.1, R * 0.1, fill=gold, **O)
        for seg in ([(0, R * 1.84), (0, R * 2.1)], [(-R * 0.1, R * 1.99), (R * 0.1, R * 1.99)]):
            c.line(seg, fill=INK, width=0.052, round_cap=False); c.line(seg, fill=gold, width=0.03, round_cap=False)
    elif hat == "hard_hat":
        c.poly([(-R * 1.1, R * 0.5), (R * 1.15, R * 0.5), (R * 1.15, R * 0.62), (-R * 1.1, R * 0.62)], fill=col, **O)
        c.arc(0, R * 0.6, R * 0.9, R * 0.65, 0, 180, 0.012)
        c.d.pieslice([c.p(-R * 0.9, R * 1.25), c.p(R * 0.9, R * -0.05)], 180, 360, fill=col, outline=INK, width=int(c.s(OUT_W)))
        c.line([(0, R * 0.62), (0, R * 1.22)], fill=shade(col, 0.8), width=0.03)
    elif hat == "police_cap":
        c.rrect(-R * 0.85, R * 0.62, R * 0.85, R * 1.25, R * 0.25, fill=col, **O)
        c.poly([(-R * 0.1, R * 0.62), (R * 1.15, R * 0.5), (R * 1.0, R * 0.7)], fill=hexc("#111111"), **O)
        c.ellipse(0, R * 0.95, R * 0.15, R * 0.15, fill=trim, **O)
    elif hat == "chef":
        c.rrect(-R * 0.6, R * 0.6, R * 0.6, R * 1.1, R * 0.05, fill=col, **O)
        for x, y in ((-R * 0.5, R * 1.3), (0, R * 1.5), (R * 0.5, R * 1.3)):
            c.ellipse(x, y, R * 0.42, R * 0.38, fill=col, **O)
        c.rrect(-R * 0.58, R * 0.62, R * 0.58, R * 1.08, R * 0.04, fill=col)
    elif hat == "beret":
        c.ellipse(-R * 0.1, R * 0.82, R * 1.0, R * 0.35, fill=col, **O)
        c.line([(0, R * 1.15), (R * 0.08, R * 1.3)], width=0.02)
    elif hat == "helmet":
        c.d.pieslice([c.p(-R * 1.05, R * 1.5), c.p(R * 1.05, R * -0.4)], 180, 360, fill=col, outline=INK, width=int(c.s(OUT_W)))
        c.line([(-R * 1.15, R * 0.55), (R * 1.15, R * 0.55)], fill=shade(col, 0.7), width=0.035)
    elif hat == "tricorn":
        c.poly([(-R * 1.25, R * 0.75), (-R * 0.6, R * 0.55), (R * 0.6, R * 0.55), (R * 1.25, R * 0.75), (R * 0.7, R * 1.3), (-R * 0.7, R * 1.3)], fill=col, **O)
        c.line([(-R * 1.15, R * 0.78), (R * 1.15, R * 0.78)], fill=trim, width=0.012)
    elif hat == "straw_hat":
        c.ellipse(0, R * 0.62, R * 1.5, R * 0.2, fill=col, **O)
        c.rrect(-R * 0.65, R * 0.62, R * 0.65, R * 1.15, R * 0.2, fill=col, **O)
        c.rrect(-R * 0.65, R * 0.66, R * 0.65, R * 0.82, 0.01, fill=hexc("#8e3b2f"))
    elif hat == "headscarf":
        pts = []
        for i in range(25):
            a = math.radians(205 - 180 * i / 24)
            pts.append((R * 1.06 * math.cos(a), R * 1.06 * math.sin(a)))
        pts += [(R * 0.6, R * 0.45), (-R * 0.6, R * 0.45)]
        c.poly(pts, fill=col, **O)
        c.ellipse(-R * 0.95, R * 0.1, R * 0.16, R * 0.16, fill=col, **O)


def head_canvas(spec):
    R = HEAD_D / 2
    top = {"top_hat": 2.2, "shako": 2.6, "chef": 2.1, "crown": 1.8, "crown_v3": 2.4}.get(spec.get("hat"), 1.6) * R
    return Canvas(R * 3.4, R * 1.1 + top, R * 1.7, top)


def draw_head(path, spec):
    R = HEAD_D / 2
    c = head_canvas(spec)
    draw_hair_back(c, spec, R)
    c.ellipse(0, 0, R, R, fill=WHITE, outline=INK, width=OUT_W)
    # a soft shade on the side away from the light, to read as a ball in 3D (kept very light: the style is flat)
    sh = Image.new("RGBA", c.im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    a = c.p(-R * 1.05, R * 0.2); b = c.p(-R * 0.15, -R * 1.1)
    sd.ellipse([a, b], fill=(120, 120, 140, 34))
    sh = sh.filter(ImageFilter.GaussianBlur(c.s(R * 0.12)))
    mask = Image.new("L", c.im.size, 0); ImageDraw.Draw(mask).ellipse([c.p(-R + OUT_W, R - OUT_W), c.p(R - OUT_W, -R + OUT_W)], fill=255)
    c.im.paste(Image.alpha_composite(c.im, sh), (0, 0), mask)
    draw_hair_front(c, spec, R, spec.get("hat"))
    draw_hat(c, spec, R)
    size = c.save(path)
    return {"w": c.w, "h": c.h, "pivot": [c.ox, c.oy - 0.0]}   # pivot = head centre, metres from top-left


# ------------------------------------------------------------------ faces

def draw_face(path, spec, expr, mouth_open):
    R = HEAD_D / 2
    c = head_canvas(spec)
    fx = R * 0.16              # the face is turned a little toward +x (the way the character faces)
    ex, ey = R * 0.30, R * 0.12
    eyes = [(fx - ex, ey), (fx + ex, ey)]
    lw = 0.016
    er = R * 0.075

    def dot_eyes(ry=1.25):
        for x, y in eyes:
            c.ellipse(x, y, er, er * ry, fill=INK)

    def ring_eyes(scale=1.0):
        for x, y in eyes:
            c.ellipse(x, y, R * 0.17 * scale, R * 0.17 * scale, fill=WHITE, outline=INK, width=0.011)
            c.ellipse(x + R * 0.03, y, R * 0.055, R * 0.055, fill=INK)

    def brows(kind):
        for i, (x, y) in enumerate(eyes):
            s = -1 if i == 0 else 1
            by = y + R * 0.27
            if kind == "flat":
                c.line([(x - R * 0.12, by), (x + R * 0.12, by)], width=0.02)
            elif kind == "up":
                c.line([(x - R * 0.12, by + R * 0.04), (x + R * 0.12, by + R * 0.08)], width=0.02)
            elif kind == "angry":     # low toward the middle
                c.line([(x - s * R * 0.14, by + R * 0.06), (x + s * R * 0.1, by - R * 0.06)], width=0.026)
            elif kind == "worried":   # high toward the middle
                c.line([(x - s * R * 0.14, by - R * 0.04), (x + s * R * 0.1, by + R * 0.07)], width=0.02)
            elif kind == "raised":
                if i == 1:
                    c.arc(x, by + R * 0.02, R * 0.13, R * 0.08, 20, 160, 0.02)
                else:
                    c.line([(x - R * 0.12, by - R * 0.02), (x + R * 0.12, by - R * 0.02)], width=0.02)

    mx, my = fx, -R * 0.36
    # eyes and brows
    if expr in ("neutral", "determined"):
        dot_eyes(); brows("flat" if expr == "neutral" else "angry")
    elif expr == "happy":
        dot_eyes(); brows("up")
    elif expr == "grin":
        for x, y in eyes: c.arc(x, y - R * 0.04, R * 0.1, R * 0.09, 20, 160, lw)
        brows("up")
    elif expr == "smug":
        for x, y in eyes:
            c.ellipse(x, y - R * 0.02, er * 1.2, er * 0.9, fill=INK)
            c.line([(x - R * 0.12, y + R * 0.04), (x + R * 0.12, y + R * 0.04)], width=0.018)
        brows("raised")
    elif expr == "angry":
        dot_eyes(1.0); brows("angry")
    elif expr == "shocked":
        ring_eyes(); brows("up")
    elif expr == "worried":
        dot_eyes(); brows("worried")
    elif expr == "sad":
        dot_eyes(1.0); brows("worried")
    elif expr == "laugh":
        for i, (x, y) in enumerate(eyes):
            s = 1 if i == 0 else -1
            c.line([(x - s * R * 0.1, y + R * 0.08), (x + s * R * 0.06, y), (x - s * R * 0.1, y - R * 0.08)], width=lw)
        brows("up")
    elif expr == "sleep":
        for x, y in eyes: c.arc(x, y + R * 0.02, R * 0.1, R * 0.07, 200, 340, lw)
    # facial hair and glasses go on every face so they never vanish when the face swaps
    facial = spec.get("facial", "none")
    hc = hexc(spec.get("hair_color", "#3b2a1e"))
    if False:
        pass
    elif facial == "beard":
        # a chin beard that follows the lower edge of the head, with room for the mouth
        pts = []
        for i in range(19):
            a = math.radians(195 + 150 * i / 18)
            pts.append((R * 1.0 * math.cos(a), R * 1.0 * math.sin(a)))
        for i in range(13):
            u = i / 12
            pts.append((R * (0.97 - 1.94 * u), -R * 0.25 - R * 0.28 * math.sin(math.pi * u)))
        c.poly(pts, fill=hc, outline=INK, width=OUT_W)
    elif facial == "stubble":
        rnd = random.Random(zlib.crc32(spec.get("_name", "x").encode()) & 0xffff)
        for _ in range(60):
            a = rnd.uniform(math.radians(200), math.radians(340)); r = rnd.uniform(R * 0.55, R * 0.9)
            c.ellipse(fx * 0.5 + r * math.cos(a), r * math.sin(a), 0.003, 0.003, fill=(90, 90, 100, 255))
    if spec.get("glasses"):
        for x, y in eyes:
            c.ellipse(x, y, R * 0.19, R * 0.19, outline=INK, width=0.01)
        c.line([(eyes[0][0] + R * 0.19, ey), (eyes[1][0] - R * 0.19, ey)], width=0.01)
    # mouth
    mouth_dark = (70, 22, 28, 255)
    tongue = (214, 96, 104, 255)
    if mouth_open and expr != "sleep":
        if expr in ("grin", "laugh", "happy"):
            w = R * (0.34 if expr != "laugh" else 0.42)
            c.d.chord([c.p(mx - w, my + R * 0.14), c.p(mx + w, my - R * 0.3)], 0, 180, fill=mouth_dark, outline=INK, width=int(c.s(0.013)))
            c.ellipse(mx, my - R * 0.17, w * 0.5, R * 0.07, fill=tongue)
        elif expr == "shocked":
            c.ellipse(mx, my - R * 0.04, R * 0.14, R * 0.2, fill=mouth_dark, outline=INK, width=0.013)
        elif expr == "angry":
            c.rrect(mx - R * 0.26, my - R * 0.2, mx + R * 0.26, my + R * 0.04, R * 0.05, fill=mouth_dark, outline=INK, width=0.013)
            c.rrect(mx - R * 0.22, my - R * 0.03, mx + R * 0.22, my + R * 0.02, 0.003, fill=WHITE)
        else:
            c.ellipse(mx, my - R * 0.04, R * 0.16, R * 0.12, fill=mouth_dark, outline=INK, width=0.013)
            c.ellipse(mx, my - R * 0.1, R * 0.08, R * 0.04, fill=tongue)
    else:
        if expr in ("neutral", "determined"):
            c.line([(mx - R * 0.14, my), (mx + R * 0.14, my)], width=lw)
        elif expr == "happy":
            c.arc(mx, my + R * 0.08, R * 0.2, R * 0.14, 200, 340, lw)
        elif expr in ("grin", "laugh"):
            w = R * 0.32
            c.d.chord([c.p(mx - w, my + R * 0.12), c.p(mx + w, my - R * 0.24)], 0, 180, fill=WHITE, outline=INK, width=int(c.s(0.013)))
            c.line([(mx - w * 0.95, my - R * 0.01), (mx + w * 0.95, my - R * 0.01)], width=0.008)
        elif expr == "smug":
            c.line([(mx - R * 0.14, my - R * 0.02), (mx + R * 0.06, my - R * 0.02), (mx + R * 0.18, my + R * 0.06)], width=lw)
        elif expr == "angry":
            c.rrect(mx - R * 0.24, my - R * 0.14, mx + R * 0.24, my + R * 0.04, R * 0.04, fill=WHITE, outline=INK, width=0.012)
            c.line([(mx - R * 0.22, my - R * 0.05), (mx + R * 0.22, my - R * 0.05)], width=0.007)
            for k in (-1, 0, 1):
                c.line([(mx + k * R * 0.09, my - R * 0.13), (mx + k * R * 0.09, my + R * 0.03)], width=0.006)
        elif expr == "shocked":
            c.ellipse(mx, my - R * 0.02, R * 0.09, R * 0.11, fill=mouth_dark, outline=INK, width=0.012)
        elif expr in ("worried",):
            pts = [(mx - R * 0.18 + R * 0.36 * i / 8, my + R * 0.03 * math.sin(i * 1.6)) for i in range(9)]
            c.line(pts, width=lw)
        elif expr == "sad":
            c.arc(mx, my - R * 0.1, R * 0.17, R * 0.1, 20, 160, lw)
        elif expr == "sleep":
            c.ellipse(mx, my, R * 0.05, R * 0.05, fill=INK)
        elif expr == "whistle":
            c.ellipse(mx + R * 0.04, my - R * 0.02, R * 0.07, R * 0.08, fill=(70, 22, 28, 255), outline=INK, width=0.012)
        elif expr == "dizzy":
            pts = [(mx - R * 0.18 + R * 0.36 * i / 8, my + R * 0.04 * math.sin(i * 1.9)) for i in range(9)]
            c.line(pts, width=lw)
    facial = spec.get("facial", "none")
    if facial == "mustache":
        for s in (-1, 1):
            c.d.chord([c.p(mx + s * R * 0.02 - R * 0.17, my + R * 0.2), c.p(mx + s * R * 0.02 + R * 0.17, my + R * 0.02)], 0, 180, fill=hc, outline=INK, width=int(c.s(0.01)))
    c.save(path)


# ------------------------------------------------------------------ body and limbs

def draw_body(path, spec):
    col = hexc(spec.get("outfit", "#3a6ea5"))
    trim = hexc(spec.get("trim", "#f2c14e"))
    ex = set(spec.get("extras", []))
    dress = "dress" in ex
    W, H = BODY_W, BODY_H
    c = Canvas(W + 0.12, H + 0.08, (W + 0.12) / 2, H + 0.04)
    O = dict(outline=INK, width=OUT_W)
    if dress:
        pts = []
        for i in range(13):
            a = math.radians(180 - 180 * i / 12)
            pts.append((W * 0.36 * math.cos(a), H * 0.82 + W * 0.36 * math.sin(a) * 0.5))
        pts += [(W * 0.62, 0.02), (-W * 0.62, 0.02)]
        c.poly(pts, fill=col, **O)
    else:
        c.rrect(-W / 2, 0, W / 2, H, W * 0.42, fill=col, **O)
    if "folds" in ex:         # v3: two soft creases in the cloth
        fc = shade(col, 0.74)
        c.line([(W * 0.2, H * 0.5), (W * 0.27, H * 0.3), (W * 0.24, H * 0.1)], fill=fc, width=0.012)
        c.line([(-W * 0.3, H * 0.42), (-W * 0.33, H * 0.22)], fill=fc, width=0.012)
    if "mantle" in ex:        # v3: a royal mantle over the uniform: red cloth, an ermine collar, ermine edges down the front
        mc = hexc(spec.get("mantle_color", "#9b1c26")); er = hexc("#f6f1e6")
        c.rrect(-W / 2, 0, W / 2, H, W * 0.42, fill=mc, **O)
        c.poly([(-W * 0.17, H * 0.82), (W * 0.17, H * 0.82), (W * 0.25, H * 0.1), (-W * 0.25, H * 0.1)], fill=col)
        for s in (-1, 1):
            c.line([(s * W * 0.17, H * 0.82), (s * W * 0.25, H * 0.1)], fill=er, width=0.04)
            for k in range(4):
                t = 0.16 + k * 0.24
                c.ellipse(s * W * (0.17 + 0.08 * t), H * (0.82 - 0.72 * t), 0.006, 0.011, fill=INK)
        c.poly([(-W * 0.26, H * 0.97), (W * 0.26, H * 0.97), (W * 0.47, H * 0.78), (W * 0.3, H * 0.7), (0, H * 0.8), (-W * 0.3, H * 0.7), (-W * 0.47, H * 0.78)], fill=er, **O)
        for k in range(6):
            c.ellipse(-W * 0.32 + k * W * 0.128, H * (0.83 + (0.035 if k in (0, 5) else 0.06 if k in (1, 4) else 0.075)), 0.006, 0.012, fill=INK)
    if "lab_coat" in ex:
        c.rrect(-W / 2, 0, W / 2, H, W * 0.42, fill=hexc("#f4f4f2"), **O)
        c.poly([(-W * 0.12, H * 0.98), (W * 0.12, H * 0.98), (0, H * 0.5)], fill=col)
        c.line([(-W * 0.12, H * 0.98), (0, H * 0.5), (W * 0.12, H * 0.98)], width=0.008)
        c.line([(0, H * 0.5), (0, H * 0.05)], width=0.008)
    if "vest" in ex:
        vc = hexc(spec.get("vest_color", "#f1ede4"))
        c.poly([(-W * 0.16, H * 0.97), (W * 0.16, H * 0.97), (W * 0.12, H * 0.2), (-W * 0.12, H * 0.2)], fill=vc)
        c.line([(-W * 0.16, H * 0.97), (-W * 0.05, H * 0.45), (-W * 0.12, H * 0.2)], width=0.008)
        c.line([(W * 0.16, H * 0.97), (W * 0.05, H * 0.45), (W * 0.12, H * 0.2)], width=0.008)
    if "apron" in ex:
        c.rrect(-W * 0.34, 0.02, W * 0.34, H * 0.72, W * 0.12, fill=hexc(spec.get("apron_color", "#efe9dc")), **O)
        c.line([(-W * 0.3, H * 0.72), (-W * 0.2, H * 0.98)], width=0.01); c.line([(W * 0.3, H * 0.72), (W * 0.2, H * 0.98)], width=0.01)
    if "stripes" in ex:
        for k in range(4):
            y = H * (0.2 + k * 0.17)
            c.line([(-W * 0.47, y), (W * 0.47, y)], fill=shade(col, 0.72), width=0.03, round_cap=False)
    if "cross_straps" in ex:
        sc = hexc(spec.get("strap_color", "#f4f1ea"))
        c.line([(-W * 0.38, H * 0.9), (W * 0.32, H * 0.15)], fill=sc, width=0.045, round_cap=False)
        c.line([(W * 0.38, H * 0.9), (-W * 0.32, H * 0.15)], fill=sc, width=0.045, round_cap=False)
        c.ellipse(0, H * 0.53, 0.035, 0.035, fill=trim, **O)
    if "sash" in ex:
        c.line([(-W * 0.4, H * 0.88), (W * 0.42, H * 0.18)], fill=trim, width=0.06, round_cap=False)
    if "belt" in ex:
        c.line([(-W * 0.49, H * 0.2), (W * 0.49, H * 0.2)], fill=hexc(spec.get("belt_color", "#2b2420")), width=0.04, round_cap=False)
        c.rrect(-0.03, H * 0.2 - 0.03, 0.03, H * 0.2 + 0.03, 0.005, fill=trim, **O)
    if "buttons" in ex:
        for k in range(4):
            c.ellipse(W * 0.06, H * (0.32 + k * 0.15), 0.014, 0.014, fill=trim, outline=INK, width=0.004)
    if "buttons2" in ex:      # v3: a double-breasted tunic
        bc = hexc(spec.get("button_color", "#d9b04a"))
        for k in range(4):
            for s in (-1, 1):
                c.ellipse(s * W * 0.1, H * (0.34 + k * 0.14), 0.013, 0.013, fill=bc, outline=INK, width=0.004)
    if "medals" in ex:        # v3: three medals on ribbons
        for k, mcol in enumerate(("#d4a23c", "#c8c8d0", "#d4a23c")):
            x = -W * (0.13 - k * 0.065); y = H * 0.56
            c.line([(x, y + 0.05), (x, y + 0.012)], fill=hexc(("#b8322a", "#f1e9d6", "#2f6a3a")[k]), width=0.016, round_cap=False)
            c.ellipse(x, y, 0.016, 0.016, fill=hexc(mcol), outline=INK, width=0.004)
    if "collar" in ex or "tie" in ex or "bowtie" in ex:
        c.poly([(-W * 0.2, H * 0.99), (0, H * 0.86), (W * 0.2, H * 0.99)], fill=hexc(spec.get("collar_color", "#f7f5ef")), **O)
    if "tie" in ex:
        tc = hexc(spec.get("tie_color", "#9b2d30"))
        c.poly([(-0.02, H * 0.88), (0.02, H * 0.88), (0.035, H * 0.45), (0, H * 0.38), (-0.035, H * 0.45)], fill=tc, **O)
    if "bowtie" in ex:
        tc = hexc(spec.get("tie_color", "#1d1d22"))
        c.poly([(0, H * 0.88), (-0.07, H * 0.93), (-0.07, H * 0.82)], fill=tc, **O); c.poly([(0, H * 0.88), (0.07, H * 0.93), (0.07, H * 0.82)], fill=tc, **O)
    if "badge" in ex:
        c.poly([(W * 0.2, H * 0.72), (W * 0.26, H * 0.62), (W * 0.2, H * 0.55), (W * 0.14, H * 0.62)], fill=trim, **O)
    if "epaulettes" in ex:
        for s in (-1, 1):
            c.rrect(s * W * 0.5 - 0.05, H * 0.86, s * W * 0.5 + 0.05, H * 0.93, 0.02, fill=trim, **O)
    c.save(path)
    return {"w": c.w, "h": c.h, "pivot": [c.ox, c.oy]}   # pivot = bottom centre of the body


def draw_limb(path, length, shoe=None, hand=True):
    """a vertical black limb, pivot at the top centre; shoe = 'r' or 'l' adds a small shoe pointing that way"""
    pad = 0.08
    c = Canvas(0.2, length + pad * 2, 0.1, pad)
    c.line([(0, 0), (0, -length)], width=LIMB_W)
    if shoe:
        s = 1 if shoe == "r" else -1
        c.ellipse(s * 0.035, -length - 0.005, 0.055, 0.03, fill=INK)
    elif hand:
        c.ellipse(0, -length, 0.03, 0.03, fill=INK)
    c.save(path)
    return {"w": c.w, "h": c.h, "pivot": [c.ox, c.oy]}


# ------------------------------------------------------------------ gags

def gags(folder):
    os.makedirs(folder, exist_ok=True)
    out = {}
    # steam: two puffs, drawn for the right side (mirror for the left)
    c = Canvas(0.5, 0.4, 0.05, 0.35)
    for x, y, r in ((0.05, 0.05, 0.08), (0.16, 0.12, 0.1), (0.3, 0.1, 0.09), (0.38, 0.2, 0.07), (0.22, 0.24, 0.08)):
        c.ellipse(x, y - 0.1, r, r * 0.9, fill=(250, 250, 252, 255), outline=(150, 150, 160, 255), width=0.008)
    out["steam"] = c.save(os.path.join(folder, "steam.png"))
    c = Canvas(0.14, 0.22, 0.07, 0.04)
    c.poly([(0, 0), (0.05, -0.1), (0.045, -0.14), (0, -0.17), (-0.045, -0.14), (-0.05, -0.1)], fill=(120, 200, 255, 255), outline=INK, width=0.008)
    out["sweat"] = c.save(os.path.join(folder, "sweat.png"))
    for name, txt in (("question", "?"), ("exclaim", "!")):
        c = Canvas(0.3, 0.42, 0.15, 0.4)
        if txt == "?":
            c.arc(0, 0.25, 0.08, 0.08, -60, 180, 0.04, fill=(250, 210, 60, 255)); c.line([(0.04, 0.18), (0, 0.12), (0, 0.08)], width=0.04, fill=(250, 210, 60, 255))
            c.ellipse(0, -0.01, 0.025, 0.025, fill=(250, 210, 60, 255))
        else:
            c.line([(0, 0.32), (0, 0.1)], width=0.05, fill=(240, 70, 60, 255)); c.ellipse(0, 0.0, 0.03, 0.03, fill=(240, 70, 60, 255))
        out[name] = c.save(os.path.join(folder, name + ".png"))
    c = Canvas(0.4, 0.45, 0.05, 0.42)
    for x, y, s in ((0.0, 0.0, 0.08), (0.13, 0.13, 0.11), (0.28, 0.28, 0.14)):
        c.line([(x, y + s), (x + s, y + s), (x, y), (x + s, y)], width=0.018, fill=(240, 240, 255, 255), round_cap=True)
    out["zzz"] = c.save(os.path.join(folder, "zzz.png"))
    c = Canvas(0.6, 0.25, 0.3, 0.2)
    for k in range(5):
        a = k / 5 * 2 * math.pi
        x, y = 0.22 * math.cos(a), 0.06 * math.sin(a)
        pts = [(x + 0.04 * math.cos(math.pi / 2 + j * math.pi / 5) * (1 if j % 2 == 0 else 0.45), y + 0.04 * math.sin(math.pi / 2 + j * math.pi / 5) * (1 if j % 2 == 0 else 0.45)) for j in range(10)]
        c.poly(pts, fill=(255, 220, 70, 255), outline=INK, width=0.006)
    out["stars"] = c.save(os.path.join(folder, "stars.png"))
    c = Canvas(0.3, 0.3, 0.15, 0.15)
    for s in (1, 0.45):
        pts = [(0.12 * s * math.cos(j * math.pi / 4) * (1 if j % 2 == 0 else 0.25), 0.12 * s * math.sin(j * math.pi / 4) * (1 if j % 2 == 0 else 0.25)) for j in range(8)]
        c.poly(pts, fill=(255, 250, 220, 255))
    out["sparkle"] = c.save(os.path.join(folder, "sparkle.png"))
    c = Canvas(0.3, 0.28, 0.15, 0.2)
    c.ellipse(-0.05, 0.0, 0.06, 0.06, fill=(235, 60, 80, 255)); c.ellipse(0.05, 0.0, 0.06, 0.06, fill=(235, 60, 80, 255))
    c.poly([(-0.105, -0.02), (0.105, -0.02), (0, -0.14)], fill=(235, 60, 80, 255))
    out["heart"] = c.save(os.path.join(folder, "heart.png"))
    c = Canvas(0.42, 0.42, 0.06, 0.38)
    for (x, y, s2) in ((0.0, 0.05, 1.0), (0.2, 0.18, 0.8)):
        c.ellipse(x, y, 0.045 * s2, 0.035 * s2, fill=INK)
        c.line([(x + 0.04 * s2, y + 0.005), (x + 0.04 * s2, y + 0.16 * s2)], width=0.014)
        c.line([(x + 0.04 * s2, y + 0.16 * s2), (x + 0.1 * s2, y + 0.12 * s2)], width=0.014)
    out["notes"] = c.save(os.path.join(folder, "notes.png"))
    c = Canvas(0.26, 0.26, 0.13, 0.13)
    red = (226, 50, 50, 255)
    for a in (45, 135, 225, 315):
        ra = math.radians(a)
        c.arc(0.075 * math.cos(ra), 0.075 * math.sin(ra), 0.05, 0.05, a + 100, a + 260, 0.022, fill=red)
    out["cross"] = c.save(os.path.join(folder, "cross.png"))
    return {k: {"w": v[0] / PPM, "h": v[1] / PPM} for k, v in out.items()}


# ------------------------------------------------------------------ main

def crowd_specs(cfg):
    rnd = random.Random(cfg.get("seed", 1))
    hats = cfg.get("hats", ["none", "flat_cap", "bowler", "straw_hat", "beret", "headscarf"])
    outfits = cfg.get("outfits", ["#7a4b2a", "#3f6e4f", "#8c6f3c", "#5b4a7a", "#a0522d", "#2f5d7c", "#8e3b46", "#6b7b3a"])
    hairs = ["short", "side_part", "spiky", "curly", "bun", "none", "long", "ponytail"]
    hair_cols = ["#3b2a1e", "#6b4423", "#1f1a17", "#a8743c", "#8a8a8a", "#c9a26b"]
    extras_pool = [["buttons"], ["belt"], ["vest"], ["apron"], ["collar", "tie"], ["stripes"], ["dress"], []]
    out = {}
    for i in range(int(cfg.get("count", 0))):
        out[f"crowd_{i + 1:02d}"] = {"outfit": rnd.choice(outfits), "hat": rnd.choice(hats), "hair": rnd.choice(hairs),
                                 "hair_color": rnd.choice(hair_cols), "extras": rnd.choice(extras_pool),
                                 "facial": rnd.choice(["none", "none", "mustache", "beard", "none"]),
                                 "height": rnd.choice([1.0, 1.0, 0.96, 1.04, 0.92]), "trim": "#d9b45a"}
    return out


def main():
    story = sys.argv[1]
    cfg = json.load(open(os.path.join(story, "cast.json"), encoding="utf-8"))
    chars = dict(cfg.get("chars", {}))
    chars.update(crowd_specs(cfg.get("crowd", {})))
    for gname, g in cfg.get("groups", {}).items():
        rg = random.Random(g.get("seed", 1))
        for i in range(int(g.get("count", 1))):
            sp = dict(g.get("base", {}))
            for k, opts in g.get("vary", {}).items():
                sp[k] = rg.choice(opts)
            chars[f"{gname}_{i + 1:02d}"] = sp
    root = os.path.join(story, "cast")
    os.makedirs(root, exist_ok=True)
    meta = {"ppm": PPM, "head_d": HEAD_D, "body": [BODY_W, BODY_H], "leg": LEG_L, "arm": ARM_L, "chars": {}}
    meta["gags"] = gags(os.path.join(root, "gags"))
    for name, spec in chars.items():
        spec = dict(spec); spec["_name"] = name
        d = os.path.join(root, name); os.makedirs(d, exist_ok=True)
        m = {"height": float(spec.get("height", 1.0)), "spec": {k: v for k, v in spec.items() if not k.startswith("_")}}
        m["head"] = draw_head(os.path.join(d, "head.png"), spec)
        for e in EXPR:
            for mo in (0, 1):
                draw_face(os.path.join(d, f"face_{e}_{mo}.png"), spec, e, mo)
        m["body"] = draw_body(os.path.join(d, "body.png"), spec)
        m["arm"] = draw_limb(os.path.join(d, "arm.png"), ARM_L)
        m["leg_r"] = draw_limb(os.path.join(d, "leg_r.png"), LEG_L, shoe="r")
        m["leg_l"] = draw_limb(os.path.join(d, "leg_l.png"), LEG_L, shoe="r")
        meta["chars"][name] = m
        print("drew", name)
    json.dump(meta, open(os.path.join(root, "meta.json"), "w"), indent=1)
    # a line-up sheet to look at
    tiles = []
    for name in list(chars)[:14]:
        d = os.path.join(root, name)
        H = 2.0
        sheet = Image.new("RGBA", (int(1.0 * PPM / 2), int(H * PPM / 2)), (205, 215, 225, 255))
        k = 0.5
        def put(img, x, y):
            im = Image.open(os.path.join(d, img)); im = im.resize((int(im.width * k), int(im.height * k)))
            sheet.alpha_composite(im, (int(x), int(y)))
        mm = meta["chars"][name]
        cx = sheet.width / 2; ground = sheet.height - 20
        hip = ground - LEG_L * PPM * k
        put("leg_l.png", cx - 0.07 * PPM * k - mm["leg_l"]["pivot"][0] * PPM * k, hip - mm["leg_l"]["pivot"][1] * PPM * k)
        put("leg_r.png", cx + 0.07 * PPM * k - mm["leg_r"]["pivot"][0] * PPM * k, hip - mm["leg_r"]["pivot"][1] * PPM * k)
        by = hip + 0.04 * PPM * k
        put("body.png", cx - mm["body"]["pivot"][0] * PPM * k, by - mm["body"]["pivot"][1] * PPM * k)
        hy = by - (BODY_H - 0.02 + HEAD_D * 0.42) * PPM * k
        put("head.png", cx - mm["head"]["pivot"][0] * PPM * k, hy - mm["head"]["pivot"][1] * PPM * k)
        put("face_grin_0.png", cx - mm["head"]["pivot"][0] * PPM * k, hy - mm["head"]["pivot"][1] * PPM * k)
        tiles.append(sheet)
    if tiles:
        W = sum(t.width for t in tiles)
        out = Image.new("RGBA", (W, tiles[0].height), (255, 255, 255, 255)); x = 0
        for t in tiles:
            out.alpha_composite(t, (x, 0)); x += t.width
        out.convert("RGB").save(os.path.join(root, "lineup.jpg"), quality=90)
        print("line-up:", os.path.join(root, "lineup.jpg"))


if __name__ == "__main__":
    main()
