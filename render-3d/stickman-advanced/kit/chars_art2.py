"""chars_art2.py STORY_DIR : art round 2 (v3c, 2026-12-07) for the flat cast. Run it after chars.py.

It never touches what chars.py drew. It adds, next to each character's old parts in STORY/cast/<name>/:
  v3c_arm.png      a drawn sleeve in the costume's colour with an ink outline, one shade band and a cuff
  v3c_leg_l.png, v3c_leg_r.png   thicker legs with a real shoe
and writes STORY/cast/meta_v3c.json, which kit/studio.py reads only after use_art(round=2). That file also names, per
character, the drawn costume body from kit/art_v3b/ (body_*.png) when STORY/cast_art2.json assigns one.
In kit/art_v3b/ it derives by code (no image model): hand_mitten.png (the round resting hand) and hand_*_c.png (the
drawn hands recoloured to the head cream, so hands and heads are one colour).

STORY/cast_art2.json:
  {"bodies": {"voigt": "body_captain", "grenadier_*": ["body_soldier_a", "body_soldier_b"], ...},   a list is cycled over the group
   "sleeve": {"body_kaiser": "#f1ead9"},   optional sleeve colour per body picture or character (default: read off the picture's sides)
   "cuff": {"body_soldier_a": "#b23228"},  optional cuff colour (default: a darker tone of the sleeve)
   "legs": {"grenadier_*": "white_boots", "police_*": "boots"},   stick (default), boots or white_boots
   "body_h": 0.64}                           height of a drawn body in metres (the code-drawn bean is 0.60)
Needs only Pillow and numpy."""
import fnmatch, json, os, sys
import numpy as np
from PIL import Image
from chars import Canvas, INK, OUT_W, ARM_L, LEG_L, hexc, shade

KIT = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(KIT, "art_v3b")
CREAM = (250, 244, 231, 255)          # the head colour of the look (kit/studio.py _toon_flat_img)
LINE = OUT_W * 0.9


def draw_sleeve(path, col, cuff):
    """a sleeve seen from the front: a round shoulder, a slight bend at the elbow (it bows 2 cm toward +x, the outside of
    the right arm; the kit mirrors the left arm), a taper to the wrist, one shade band on the outside, a cuff"""
    pad = 0.08
    c = Canvas(0.22, ARM_L + pad * 2, 0.11, pad)
    L_ = ARM_L - 0.085                         # the cloth ends here; the cuff covers the rest
    bow, w0, w1, n = 0.02, 0.05, 0.038, 14
    mid = lambda t: (bow * 4 * t * (1 - t), 0.02 - t * (L_ + 0.02))
    wid = lambda t: w0 + (w1 - w0) * t
    left = [(mid(i / n)[0] - wid(i / n), mid(i / n)[1]) for i in range(n + 1)]
    right = [(mid(i / n)[0] + wid(i / n), mid(i / n)[1]) for i in range(n + 1)]
    sh = tuple(int(v * k) for v, k in zip(col[:3], (0.70, 0.68, 0.84))) + (255,)
    c.ellipse(0, 0.02, w0, w0, fill=col)                                         # the shoulder cap
    c.poly(left + right[::-1], fill=col)
    c.poly([(mid(i / n)[0] + wid(i / n) * 0.3, mid(i / n)[1]) for i in range(n + 1)] + right[::-1], fill=sh)      # the shade band, away from the light
    c.d.pieslice([c.p(-w0, 0.02 + w0), c.p(w0, 0.02 - w0)], 270, 360 + 20, fill=sh)                                # ... and on the cap's outer quarter
    c.d.arc([c.p(-w0, 0.02 + w0), c.p(w0, 0.02 - w0)], 180, 360, fill=INK, width=max(1, int(c.s(LINE))))
    c.line(left, fill=INK, width=LINE, round_cap=False); c.line(right, fill=INK, width=LINE, round_cap=False)
    y1 = -L_; y2 = -(ARM_L - 0.03)
    c.rrect(-w1 - 0.007, y2, w1 + 0.007, y1 + 0.004, 0.008, fill=cuff, outline=INK, width=LINE)
    c.save(path)
    return {"file": os.path.basename(path), "w": c.w, "h": c.h, "pivot": [c.ox, c.oy]}


def draw_leg(path, kind="stick"):
    """stick = a thin black leg with a shoe (the stick-figure leg); boots = the same leg in a black boot to the calf;
    white_boots = a soldier's white parade trouser leg with an ink outline in a black boot"""
    pad = 0.08
    c = Canvas(0.24, LEG_L + pad * 2, 0.1, pad)
    black, shoe = (26, 24, 30, 255), (22, 20, 24, 255)
    if kind == "white_boots":
        c.rrect(-0.03, -LEG_L + 0.16, 0.03, 0.01, 0.01, fill=(236, 230, 214, 255), outline=INK, width=LINE * 0.8)
        c.poly([(0.006, 0.0), (0.03, 0.0), (0.03, -LEG_L + 0.17), (0.006, -LEG_L + 0.17)], fill=(204, 196, 186, 255))       # one shade band
        c.line([(-0.03, 0.005), (-0.03, -LEG_L + 0.17)], fill=INK, width=LINE * 0.8, round_cap=False)
        c.line([(0.03, 0.005), (0.03, -LEG_L + 0.17)], fill=INK, width=LINE * 0.8, round_cap=False)
    else:
        c.line([(0, 0), (0, -LEG_L + 0.02)], fill=black, width=0.046)
    if kind in ("boots", "white_boots"):
        c.rrect(-0.04, -LEG_L + 0.015, 0.04, -LEG_L + 0.215, 0.012, fill=shoe)                       # the boot's shaft
        c.poly([(-0.04, -LEG_L + 0.215), (0.04, -LEG_L + 0.215), (0.046, -LEG_L + 0.235), (-0.046, -LEG_L + 0.235)], fill=shoe)     # a turned-over top
    if kind == "stick":         # pass 3: a brown leather shoe with an ink line (a black shoe on a black leg over a dark shadow read as "legs that end in blobs")
        c.d.pieslice([c.p(-0.045, -LEG_L + 0.07), c.p(0.125, -LEG_L - 0.07)], 180, 360, fill=(122, 78, 46, 255), outline=INK, width=max(1, int(c.s(LINE * 0.8))))
        c.line([(-0.045, -LEG_L + 0.002), (0.125, -LEG_L + 0.002)], fill=(58, 36, 24, 255), width=0.012, round_cap=False)      # the sole
    else:
        c.d.pieslice([c.p(-0.04, -LEG_L + 0.055), c.p(0.115, -LEG_L - 0.055)], 180, 360, fill=shoe)      # the foot with a flat sole, toe toward +x
    c.save(path)
    return {"file": os.path.basename(path), "w": c.w, "h": c.h, "pivot": [c.ox, c.oy]}


def mitten(path):
    """the resting hand: a plain round mitten in the head colour (no thumb, no inner marks: at figure size a curve inside
    it read as a coin)"""
    c = Canvas(0.16, 0.16, 0.08, 0.08)
    c.ellipse(0, 0, 0.05, 0.056, fill=CREAM, outline=INK, width=LINE)
    c.save(path)


def recolour_hand(src, dst, wrist="left"):
    """a drawn hand with its fill moved to the head cream; the ink lines stay. The drawings carry a short stick of arm at
    the wrist; it is cut off here (the sleeve's cuff takes its place), so the hand sits on the end of the sleeve."""
    im = Image.open(src).convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    op = a[..., 3] > 60
    if wrist == "left":
        ext = op.sum(0); thick = np.where(ext > 0.45 * ext.max())[0]
        if len(thick): a = a[:, max(0, thick[0] - 6):]
    else:                       # the wrist is at the bottom
        ext = op.sum(1); thick = np.where(ext > 0.45 * ext.max())[0]
        if len(thick): a = a[:min(a.shape[0], thick[-1] + 7)]
    lum = (a[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)) / 255.0
    t = np.clip((lum - 0.22) / 0.5, 0, 1)[..., None]
    ink = np.minimum(a[..., :3], 60.0)
    out = a.copy(); out[..., :3] = np.array(CREAM[:3], np.float32) * t + ink * (1 - t)
    Image.fromarray(out.astype(np.uint8), "RGBA").save(dst)


def side_colour(art):
    """the costume colour at the picture's sides (where the sleeves join): the median of the paint pixels there"""
    a = np.asarray(Image.open(os.path.join(ART, art + ".png")).convert("RGBA")).astype(np.float32)
    h, w, _ = a.shape
    px = []
    for x0, x1 in ((0.05, 0.2), (0.8, 0.95)):
        reg = a[int(h * 0.3):int(h * 0.6), int(w * x0):int(w * x1)].reshape(-1, 4)
        reg = reg[(reg[:, 3] > 200) & (reg[:, :3].max(1) > 55)]
        if len(reg): px.append(reg[:, :3])
    if not px: return (90, 90, 100, 255)
    m = np.median(np.concatenate(px), axis=0)
    return tuple(int(v) for v in m) + (255,)


def main():
    story = sys.argv[1]
    meta = json.load(open(os.path.join(story, "cast", "meta.json"), encoding="utf-8"))
    cfg_p = os.path.join(story, "cast_art2.json")
    cfg = json.load(open(cfg_p, encoding="utf-8")) if os.path.exists(cfg_p) else {}
    mitten(os.path.join(ART, "hand_mitten.png"))
    for k in ("open", "point", "fist", "grip", "salute", "thumb"):
        src = os.path.join(ART, f"hand_{k}.png")
        if os.path.exists(src): recolour_hand(src, os.path.join(ART, f"hand_{k}_c.png"), wrist="bottom" if k in ("open", "fist") else "left")
    names = sorted(meta["chars"])
    assign, counters = {}, {}
    for pat, art in cfg.get("bodies", {}).items():
        for n in names:
            if fnmatch.fnmatch(n, pat):
                if isinstance(art, list):
                    i = counters.get(pat, 0); counters[pat] = i + 1; assign[n] = art[i % len(art)]
                else:
                    assign[n] = art
    legs = {}
    for pat, kind in cfg.get("legs", {}).items():
        for n in names:
            if fnmatch.fnmatch(n, pat): legs[n] = kind
    out = {"chars": {}}
    for n in names:
        spec = meta["chars"][n]["spec"]; d = os.path.join(story, "cast", n)
        art = assign.get(n)
        if art and not os.path.exists(os.path.join(ART, art + ".png")):
            print("   body picture missing:", art, "for", n); art = None
        sl = cfg.get("sleeve", {}).get(n) or cfg.get("sleeve", {}).get(art or "")
        col = hexc(sl) if sl else (shade(side_colour(art), 0.9) if art else hexc(spec.get("outfit", "#3a6ea5")))      # pass 3: a step darker than the body, so a hanging arm reads against it
        cf = cfg.get("cuff", {}).get(n) or cfg.get("cuff", {}).get(art or "")
        cuff = hexc(cf) if cf else shade(col, 0.7)
        e = {"arm": draw_sleeve(os.path.join(d, "v3c_arm.png"), col, cuff),
             "leg_l": draw_leg(os.path.join(d, "v3c_leg_l.png"), legs.get(n, "stick")), "leg_r": draw_leg(os.path.join(d, "v3c_leg_r.png"), legs.get(n, "stick"))}
        if art:
            e["body"] = {"art": art, "h": float(cfg.get("body_h", 0.64)), "sink": 0.008}
        out["chars"][n] = e
    json.dump(out, open(os.path.join(story, "cast", "meta_v3c.json"), "w", encoding="utf-8"), indent=1)
    print(f"art round 2: {len(names)} characters, {sum(1 for n in names if 'body' in out['chars'][n])} with a drawn costume body")


if __name__ == "__main__":
    main()
