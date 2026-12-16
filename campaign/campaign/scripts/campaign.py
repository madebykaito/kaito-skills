#!/usr/bin/env python3
"""campaign: one folder per launch or campaign, its stages, its checks and its three human gates.

The folder layout is in references/contract.md. Scripts write nothing a person or agent should write (plans, copy,
findings): they create the folder, check what was written, and say which stage is next.
Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 5 checked and failed.
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import re
import sys

COLLECTORS = ["communities", "competitors", "market-behavior", "search-trends"]
GATES = ["positioning", "plan", "assets"]
KINDS = ["video", "carousel", "image", "text", "thread"]
TREND_KINDS = ["format", "hook", "sound", "hashtag", "topic"]
STATUSES = ["planned", "scripted", "made", "approved", "published"]
BRIEF_MAX = 2000        # bytes: brief.md is read by every stage, so it stays one page
AUDIENCE_MAX = 6000
TREND_DAYS = 7          # a trend row older than this is stale
BRIEF_SECTIONS = ["Product", "Buyer", "Problem", "Message", "Proof", "Action", "Never say"]
AUDIENCE_SECTIONS = ["Who", "Jobs", "Pains in their words", "Objections", "Triggers", "Awareness", "Hook angles"]
URL = re.compile(r"https?://[^\s)>\]]+")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def die(code, text):
    sys.stderr.write("error: %s\n" % text)
    sys.exit(code)


def today():
    fixed = os.environ.get("CAMPAIGN_TODAY")  # tests pin the date
    return datetime.date.fromisoformat(fixed) if fixed else datetime.date.today()


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except ValueError as e:
        die(1, "%s: %s" % (path, e))


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def root(args):
    d = os.path.abspath(args.campaign)
    if not os.path.isfile(os.path.join(d, "campaign.json")):
        die(1, "%s is not a campaign folder (no campaign.json); run init" % d)
    return d


def sections(text):
    """{heading: body} for each '## heading' in a markdown file."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def filled(body):
    """True when a section holds real text, not only the template's hint comment."""
    return bool(re.sub(r"<!--.*?-->", "", body, flags=re.S).strip())


# ---- checks: each returns a list of problems ---------------------------------------------------------------------

def check_brief(d):
    text = read_text(os.path.join(d, "brief.md"))
    if text is None:
        return ["brief.md is missing"]
    bad = []
    size = len(text.encode("utf-8"))
    if size > BRIEF_MAX:
        bad.append("brief.md is %d bytes, over the %d it may hold: cut it, every stage reads it" % (size, BRIEF_MAX))
    secs = sections(text)
    for name in BRIEF_SECTIONS:
        if not filled(secs.get(name, "")):
            bad.append("brief.md: section '%s' is empty" % name)
    proof = secs.get("Proof", "")
    for line in [l for l in re.sub(r"<!--.*?-->", "", proof, flags=re.S).splitlines() if l.strip()]:
        if not line.strip().startswith("-"):
            bad.append("brief.md: proof is one bullet per fact: %s" % line.strip()[:70])
        elif not URL.search(line) and "(unverified)" not in line and "(owner record)" not in line:
            bad.append("brief.md: proof line needs a source link, (owner record) or (unverified): %s" % line.strip()[:70])
    return bad


def check_audience(d):
    text = read_text(os.path.join(d, "audience.md"))
    if text is None:
        return ["audience.md is missing"]
    bad = []
    if len(text.encode("utf-8")) > AUDIENCE_MAX:
        bad.append("audience.md is over %d bytes: keep the card, move detail back to the findings" % AUDIENCE_MAX)
    secs = sections(text)
    for name in AUDIENCE_SECTIONS:
        if not filled(secs.get(name, "")):
            bad.append("audience.md: section '%s' is empty" % name)
    quotes = [l for l in secs.get("Pains in their words", "").splitlines() if l.strip().startswith("-")]
    if len(quotes) < 3:
        bad.append("audience.md: 'Pains in their words' needs at least 3 quoted lines")
    for line in quotes:
        if not re.search(r"[\"“].+[\"”]", line):
            bad.append("audience.md: a pain must be quoted word for word: %s" % line.strip()[:70])
        elif not URL.search(line):
            bad.append("audience.md: a quote needs its source link: %s" % line.strip()[:70])
    return bad


def check_trends(data, where):
    bad = []
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list) or not data["rows"]:
        return ["%s: expected {\"scanned\": \"YYYY-MM-DD\", \"rows\": [...]} with at least one row" % where]
    try:
        if datetime.date.fromisoformat(str(data.get("scanned"))) > today():
            bad.append("%s: scanned is after today" % where)
    except ValueError:
        bad.append("%s: scanned must be a date like 2026-01-31" % where)
    ids = set()
    for i, row in enumerate(data["rows"]):
        at = "%s row %d" % (where, i + 1)
        if not isinstance(row, dict):
            bad.append("%s: not an object" % at)
            continue
        rid = row.get("id")
        if not isinstance(rid, str) or not SLUG.match(rid) or rid in ids:
            bad.append("%s: id must be a unique slug" % at)
        ids.add(rid)
        if row.get("kind") not in TREND_KINDS:
            bad.append("%s: kind must be one of %s" % (at, ", ".join(TREND_KINDS)))
        for key in ("what", "platform", "why_it_works"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                bad.append("%s: %s is empty" % (at, key))
        evidence = row.get("evidence")
        if evidence not in ("verified", "unverified"):
            bad.append("%s: evidence must be verified or unverified" % at)
        sources = row.get("sources")
        if not isinstance(sources, list) or any(not isinstance(s, dict) for s in sources or []):
            bad.append("%s: sources must be a list of {url, seen}" % at)
            continue
        for s in sources:
            if not URL.fullmatch(str(s.get("url", ""))):
                bad.append("%s: a source needs a full url" % at)
            try:
                if datetime.date.fromisoformat(str(s.get("seen"))) > today():
                    bad.append("%s: a source was seen after today" % at)
            except ValueError:
                bad.append("%s: a source needs the date it was seen" % at)
        if evidence == "verified" and len(sources) < 2:
            bad.append("%s: verified needs two sources; with one, mark it unverified" % at)
        if evidence == "verified" and not (isinstance(row.get("metric"), dict) and row["metric"].get("value") is not None
                                           and str(row["metric"].get("what", "")).strip()):
            bad.append("%s: verified needs a metric {value, what} read from a source" % at)
        if row.get("use") not in ("reference", None):
            bad.append("%s: use may only be \"reference\": a trending clip or song is studied, never reused" % at)
    return bad


def trend_files(d):
    folder = os.path.join(d, "trends")
    def key(name):  # 2026-01-05.json comes before 2026-01-05-2.json
        m = re.match(r"^(\d{4}-\d{2}-\d{2})(?:-(\d+))?\.json$", name)
        return (m.group(1), int(m.group(2) or 1), name) if m else ("", 0, name)
    return sorted((f for f in os.listdir(folder) if f.endswith(".json")), key=key) if os.path.isdir(folder) else []


def fresh_trends(d):
    """The newest trends file and its age in days, or (None, None)."""
    files = trend_files(d)
    if not files:
        return None, None
    data = read_json(os.path.join(d, "trends", files[-1])) or {}
    try:
        age = (today() - datetime.date.fromisoformat(str(data.get("scanned")))).days
    except ValueError:
        age = None
    return files[-1], None if age is not None and age < 0 else age  # a scan dated after today is not fresh


def posts(d):
    folder = os.path.join(d, "posts")
    out = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        data = read_json(os.path.join(folder, name, "post.json"))
        if data is not None:
            out.append((name, data))
    return out


def check_post(d, name, data, trend_ids=None):
    bad, at = [], "posts/%s/post.json" % name
    if data.get("kind") not in KINDS:
        bad.append("%s: kind must be one of %s" % (at, ", ".join(KINDS)))
    status = data.get("status")
    if status not in STATUSES:
        bad.append("%s: status must be one of %s" % (at, ", ".join(STATUSES)))
        return bad
    rank = STATUSES.index(status)
    if rank >= 1:
        for key in ("hook", "caption", "cta"):
            if not str(data.get(key) or "").strip():
                bad.append("%s: a scripted post needs %s" % (at, key))
        fmt = data.get("format")
        if not isinstance(fmt, dict) or not str(fmt.get("why") or "").strip() or not (fmt.get("kit") or fmt.get("template")):
            bad.append("%s: a scripted post needs format {kit or template, why}; run format-pick" % at)
        if data.get("kind") in ("video", "carousel", "thread") and not os.path.isfile(os.path.join(d, "posts", name, "script.md")):
            bad.append("posts/%s: script.md is missing" % name)
        if trend_ids is not None and data.get("trend") and data["trend"] not in trend_ids:
            bad.append("%s: trend %s is not a row in the newest trends file" % (at, data["trend"]))
    if rank >= 2:
        outs = data.get("out")
        if not isinstance(outs, list) or not outs:
            bad.append("%s: a made post lists its files in out" % at)
        home = os.path.realpath(os.path.join(d, "posts", name))
        for rel in outs if isinstance(outs, list) else []:
            if os.path.isabs(str(rel)) or not os.path.realpath(os.path.join(home, str(rel))).startswith(home + os.sep):
                bad.append("posts/%s: %s in out is outside the post folder" % (name, rel))
            elif not os.path.isfile(os.path.join(home, str(rel))):
                bad.append("posts/%s: %s is listed in out and does not exist" % (name, rel))
    return bad


def findings(d):
    """{collector: newest finding file} from pmf/findings."""
    folder, out = os.path.join(d, "pmf", "findings"), {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        m = re.match(r"^(.+?)-\d{4}-\d{2}-\d{2}(?:-\d+)?\.json$", name)
        # pmf.py finding add runs the full check; here a finding only has to hold sources
        if m and isinstance(read_json(os.path.join(folder, name)), dict) and read_json(os.path.join(folder, name)).get("sources"):
            out[m.group(1)] = name
    return out


def seal(d, gate):
    """Hash of the files a gate approves. A changed file reopens the gate."""
    files = {"positioning": ["brief.md", "audience.md"], "plan": ["plan.md", "calendar.csv"], "assets": []}[gate]
    for name, data in posts(d):
        if gate == "plan":
            files.append("posts/%s/script.md" % name)
        elif gate == "assets":
            files += ["posts/%s/%s" % (name, rel) for rel in data.get("out") or []]
    h = hashlib.sha256()
    for rel in sorted(files):
        try:
            with open(os.path.join(d, rel), "rb") as f:
                h.update(rel.encode() + b"\0" + f.read() + b"\0")
        except OSError:
            pass
    return h.hexdigest()


# ---- stages ------------------------------------------------------------------------------------------------------

def stage(d):
    """(stage, skill, reads, writes, why) for the first stage that is not done."""
    c = read_json(os.path.join(d, "campaign.json"))
    gates = c.get("gates", {})
    passed = lambda g: (gates.get(g) or {}).get("verdict") == "yes" and gates[g].get("seal") == seal(d, g)
    have = findings(d)
    missing = [x for x in c.get("collectors", COLLECTORS) if x not in have]
    if missing:
        return ("pmf", "pmf-research", "pmf/pmf-skill.yaml", "pmf/findings/<collector>-<date>.json",
                "no finding yet for: %s" % ", ".join(missing))
    bad = check_audience(d)
    if bad:
        return ("audience", "audience", "pmf/findings/", "audience.md", bad[0])
    bad = check_brief(d)
    if bad:
        return ("brief", "marketing-brief", "audience.md", "brief.md", bad[0])
    if not passed("positioning"):
        return ("gate:positioning", "campaign", "brief.md, audience.md", "campaign.json",
                "the person approves the positioning: campaign.py gate positioning --verdict yes")
    name, age = fresh_trends(d)
    if name is None or age is None or age > TREND_DAYS:
        return ("trends", "trend-scan", "brief.md", "trends/<date>.json",
                "no trend scan yet" if name is None else "the newest scan (%s) is %s days old" % (name, age))
    if not os.path.isfile(os.path.join(d, "plan.md")) or not os.path.isfile(os.path.join(d, "calendar.csv")):
        return ("plan", "launch", "brief.md, trends/%s" % name, "plan.md, calendar.csv", "plan.md or calendar.csv is missing")
    bad, rows = check_calendar(d)
    if bad:
        return ("plan", "launch", "brief.md, trends/%s" % name, "plan.md, calendar.csv", bad[0])
    all_posts = posts(d)
    have_posts = {(p.get("channel"), re.sub(r"^\d+-%s-" % re.escape(str(p.get("channel"))), "", n)) for n, p in all_posts}
    for row in rows:
        if (row["channel"], row["slug"]) not in have_posts:
            return ("posts", "campaign", "calendar.csv", "posts/", "no post for calendar row %s %s: campaign.py post add" % (row["channel"], row["slug"]))
    ids = {r.get("id") for r in (read_json(os.path.join(d, "trends", name)) or {}).get("rows", [])}
    for pname, data in all_posts:
        if data.get("status", "planned") == "planned":
            return ("script", "format-pick", "brief.md, posts/%s/post.json" % pname, "posts/%s/post.json, script.md" % pname,
                    "post %s is not scripted" % pname)
        bad = check_post(d, pname, data, ids)
        if bad:
            return ("script", "format-pick", "brief.md, posts/%s/post.json" % pname, "posts/%s/" % pname, bad[0])
    if not passed("plan"):
        return ("gate:plan", "campaign", "plan.md, calendar.csv, posts/*/script.md", "campaign.json",
                "the person approves the plan and scripts: campaign.py gate plan --verdict yes")
    for pname, data in all_posts:
        if STATUSES.index(data["status"]) < 2:
            skill = "render-flow" if data["kind"] == "video" else "post-kit"
            return ("assets", skill, "posts/%s/" % pname, "posts/%s/out/" % pname, "post %s is not made" % pname)
    if not passed("assets"):
        return ("gate:assets", "campaign", "posts/*/out/", "campaign.json",
                "the person approves the final assets: campaign.py gate assets --verdict yes")
    for pname, data in all_posts:
        if data["status"] != "published":
            return ("publish", "business", "posts/%s/out/" % pname, "ledger.md",
                    "post %s is approved and not published; the founder approves the exact payload" % pname)
    return ("retro", "marketing-retro", "ledger.md", "ledger.md", "every post is published: compare results with the brief")


# ---- commands ----------------------------------------------------------------------------------------------------

BRIEF = """# Brief: %s

<!-- One page, %d bytes at most. Every stage reads this file and nothing else from earlier stages. -->

## Product
<!-- What it is, in one line, and the offer. -->

## Buyer
<!-- One buyer. Copy the one line from audience.md. -->

## Problem
<!-- The problem in the buyer's own words. -->

## Message
<!-- The one thing this campaign says. -->

## Proof
<!-- One bullet per fact, each with a source link, (owner record) or (unverified). -->

## Action
<!-- The one action, the measure and the target. -->

## Never say
<!-- Claims and words this campaign must not use. -->
"""

AUDIENCE = """# Audience card: %s

<!-- Built only from pmf/findings/. Quotes are word for word, each with its source link. -->

## Who
## Jobs
## Pains in their words
## Objections
## Triggers
## Awareness
## Hook angles
"""


def cmd_init(a):
    d = os.path.abspath(a.campaign)
    if os.path.exists(os.path.join(d, "campaign.json")):
        die(3, "%s already holds a campaign" % d)
    if a.owner and not SLUG.match(a.owner):
        die(2, "--owner takes an owner id such as lumen-tea")
    for sub in ("pmf/findings", "trends", "posts", "assets"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    write_json(os.path.join(d, "campaign.json"), {
        "version": 1, "product": a.product, "owner": a.owner, "goal": a.goal, "created": today().isoformat(),
        "collectors": COLLECTORS, "gates": {g: None for g in GATES}})
    for name, text in (("brief.md", BRIEF % (a.product, BRIEF_MAX)), ("audience.md", AUDIENCE % a.product),
                       ("ledger.md", "# Ledger: %s\n\n| Date | Post | Channel | What happened | Source |\n|---|---|---|---|---|\n" % a.product)):
        with open(os.path.join(d, name), "x", encoding="utf-8") as f:
            f.write(text)
    print("campaign=%s" % d)
    print("next=pmf")


def cmd_status(a):
    d = root(a)
    c = read_json(os.path.join(d, "campaign.json"))
    name, skill, reads, writes, why = stage(d)
    print("product=%s" % c["product"])
    print("owner=%s" % (c.get("owner") or "none"))
    for g in GATES:
        gate = c["gates"].get(g)
        print("gate.%s=%s" % (g, "%s %s" % (gate["verdict"], gate["date"]) if gate else "open"))
    have = findings(d)
    print("findings=%s" % (",".join(sorted(have)) or "none"))
    tname, age = fresh_trends(d)
    print("trends=%s" % ("none" if tname is None else "%s age_days=%s%s" % (tname, age, " stale" if age is None or age > TREND_DAYS else "")))
    for pname, data in posts(d):
        print("post=%s kind=%s status=%s" % (pname, data.get("kind"), data.get("status")))
    print("stage=%s" % name)
    print("skill=%s" % skill)
    print("reads=%s" % reads)
    print("writes=%s" % writes)
    print("why=%s" % why)


def cmd_gate(a):
    d = root(a)
    path = os.path.join(d, "campaign.json")
    c = read_json(path)
    name = stage(d)[0]
    order = ["gate:%s" % g for g in GATES]
    if a.verdict == "yes" and name != "gate:%s" % a.gate:
        done = name in order and order.index(name) > GATES.index(a.gate) or name in ("assets", "publish", "retro") and a.gate != "assets" or name in ("publish", "retro")
        die(3, "gate %s is already passed" % a.gate if done else "not at gate %s yet: stage is %s (%s)" % (a.gate, name, stage(d)[4]))
    c["gates"][a.gate] = {"verdict": a.verdict, "date": today().isoformat(), "note": a.note or "", "by": "person",
                        "seal": seal(d, a.gate)}
    if a.verdict == "no":  # a no reopens every later gate
        for later in GATES[GATES.index(a.gate) + 1:]:
            c["gates"][later] = None
    write_json(path, c)
    print("gate=%s" % a.gate)
    print("verdict=%s" % a.verdict)


def report(bad, ok):
    for line in bad:
        sys.stderr.write("error: %s\n" % line)
    if bad:
        sys.exit(5)
    print(ok)


def cmd_brief(a):
    report(check_brief(root(a)), "brief=ok")


def cmd_audience(a):
    report(check_audience(root(a)), "audience=ok")


def cmd_trends(a):
    d = root(a)
    if a.action == "check":
        path = a.file or os.path.join(d, "trends", (trend_files(d) or [""])[-1])
        data = read_json(path)
        if data is None:
            die(1, "no trends file to check")
        report(check_trends(data, os.path.basename(path)), "trends=ok rows=%d" % len(data.get("rows", [])))
    else:  # add
        if not a.file:
            die(2, "trends add needs --file <json>")
        data = read_json(a.file)
        if data is None:
            die(1, "%s not found" % a.file)
        bad = check_trends(data, os.path.basename(a.file))
        if bad:
            report(bad, "")
        base, n = str(data["scanned"]), 1
        dest = os.path.join(d, "trends", base + ".json")
        while os.path.exists(dest):  # never overwrite a scan
            n += 1
            dest = os.path.join(d, "trends", "%s-%d.json" % (base, n))
        write_json(dest, data)
        print("trends=%s" % os.path.relpath(dest, d))
        print("rows=%d" % len(data["rows"]))


def cmd_post(a):
    d = root(a)
    if a.action == "add":
        if a.kind not in KINDS or not a.channel or not a.slug or not SLUG.match(a.slug) or not SLUG.match(a.channel):
            die(2, "post add needs --channel <slug> --slug <slug> --kind %s" % "|".join(KINDS))
        nums = [int(m.group(1)) for m in (re.match(r"^(\d+)-", n) for n, _ in posts(d)) if m]
        name = "%02d-%s-%s" % (max(nums, default=0) + 1, a.channel, a.slug)
        folder = os.path.join(d, "posts", name)
        for sub in ("work", "out"):
            os.makedirs(os.path.join(folder, sub))
        write_json(os.path.join(folder, "post.json"), {
            "version": 1, "id": name, "channel": a.channel, "kind": a.kind, "date": a.date, "status": "planned",
            "trend": None, "format": None, "hook": "", "caption": "", "cta": "", "hashtags": [], "out": []})
        print("post=%s" % name)
    elif a.action == "list":
        for name, data in posts(d):
            print("post=%s channel=%s kind=%s date=%s status=%s" % (name, data.get("channel"), data.get("kind"), data.get("date"), data.get("status")))
    else:  # check
        tname, _ = fresh_trends(d)
        ids = {r.get("id") for r in (read_json(os.path.join(d, "trends", tname)) or {}).get("rows", [])} if tname else None
        bad, found = [], False
        for name, data in posts(d):
            if a.id in (None, name):
                found = True
                bad += check_post(d, name, data, ids)
        if a.id and not found:
            die(1, "no post %s" % a.id)
        report(bad, "posts=ok")


def check_calendar(d):
    """(problems, rows) for calendar.csv."""
    try:
        with open(os.path.join(d, "calendar.csv"), encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        return ["calendar.csv is missing"], []
    bad = []
    need = ["date", "channel", "kind", "slug", "goal"]
    if not rows or any(k not in rows[0] for k in need):
        bad.append("calendar.csv needs the columns %s and at least one row" % ",".join(need))
    for i, row in enumerate(rows if not bad else []):
        try:
            datetime.date.fromisoformat(row.get("date") or "")
        except ValueError:
            bad.append("calendar.csv row %d: date must look like 2026-01-31" % (i + 1))
        if row.get("kind") not in KINDS:
            bad.append("calendar.csv row %d: kind must be one of %s" % (i + 1, ", ".join(KINDS)))
        if not SLUG.match(row.get("slug") or "") or not SLUG.match(row.get("channel") or ""):
            bad.append("calendar.csv row %d: channel and slug must be slugs" % (i + 1))
    return bad, rows


def cmd_calendar(a):
    bad, rows = check_calendar(root(a))
    report(bad, "calendar=ok rows=%d" % len(rows))


def cmd_ledger(a):
    d = root(a)
    if not URL.fullmatch(a.source) and a.source != "none":
        die(2, "--source takes the link the number was read from, or none")
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ").strip()
    with open(os.path.join(d, "ledger.md"), "a", encoding="utf-8") as f:
        f.write("| %s | %s | %s | %s | %s |\n" % (today().isoformat(), cell(a.post), cell(a.channel), cell(a.what), cell(a.source)))
    print("ledger=added")


def main():
    p = argparse.ArgumentParser(prog="campaign.py", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, **kw):
        s = sub.add_parser(name, **kw)
        s.add_argument("--campaign", required=True, help="the campaign folder")
        s.set_defaults(fn=fn)
        return s

    s = add("init", cmd_init)
    s.add_argument("--product", required=True)
    s.add_argument("--owner")
    s.add_argument("--goal", default="")
    add("status", cmd_status)
    s = add("gate", cmd_gate)
    s.add_argument("gate", choices=GATES)
    s.add_argument("--verdict", required=True, choices=["yes", "no"])
    s.add_argument("--note")
    s = add("brief", cmd_brief)
    s.add_argument("action", choices=["check"])
    s = add("audience", cmd_audience)
    s.add_argument("action", choices=["check"])
    s = add("trends", cmd_trends)
    s.add_argument("action", choices=["check", "add"])
    s.add_argument("--file")
    s = add("post", cmd_post)
    s.add_argument("action", choices=["add", "list", "check"])
    s.add_argument("id", nargs="?")
    s.add_argument("--channel")
    s.add_argument("--slug")
    s.add_argument("--kind", default="video")
    s.add_argument("--date")
    s = add("calendar", cmd_calendar)
    s.add_argument("action", choices=["check"])
    s = add("ledger", cmd_ledger)
    s.add_argument("action", choices=["add"])
    s.add_argument("--post", required=True)
    s.add_argument("--channel", required=True)
    s.add_argument("--what", required=True)
    s.add_argument("--source", required=True)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
