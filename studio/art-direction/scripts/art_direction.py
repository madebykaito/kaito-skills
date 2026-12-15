#!/usr/bin/env python3
"""art-direction: check a Reel's look, share its prompt block and build boards and sheets.

  art_direction.py validate --project DIR
  art_direction.py prompts  --project DIR [--shot s01]
  art_direction.py board    --project DIR
  art_direction.py sheet    --project DIR --id c1 --images a.png [b.png ...] --traits TEXT
                            [--kind character|product] [--roles front side ...]

The look lives in DIR/look.json (shape in video-script/references/contract.md).
board renders sheets/look-board.png through headless Chrome; set CHROME to its binary.
Exit codes: 0 ok, 1 error, 2 usage, 3 refused (sheet id taken), 4 Chrome not found.
Python 3 standard library only.
"""
import argparse
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

W, H = 1080, 1920
MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
PERFECTION = ("flawless", "perfect", "stunning", "magazine quality", "creamy bokeh", "breathtaking", "ultra realistic",
              "hyperrealistic", "8k", "masterpiece", "award-winning", "beautiful")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
POS_TEXT = {"left_third": "Subject on the left third of the frame.", "right_third": "Subject on the right third of the frame.",
            "center": "Subject in the centre of the frame.", "lower_third": "Subject in the lower third of the frame.",
            "upper_third": "Subject in the upper third of the frame."}
ZONE_TEXT = {"top": "Keep the top quarter of the frame clean and calm for text.",
             "middle": "Keep a clean, calm band across the middle of the frame for text.",
             "bottom": "Keep the bottom third of the frame clean and calm for text."}


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def load(path, what):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Fail(f"{what} not found: {path}")
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read {what}: {e}")


def write_json(path, data):
    path = pathlib.Path(path)
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def project(a):
    p = pathlib.Path(a.project)
    if not p.is_dir():
        raise Fail(f"project folder not found: {p}")
    return p


def is_str(v, empty=False):
    return isinstance(v, str) and (empty or v.strip() != "")


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def luminance(hex_):
    def ch(x):
        c = int(x, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = ch(hex_[1:3]), ch(hex_[3:5]), ch(hex_[5:7])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a_, b_):
    la, lb = sorted((luminance(a_), luminance(b_)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------------------------------------------------------------- validate

def check_look(d):
    errs, warns = [], []

    def need(cond, msg):
        if not cond:
            errs.append(msg)
        return cond

    if not need(isinstance(d, dict), "look: must be an object"):
        return errs, warns
    need(d.get("version") == 1, "look.version: must be 1")
    need(is_str(d.get("brand")), "look.brand: must be a nonempty string")
    m = d.get("market")
    if need(isinstance(m, dict), "look.market: must be an object"):
        need(isinstance(m.get("category_codes"), list) and m["category_codes"] and all(is_str(x) for x in m["category_codes"]),
             "look.market.category_codes: list the category's codes from research")
        need(is_str(m.get("deliberate_break")), "look.market.deliberate_break: name the one code you break on purpose")
        pos = m.get("position")
        need(isinstance(pos, dict) and is_str(pos.get("tier")) and is_str(pos.get("promise")),
             "look.market.position: needs tier and promise")
        lt = m.get("local_truth")
        need(isinstance(lt, list) and lt and all(is_str(x) for x in lt),
             "look.market.local_truth: list real places, objects and clothes of the market")
    au = d.get("audience")
    if au is not None and need(isinstance(au, dict), "look.audience: must be an object"):
        for k in ("who", "feel", "do"):
            need(is_str(au.get(k)), f"look.audience.{k}: must be a nonempty string")
    pal = d.get("palette")
    if need(isinstance(pal, dict), "look.palette: must be an object"):
        for k in ("dominant", "secondary", "accent"):
            need(is_str(pal.get(k)) and HEX.match(pal.get(k, "")), f"look.palette.{k}: must be a hex colour such as #C8553D")
        nl = pal.get("neutrals", [])
        need(isinstance(nl, list) and all(is_str(x) and HEX.match(x) for x in nl), "look.palette.neutrals: must be a list of hex colours")
        if all(is_str(pal.get(k)) and HEX.match(pal.get(k, "")) for k in ("dominant", "accent")):
            c = contrast(pal["dominant"], pal["accent"])
            if c < 3:
                warns.append(f"accent {pal['accent']} on dominant {pal['dominant']} is {c:.2f}:1, under 3:1; the thing to act on will not stand out")
    sm = d.get("saturation_max")
    need(sm is None or (is_num(sm) and 0 <= sm <= 1), "look.saturation_max: must be 0 to 1")
    t = d.get("type")
    if need(isinstance(t, dict), "look.type: must be an object"):
        need(is_str(t.get("family")), "look.type.family: name one type family")
        sizes = [k for k in t if k.endswith("_px") or k.endswith("_size")]
        need(sorted(sizes) == ["heading_px", "support_px"], f"look.type: two sizes only, heading_px and support_px (found {', '.join(sorted(sizes)) or 'none'})")
        for k in ("heading_px", "support_px"):
            need(is_int(t.get(k)) and 12 <= t.get(k, 0) <= 400, f"look.type.{k}: must be a whole number of pixels")
        if is_int(t.get("heading_px")) and is_int(t.get("support_px")):
            need(t["heading_px"] > t["support_px"], "look.type: heading_px must be larger than support_px")
    cam = d.get("camera")
    if need(isinstance(cam, dict), "look.camera: must be an object"):
        need(is_str(cam.get("line")), "look.camera.line: name one camera, lens or film stock")
        need(cam.get("lens_mm") is None or (is_num(cam.get("lens_mm")) and cam["lens_mm"] > 0), "look.camera.lens_mm: must be a number or null")
    li = d.get("light")
    if need(isinstance(li, dict), "look.light: must be an object"):
        need(is_str(li.get("direction")), "look.light.direction: one direction, such as left")
        need(is_str(li.get("quality")), "look.light.quality: one quality, such as soft window light with a cast shadow")
    g = d.get("grade")
    if need(isinstance(g, dict), "look.grade: must be an object"):
        need(g.get("lut") is None or is_str(g.get("lut")), "look.grade.lut: must be a path or null")
        need(is_num(g.get("grain")) and 0 <= g.get("grain") <= 1, "look.grade.grain: must be 0 to 1")
        need(g.get("reference_still") is None or is_str(g.get("reference_still")), "look.grade.reference_still: must be a path or null")
    cap = d.get("caption")
    if need(isinstance(cap, dict), "look.caption: must be an object"):
        need(is_str(cap.get("font")), "look.caption.font: must name the brand typeface")
        need(is_int(cap.get("size_px")) and cap["size_px"] > 0, "look.caption.size_px: must be a whole number")
        need(is_int(cap.get("y")) and 0 <= cap["y"] <= H, "look.caption.y: must be inside 0 to 1920")
        need(is_int(cap.get("max_chars_per_line")) and 0 < cap["max_chars_per_line"] <= 42, "look.caption.max_chars_per_line: at most 42")
        need(is_int(cap.get("max_lines")) and 0 < cap["max_lines"] <= 2, "look.caption.max_lines: at most 2")
        if isinstance(t, dict) and is_str(cap.get("font")) and is_str(t.get("family")) and cap["font"] != t["family"]:
            warns.append(f"caption font {cap['font']} is not the brand family {t['family']}")
    sz = d.get("safe_zone")
    if need(isinstance(sz, dict), "look.safe_zone: must be an object"):
        top, bot, side = sz.get("top"), sz.get("bottom"), sz.get("side")
        if need(all(is_int(x) for x in (top, bot, side)), "look.safe_zone: top, bottom and side must be whole pixels"):
            need(0 <= top < bot <= H, "look.safe_zone: top and bottom must lie inside 0 to 1920 with top above bottom")
            need(0 <= side < W / 2, "look.safe_zone.side: must leave room across 1080")
            # faces and on-screen text sit between top and bottom; captions sit below, at caption.y
            if isinstance(cap, dict) and is_int(cap.get("y")) and cap["y"] < bot:
                warns.append(f"caption y {cap['y']} is above safe_zone.bottom {bot}; captions sit below the face and text band")
    st = d.get("style_text")
    if need(is_str(st), "look.style_text: must be a nonempty string"):
        need(len(st) <= 900, f"look.style_text: {len(st)} characters, at most 900")
    b = d.get("banned")
    if need(isinstance(b, list) and all(is_str(x) for x in b), "look.banned: must be a list of words"):
        low = (st or "").casefold() if is_str(st) else ""
        for w in b:
            if re.search(r"(?<!\w)" + re.escape(w.casefold()) + r"(?!\w)", low):
                errs.append(f"look.style_text: uses the banned word {w!r}")
        for w in PERFECTION:
            if w not in [x.casefold() for x in b] and re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low):
                warns.append(f"style_text uses the perfection word {w!r}; describe the real thing instead")
    return errs, warns


def load_look(p):
    look = load(p / "look.json", "look.json")
    errs, warns = check_look(look)
    return look, errs, warns


def cmd_validate(a):
    p = project(a)
    look, errs, warns = load_look(p)
    for w in warns:
        print(f"warning={w}")
    if isinstance(look.get("palette"), dict) and all(HEX.match(str(look["palette"].get(k, ""))) for k in ("dominant", "accent")):
        print(f"contrast_accent_dominant={contrast(look['palette']['dominant'], look['palette']['accent']):.2f}")
    for e in errs:
        print(f"error: {e}", file=sys.stderr)
    if errs:
        raise Fail(f"{len(errs)} problem(s) in look.json")
    print("look=ok")


# ---------------------------------------------------------------- prompts

def block_for(look, shot):
    v = shot.get("visual") or {}
    cam, light = look["camera"]["line"], look["light"]
    parts = []
    if v.get("subject_position") in POS_TEXT:
        parts.append(POS_TEXT[v["subject_position"]])
    if v.get("text_zone") in ZONE_TEXT:
        parts.append(ZONE_TEXT[v["text_zone"]])
    parts.append(f"Light: {light['quality']}, from the {light['direction']}.")
    parts.append(f"Shot on {cam}.")
    parts.append(look["style_text"].strip())
    parts.append("No text, letters, logos or watermarks in the image.")
    return " ".join(parts)


def cmd_prompts(a):
    p = project(a)
    look, errs, _ = load_look(p)
    if errs:
        for e in errs:
            print(f"error: {e}", file=sys.stderr)
        raise Fail("look.json is not valid; run validate")
    shots = load(p / "shots.json", "shots.json").get("shots") or []
    if a.shot:
        shots = [s for s in shots if s.get("id") == a.shot]
        if not shots:
            raise Fail(f"no shot {a.shot} in shots.json")
    for s in shots:
        v = s.get("visual") or {}
        print(f"shot={s.get('id')}")
        print(f"camera={look['camera']['line']}")
        print(f"light={look['light']['quality']}, from the {look['light']['direction']}")
        print(f"style_text={look['style_text']}")
        print(f"subject_position={v.get('subject_position')}")
        print(f"text_zone={v.get('text_zone')}")
        print(f"block={block_for(look, s)}")
        print("")


# ---------------------------------------------------------------- board

def find_chrome():
    """Same discovery as captions/scripts/captions.py: CHROME first, then the usual places."""
    c = os.environ.get("CHROME")
    if c:
        if os.path.exists(c) or shutil.which(c):
            return c
        raise Fail(f"CHROME={c} does not exist. Point CHROME at a Chrome or Chromium binary.", 4)
    for p in (MAC_CHROME, "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"):
        if os.path.exists(p):
            return p
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        if shutil.which(n):
            return shutil.which(n)
    home = pathlib.Path.home()
    for pat in (".cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell",
                "Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"):
        found = sorted(home.glob(pat))
        if found:
            return str(found[-1])
    raise Fail("Chrome not found. Install Google Chrome or Chromium, or set CHROME to its binary.", 4)


def board_html(look, images):
    pal = look["palette"]
    e = html.escape
    fam = e(look["type"]["family"])
    swatches = [("dominant", pal["dominant"], "about 60%", 6), ("secondary", pal["secondary"], "about 30%", 3),
                ("accent", pal["accent"], "about 10%, the thing to act on", 1)]
    sw = "".join(f'<div class="sw" style="flex:{f};background:{c}"><span>{r} {c}<br>{e(n)}</span></div>' for r, c, n, f in swatches)
    neu = "".join(f'<div class="n" style="background:{c}"><span>{c}</span></div>' for c in pal.get("neutrals", []))
    imgs = "".join(f'<img src="{pathlib.Path(i).resolve().as_uri()}" alt="">' for i in images)
    m = look["market"]
    facts = [("Camera", look["camera"]["line"]), ("Light", f"{look['light']['quality']}, from the {look['light']['direction']}"),
             ("Grade", f"LUT {look['grade'].get('lut') or 'none'}, grain {look['grade']['grain']}"),
             ("Break", m["deliberate_break"]), ("Promise", f"{m['position']['tier']}: {m['position']['promise']}"),
             ("Local truth", ", ".join(m["local_truth"])), ("Banned", ", ".join(look["banned"]) or "none")]
    rows = "".join(f"<tr><th>{e(k)}</th><td>{e(str(v))}</td></tr>" for k, v in facts)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:{pal['dominant']};color:{pal.get('neutrals', ['#111111'])[0] if pal.get('neutrals') else '#111111'}}}
body{{font-family:'{fam}','Noto Sans Bengali','Noto Sans Devanagari','Helvetica Neue',Arial,sans-serif;padding:60px;box-sizing:border-box}}
.row{{display:flex;height:260px;border-radius:12px;overflow:hidden}}
.sw{{display:flex;align-items:flex-end;padding:16px;color:#fff;font-size:22px;text-shadow:0 1px 3px rgba(0,0,0,.6)}}
.ns{{display:flex;gap:12px;margin-top:12px}} .n{{width:120px;height:60px;border-radius:8px;font-size:16px;color:#fff;padding:6px;box-sizing:border-box}}
h1{{font-size:{look['type']['heading_px']}px;margin:40px 0 8px;line-height:1.1}}
p{{font-size:{look['type']['support_px']}px;margin:0 0 24px;line-height:1.3}}
.accent{{color:{pal['accent']}}}
table{{font-size:24px;border-collapse:collapse;width:100%}} th{{text-align:left;padding:6px 16px 6px 0;vertical-align:top;white-space:nowrap}}
.imgs{{display:flex;flex-wrap:wrap;gap:12px;margin-top:24px}} .imgs img{{height:300px;border-radius:8px;object-fit:cover}}
</style></head><body>
<div class="row">{sw}</div><div class="ns">{neu}</div>
<h1>{e(look['brand'])}</h1>
<p>{e(look['type']['family'])} {look['type']['heading_px']} / {look['type']['support_px']} px. <span class="accent">{e(m['position']['promise'])}</span></p>
<table>{rows}</table>
<div class="imgs">{imgs}</div>
</body></html>"""


def next_free(path):
    if not path.exists():
        return path
    n = 2
    while True:
        cand = path.with_name(f"{path.stem}-{n}{path.suffix}")
        if not cand.exists():
            return cand
        n += 1


def cmd_board(a):
    p = project(a)
    look, errs, _ = load_look(p)
    if errs:
        for e in errs:
            print(f"error: {e}", file=sys.stderr)
        raise Fail("look.json is not valid; run validate")
    sheets = p / "sheets"
    sheets.mkdir(exist_ok=True)
    images = sorted(f for f in sheets.iterdir()
                    if f.is_file() and f.suffix.lower() in IMAGE_EXT and not f.name.startswith("look-board"))
    chrome = find_chrome()
    out = next_free(sheets / "look-board.png")
    with tempfile.TemporaryDirectory() as tmp:
        page = pathlib.Path(tmp) / "look-board.html"
        page.write_text(board_html(look, images), encoding="utf-8")
        shot = pathlib.Path(tmp) / "shot.png"
        cmd = [chrome, "--headless", "--disable-gpu", "--no-sandbox", "--no-first-run", "--disable-background-networking",
               "--disable-component-update", "--hide-scrollbars", "--force-device-scale-factor=1",
               f"--window-size={W},{H}", f"--user-data-dir={tmp}/profile", "--allow-file-access-from-files",
               "--virtual-time-budget=3000", f"--screenshot={shot}", page.as_uri()]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired as e:
            raise Fail(f"Chrome timed out after {e.timeout} seconds") from e
        except OSError as e:
            raise Fail(f"cannot run Chrome: {e}", 4) from e
        if not shot.exists() or shot.stat().st_size == 0:
            raise Fail(f"Chrome made no screenshot: {(r.stderr or r.stdout).strip()[-300:]}")
        shutil.move(str(shot), str(out))
    print(f"board={out}")
    print(f"images={len(images)}")


# ---------------------------------------------------------------- sheet

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_sheet(a):
    p = project(a)
    if not ID.match(a.id) or a.id.startswith("look-board"):
        raise Fail("--id must be lower case letters, digits, - or _ (such as c1 or packshot)", 2)
    if not a.traits.strip():
        raise Fail("--traits must describe what is visible (hair, clothes, build; or pack shape and colour)", 2)
    if a.roles and len(a.roles) != len(a.images):
        raise Fail(f"--roles has {len(a.roles)} names for {len(a.images)} images", 2)
    srcs = [pathlib.Path(x) for x in a.images]
    for s in srcs:
        if not s.is_file():
            raise Fail(f"image not found: {s}")
        if s.suffix.lower() not in IMAGE_EXT:
            raise Fail(f"{s.name}: use a PNG, JPEG or WebP image", 2)
    with open(srcs[0], "rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise Fail(f"{srcs[0].name}: the first image becomes sheets/{a.id}.png and must be a PNG")
    sheets = p / "sheets"
    sheets.mkdir(exist_ok=True)
    meta_path = sheets / f"{a.id}.json"
    dests = [sheets / f"{a.id}.png"] + [sheets / f"{a.id}-{i}{s.suffix.lower()}" for i, s in enumerate(srcs[1:], 2)]
    taken = [d for d in [meta_path] + dests if d.exists()]
    if taken:
        raise Fail(f"sheet {a.id} already exists ({taken[0].name}); pick a new id, outputs are never overwritten", 3)
    roles = a.roles or (["primary"] + ["reference"] * (len(srcs) - 1))
    images = []
    try:
        for s, d, role in zip(srcs, dests, roles):
            shutil.copyfile(s, d)
            images.append({"path": f"sheets/{d.name}", "role": role, "sha256": sha256(d), "source": s.name})
        write_json(meta_path, {"version": 1, "id": a.id, "kind": a.kind, "traits": a.traits.strip(),
                               "primary": f"sheets/{a.id}.png", "images": images})
    except BaseException:
        for d in dests:
            if d.exists():
                d.unlink()
        raise
    print(f"sheet={meta_path}")
    print(f"primary={sheets / (a.id + '.png')}")
    print(f"images={len(images)}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="art_direction.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "prompts", "board", "sheet"):
        sp = sub.add_parser(name)
        sp.add_argument("--project", required=True)
        if name == "prompts":
            sp.add_argument("--shot", help="one shot id, such as s01")
        if name == "sheet":
            sp.add_argument("--id", required=True)
            sp.add_argument("--images", nargs="+", required=True)
            sp.add_argument("--traits", required=True)
            sp.add_argument("--kind", choices=["character", "product"], default="character")
            sp.add_argument("--roles", nargs="+")
    a = ap.parse_args(argv)
    try:
        {"validate": cmd_validate, "prompts": cmd_prompts, "board": cmd_board, "sheet": cmd_sheet}[a.cmd](a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return e.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
