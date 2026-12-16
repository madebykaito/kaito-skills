#!/usr/bin/env python3
"""post-kit: turn one post's slides or text into files ready to publish, with no image or video model.

Slides are HTML drawn by a headless Chromium-family browser at the exact pixel size of the channel. Text posts are
checked against the channel's limits. Works on one post folder of a campaign (posts/<id>/).
Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 4 browser not found, 5 checked and failed.
"""
import argparse
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys

SIZES = {"carousel": (1080, 1350), "quote": (1080, 1080), "story": (1080, 1920)}
MAX_SLIDES = {"carousel": 10, "quote": 1, "story": 5}
WORDS = {"kicker": 6, "title": 14, "body": 40, "note": 12}   # a slide is read in about three seconds
TEXT_LIMITS = {"x": 280, "threads": 500, "bluesky": 300, "linkedin": 3000, "instagram": 2200, "tiktok": 2200,
               "youtube": 5000, "facebook": 2000}
HASHTAG_MAX = 5
LOOK = {"bg": "#f4efe6", "ink": "#16130f", "accent": "#b4471f", "muted": "#6b6257",
        "font": "'Iowan Old Style', 'Palatino Linotype', Georgia, serif", "font_small": "-apple-system, 'Helvetica Neue', Arial, sans-serif"}
COLOR = re.compile(r"^#[0-9a-fA-F]{3,8}$")
BROWSERS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

PAGE = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{n}</title><style>
html, body {{ margin: 0; width: {w}px; height: {h}px; overflow: hidden; }}
body {{ background: {bg}; color: {ink}; font-family: {font}; display: flex; flex-direction: column;
  box-sizing: border-box; padding: {pad}px; }}
.kicker {{ font: 600 {s_small}px/1.2 {font_small}; letter-spacing: .08em; text-transform: uppercase; color: {accent}; }}
.main {{ flex: 1; display: flex; flex-direction: column; justify-content: center; }}
.title {{ font-size: {s_title}px; line-height: 1.04; font-weight: 700; letter-spacing: -.02em; margin: 0; text-wrap: pretty; }}
.body {{ font-size: {s_body}px; line-height: 1.32; margin: {gap}px 0 0; text-wrap: pretty; }}
.foot {{ display: flex; justify-content: space-between; align-items: baseline; font: 500 {s_small}px/1.2 {font_small}; color: {muted}; }}
.rule {{ height: 6px; width: 96px; background: {accent}; margin: 0 0 {gap}px; }}
</style></head><body>
<div class="kicker">{kicker}</div>
<div class="main">{rule}<h1 class="title">{title}</h1>{body}</div>
<div class="foot"><span>{note}</span><span>{count}</span></div>
</body></html>
"""


def die(code, text):
    sys.stderr.write("error: %s\n" % text)
    sys.exit(code)


def read_json(path, missing=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return missing
    except ValueError as e:
        die(1, "%s: %s" % (path, e))


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def post_of(a):
    d = os.path.abspath(a.post)
    post = read_json(os.path.join(d, "post.json"))
    if post is None:
        die(1, "%s is not a post folder (no post.json)" % d)
    return d, post


def look_of(d):
    """Brand colours and fonts: the campaign's assets/brand/look.json over the defaults. Bad values are refused."""
    look = dict(LOOK)
    path = os.path.join(d, "..", "..", "assets", "brand", "look.json")
    for key, value in (read_json(path, {}) or {}).items():
        if key not in LOOK:
            continue
        if key in ("bg", "ink", "accent", "muted") and not COLOR.match(str(value)):
            die(1, "assets/brand/look.json: %s must be a hex colour" % key)
        if key.startswith("font") and re.search(r"[;{}<>]", str(value)):
            die(1, "assets/brand/look.json: %s is not a font list" % key)
        look[key] = str(value)
    return look


def words(text):
    return len(str(text or "").split())


def check_slides(d, post):
    data = read_json(os.path.join(d, "work", "slides.json"))
    if data is None:
        return None, ["work/slides.json is missing"]
    bad, template = [], data.get("template")
    if template not in SIZES:
        return data, ["work/slides.json: template must be one of %s" % ", ".join(SIZES)]
    slides = data.get("slides")
    if not isinstance(slides, list) or not slides:
        return data, ["work/slides.json: slides must be a nonempty list"]
    if template == "carousel" and len(slides) < 2:
        bad.append("a carousel holds 2 slides at least")
    if len(slides) > MAX_SLIDES[template]:
        bad.append("%d slides, a %s holds %d at most" % (len(slides), template, MAX_SLIDES[template]))
    for i, s in enumerate(slides):
        if not isinstance(s, dict) or not str(s.get("title") or "").strip():
            bad.append("slide %d: needs a title" % (i + 1))
            continue
        for key, limit in WORDS.items():
            if words(s.get(key)) > limit:
                bad.append("slide %d: %s is %d words, %d at most" % (i + 1, key, words(s.get(key)), limit))
    hook = str(post.get("hook") or "").strip()
    first = slides[0] if isinstance(slides[0], dict) else {}
    if hook and hook.lower() not in (str(first.get("title") or "") + " " + str(first.get("body") or "")).lower():
        bad.append("slide 1 must carry the post's hook word for word: %s" % hook[:60])
    cta = str(post.get("cta") or "").strip()
    last = slides[-1] if isinstance(slides[-1], dict) else {}
    if template == "carousel" and cta and cta.lower() not in " ".join(str(last.get(k) or "") for k in ("title", "body", "note")).lower():
        bad.append("the last slide must carry the post's call to action word for word: %s" % cta[:60])
    return data, bad


def check_caption(post):
    bad, channel = [], str(post.get("channel") or "")
    caption = str(post.get("caption") or "").strip()
    tags = post.get("hashtags") or []
    if not caption:
        bad.append("post.json: caption is empty")
    limit = TEXT_LIMITS.get(channel.split("-")[0])
    full = caption_text(post)
    if limit and len(full) > limit:
        bad.append("caption with hashtags is %d characters, %s takes %d" % (len(full), channel, limit))
    if len(tags) > HASHTAG_MAX:
        bad.append("%d hashtags, %d at most" % (len(tags), HASHTAG_MAX))
    for t in tags:
        if not re.match(r"^#?\w+$", str(t), re.UNICODE):
            bad.append("hashtag %r is not one word" % t)
    return bad


def caption_text(post):
    tags = " ".join(t if str(t).startswith("#") else "#%s" % t for t in post.get("hashtags") or [])
    return (str(post.get("caption") or "").strip() + ("\n\n" + tags if tags else "")).strip()


def find_browser():
    env = os.environ.get("CHROME_BIN")
    if env:
        return env if os.path.isfile(env) and os.access(env, os.X_OK) else None
    for path in BROWSERS:
        if os.path.isfile(path):
            return path
    cache = os.path.expanduser("~/Library/Caches/ms-playwright")
    shells = sorted(glob.glob(os.path.join(cache, "chromium_headless_shell-*", "*", "headless_shell")) +
                    glob.glob(os.path.join(cache, "chromium-*", "*", "Chromium.app", "Contents", "MacOS", "Chromium")))
    if shells:
        return shells[-1]
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


def fail(bad):
    for line in bad:
        sys.stderr.write("error: %s\n" % line)
    sys.exit(5)


def cmd_check(a):
    d, post = post_of(a)
    bad = check_caption(post)
    if post.get("kind") in ("carousel", "image"):
        bad += check_slides(d, post)[1]
    if bad:
        fail(bad)
    print("check=ok")


def cmd_render(a):
    d, post = post_of(a)
    if post.get("kind") not in ("carousel", "image"):
        die(3, "render is for a carousel or image post; this one is %s" % post.get("kind"))
    data, bad = check_slides(d, post)
    bad += check_caption(post)
    if bad:
        fail(bad)
    browser = find_browser()
    if not browser:
        die(4, "no Chromium-family browser found; install Chrome or set CHROME_BIN")
    out = os.path.join(d, "out")
    if glob.glob(os.path.join(out, "slide-*.png")):
        if not a.redo:
            die(3, "out/ already holds slides; pass --redo to move them aside and render again")
        n = 1
        while os.path.exists(os.path.join(d, "out.prev-%d" % n)):
            n += 1
        os.rename(out, os.path.join(d, "out.prev-%d" % n))
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(d, "work", "slides"), exist_ok=True)
    w, h = SIZES[data["template"]]
    look, slides, files = look_of(d), data["slides"], []
    esc = lambda s: html.escape(str(s or "")).replace("\n", "<br>")
    for i, s in enumerate(slides):
        page = PAGE.format(
            lang=html.escape(str(data.get("lang") or "en")), n=i + 1, w=w, h=h, pad=round(w * 0.085), gap=round(w * 0.04),
            s_small=round(w * 0.026), s_body=round(w * 0.044),
            s_title=round(w * (0.112 if words(s.get("title")) <= 7 else 0.084)),
            kicker=esc(s.get("kicker")), title=esc(s.get("title")),
            body='<p class="body">%s</p>' % esc(s["body"]) if s.get("body") else "",
            rule='<div class="rule"></div>' if i == 0 else "",
            note=esc(s.get("note")), count="%d / %d" % (i + 1, len(slides)) if len(slides) > 1 else "", **look)
        src = os.path.join(d, "work", "slides", "slide-%02d.html" % (i + 1))
        with open(src, "w", encoding="utf-8") as f:
            f.write(page)
        png = os.path.join(out, "slide-%02d.png" % (i + 1))
        cmd = [browser, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
               "--window-size=%d,%d" % (w, h), "--screenshot=%s" % png, "file://%s" % src]
        try:
            run = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90)
        except subprocess.TimeoutExpired:
            die(1, "the browser did not finish slide %d in 90 seconds" % (i + 1))
        if run.returncode != 0 or not os.path.isfile(png) or os.path.getsize(png) == 0:
            die(1, "the browser did not write slide %d: %s" % (i + 1, run.stderr.decode("utf-8", "replace").strip()[-300:]))
        files.append("out/slide-%02d.png" % (i + 1))
        print("slide=%s" % png)
    finish(d, post, files)


def cmd_text(a):
    d, post = post_of(a)
    if post.get("kind") not in ("text", "thread"):
        die(3, "text is for a text or thread post; this one is %s" % post.get("kind"))
    bad = check_caption(post)
    files = []
    if post.get("kind") == "thread":
        try:
            with open(os.path.join(d, "script.md"), encoding="utf-8") as f:
                parts = [p.strip() for p in re.split(r"\n\s*---\s*\n", f.read()) if p.strip()]
        except FileNotFoundError:
            parts = []
        limit = TEXT_LIMITS.get(str(post.get("channel") or "").split("-")[0])
        if len(parts) < 2:
            bad.append("script.md: a thread is two or more parts with a line of --- between them")
        for i, part in enumerate(parts):
            if limit and len(part) > limit:
                bad.append("thread part %d is %d characters, %s takes %d" % (i + 1, len(part), post.get("channel"), limit))
        hook = str(post.get("hook") or "").strip()
        if parts and hook and hook.lower() not in parts[0].lower():
            bad.append("thread part 1 must carry the post's hook word for word")
        if bad:
            fail(bad)
        os.makedirs(os.path.join(d, "out"), exist_ok=True)
        write_new(os.path.join(d, "out", "thread.txt"), "\n\n---\n\n".join(parts) + "\n", a.redo)
        files.append("out/thread.txt")
    elif bad:
        fail(bad)
    finish(d, post, files, redo=a.redo)


def write_new(path, text, redo):
    if os.path.exists(path) and not redo:
        die(3, "%s exists; pass --redo to replace it" % os.path.basename(path))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def finish(d, post, files, redo=True):
    """Write the caption file, list the outputs in post.json and mark the post made."""
    if post.get("status") == "published":
        die(3, "this post is published; its files are the record of what went out")
    os.makedirs(os.path.join(d, "out"), exist_ok=True)
    write_new(os.path.join(d, "out", "caption.txt"), caption_text(post) + "\n", redo)
    post["out"] = files + ["out/caption.txt"]
    post["status"] = "made"
    write_json(os.path.join(d, "post.json"), post)
    print("caption=%s" % os.path.join(d, "out", "caption.txt"))
    print("status=made")


def main():
    p = argparse.ArgumentParser(prog="postkit.py", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("render", cmd_render), ("text", cmd_text)):
        s = sub.add_parser(name)
        s.add_argument("--post", required=True, help="the post folder, posts/<id>")
        if name != "check":
            s.add_argument("--redo", action="store_true")
        s.set_defaults(fn=fn)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
