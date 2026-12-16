#!/usr/bin/env python3
"""format-pick: choose how one post is made, from proven formats and the render kits on this machine.

  seeds   search the list of viral formats (references/viral-app-formats.csv) and print a few rows
  kits    list the render kits that are ready, from their render.json manifests
  record  write the choice into the post's post.json
Exit codes: 0 ok, 1 error, 2 usage, 3 refused.
"""
import argparse
import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = os.path.join(HERE, "..", "references", "viral-app-formats.csv")
TEMPLATES = ["carousel", "quote", "story", "text", "thread"]   # made by post-kit, no render kit
NEEDED = ["use", "engine", "needs", "accounts", "story", "render", "voice", "aspect", "fits", "look"]


def die(code, text):
    sys.stderr.write("error: %s\n" % text)
    sys.exit(code)


def kits_root():
    # In the store and in the repo the bundles sit side by side: <root>/campaign/format-pick/scripts/pick.py
    return os.environ.get("RENDER_KITS_ROOT") or os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def load_kits():
    out = []
    for path in sorted(glob.glob(os.path.join(kits_root(), "render-*", "*", "render.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                m = json.load(f)
        except ValueError:
            continue
        name = os.path.basename(os.path.dirname(path))
        ready = isinstance(m, dict) and all(k in m for k in NEEDED) and bool(m.get("render")) and (
            m.get("engine") in ("cloud", "prompt") or isinstance(m.get("proof"), dict) and bool(m["proof"].get("cmd") and m["proof"].get("out")))
        out.append({"name": name, "bundle": os.path.basename(os.path.dirname(os.path.dirname(path))), "ready": ready, **(m if isinstance(m, dict) else {})})
    return out


def cmd_seeds(a):
    terms = [t for t in re.split(r"[^a-z0-9]+", a.q.lower()) if len(t) > 2]
    if not terms:
        die(2, "--q needs words to search for")
    try:
        with open(SEEDS, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        die(1, "the formats list is missing: %s" % SEEDS)
    scored = []
    for row in rows:
        if a.platform and a.platform.lower() not in row.get("platform", "").lower():
            continue
        text = " ".join(row.get(k, "") for k in ("format", "what it is", "type", "apps behind it")).lower()
        hits = sum(1 for t in terms if t in text)
        if hits:
            scored.append((hits, int(row.get("top video views") or 0), row))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    for hits, views, row in scored[: a.limit]:
        print("%s | %s | %s | top video %s views | %s" % (row["format"], row["what it is"], row["platform"], "{:,}".format(views), row["accounts"].split()[0] if row["accounts"] else ""))
    print("matches=%d shown=%d" % (len(scored), min(len(scored), a.limit)))
    print("note=view counts were read when the list was made (Oct to Nov 2026); check the account before citing one")


def cmd_kits(a):
    shown = 0
    for k in load_kits():
        cloud = k.get("engine") == "cloud"
        if not k["ready"] or (cloud and not a.cloud):
            continue
        if a.fits and a.fits not in k.get("fits", []):
            continue
        if a.engine and a.engine != k.get("engine"):
            continue
        shown += 1
        if a.json:
            print(json.dumps({x: k.get(x) for x in ("name", "bundle", "engine", "use", "fits", "look", "voice", "aspect", "accounts")}, ensure_ascii=False))
        else:
            print("%s | %s | %s | fits: %s | %s%s" % (k["name"], k["engine"], k["use"], ", ".join(k["fits"]), k["look"], " | accounts: %s" % ", ".join(k["accounts"]) if cloud else ""))
    print("kits=%d" % shown)


def cmd_record(a):
    path = os.path.join(os.path.abspath(a.post), "post.json")
    try:
        with open(path, encoding="utf-8") as f:
            post = json.load(f)
    except FileNotFoundError:
        die(1, "%s is not a post folder (no post.json)" % a.post)
    if bool(a.kit) == bool(a.template):
        die(2, "record needs --kit <name> or --template <%s>, not both" % "|".join(TEMPLATES))
    if len(a.why.split()) < 6:
        die(2, "--why must say why this format fits this buyer and message, in a sentence")
    fmt = {"why": a.why.strip()}
    if a.kit:
        if post.get("kind") != "video":
            die(3, "a render kit makes a video; this post is %s" % post.get("kind"))
        kit = next((k for k in load_kits() if k["name"] == a.kit), None)
        if kit is None:
            die(1, "no render kit named %s; run kits" % a.kit)
        if not kit["ready"]:
            die(3, "%s has no complete manifest yet" % a.kit)
        if kit.get("engine") == "cloud" and not a.cloud_ok:
            die(3, "%s needs a paid account (%s); pass --cloud-ok only when the owner allows cloud engines and the account exists" % (a.kit, ", ".join(kit.get("accounts", []))))
        fmt.update({"kit": a.kit, "engine": kit["engine"], "bundle": kit["bundle"]})
    else:
        allowed = {"carousel": ["carousel"], "image": ["quote", "story"], "text": ["text"], "thread": ["thread"]}.get(post.get("kind"), [])
        if a.template not in allowed:
            die(3, "a %s post takes the template %s" % (post.get("kind"), " or ".join(allowed) or "of a render kit (--kit)"))
        fmt["template"] = a.template
    if a.seed:
        fmt["seed"] = a.seed
    post["format"] = fmt
    if a.trend:
        post["trend"] = a.trend
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(post, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)
    print("format=%s" % (fmt.get("kit") or fmt["template"]))


def main():
    p = argparse.ArgumentParser(prog="pick.py", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("seeds")
    s.add_argument("--q", required=True)
    s.add_argument("--platform")
    s.add_argument("--limit", type=int, default=8)
    s.set_defaults(fn=cmd_seeds)
    s = sub.add_parser("kits")
    s.add_argument("--fits")
    s.add_argument("--engine")
    s.add_argument("--cloud", action="store_true", help="also list kits that need a paid account")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_kits)
    s = sub.add_parser("record")
    s.add_argument("--post", required=True)
    s.add_argument("--kit")
    s.add_argument("--template", choices=TEMPLATES)
    s.add_argument("--why", required=True)
    s.add_argument("--trend")
    s.add_argument("--seed", help="the format from the seeds list this copies the structure of")
    s.add_argument("--cloud-ok", action="store_true")
    s.set_defaults(fn=cmd_record)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
