#!/usr/bin/env python3
"""PMF research for one product in a campaign folder.

Runs the vendored pmf-skill tool (vendor/pmf_skill, MIT) without a global install,
and checks and files the findings the host agent writes.

  pmf.py init --campaign DIR --product NAME [--from OWNER_DIR]
  pmf.py generate --campaign DIR
  pmf.py finding check FILE --campaign DIR
  pmf.py finding add --collector C --file FILE --campaign DIR
  pmf.py status --campaign DIR

Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 4 tool not found.
Python 3 standard library only. PMF_SKILL_CMD replaces the uv command (tests use a fake).
"""
import argparse
import datetime as dt
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE.parent / "vendor"
BUILT_IN = ["communities", "competitors", "market-behavior", "search-trends"]
NOT_COLLECTORS = {"normalized-finding", "source-registry-entry", "scheduler-task-brief"}
DEPS = ["typer>=0.12", "pydantic[email]>=2.7", "pyyaml>=6.0", "jinja2>=3.1", "jsonschema>=4.21", "rich>=13.7"]
MAX_FINDING_BYTES = 64 * 1024  # the audience card reads these files whole, so they stay small
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
QUOTED = re.compile(r'"[^"]{3,}"|“[^”]{3,}”')


class Refused(Exception):
    pass


def fail(msg, code):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def out(**kv):
    for k, v in kv.items():
        print(f"{k}={v}")


def write_new(path, text):
    """Write text to path atomically; refuse if path exists (never overwrite)."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        os.link(tmp, path)
    except FileExistsError:
        raise Refused(f"{path} exists")
    finally:
        tmp.unlink()


def slug(text, size=32):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    s = s[:size].rstrip("-")
    return s if re.match(r"^[a-z][a-z0-9-]{1,31}$", s) else ""


def q(text):
    return json.dumps(text, ensure_ascii=False)  # a JSON string is a valid YAML double-quoted scalar


def parse_date(text):
    if not isinstance(text, str) or not DATE.match(text):
        return None
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


# ---------------------------------------------------------------- campaign paths

def campaign_dir(arg):
    c = Path(arg).expanduser()
    if not c.is_dir():
        fail(f"campaign folder not found: {c}", 2)
    return c


def config_path(c):
    return c / "pmf" / "pmf-skill.yaml"


def short_id_of(c):
    cfg = config_path(c)
    if not cfg.is_file():
        return None
    m = re.search(r'^\s*short_id:\s*"?([a-z][a-z0-9-]{1,31})"?\s*$', cfg.read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else None


def skill_dir(c):
    sid = short_id_of(c)
    d = c / "pmf" / f"pmf-{sid}" if sid else None
    return d if d and (d / "schemas").is_dir() else None


def collectors_of(c):
    d = skill_dir(c)
    if not d:
        return list(BUILT_IN)
    names = [p.name[: -len(".schema.json")] for p in (d / "schemas").glob("*.schema.json")]
    return sorted(n for n in names if n not in NOT_COLLECTORS)


# ---------------------------------------------------------------- init

def owner_context(owner):
    """Read brand.md, icp.md and offers.json from an owner folder. Missing files become gaps."""
    gaps, notes, parts = [], [], []
    value_prop, segments = None, []
    brand, icp, offers = owner / "brand.md", owner / "icp.md", owner / "offers.json"
    if brand.is_file():
        text = brand.read_text(encoding="utf-8")
        parts.append(f"## From brand.md\n\n{text.strip()}\n")
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith(("#", "-"))]
        if paras:
            first = " ".join(paras[0].split())
            if len(first) > 280:  # keep whole sentences within the 280-character limit
                cut = first[:280]
                first = cut[: cut.rfind(". ") + 1] if ". " in cut else ""
            value_prop = first or None
        if not value_prop:
            gaps.append("value_prop: brand.md has no short opening paragraph; write one sentence on what the product does")
    else:
        gaps.append("value_prop: brand.md missing in owner folder; ask the owner what the product does")
    if icp.is_file():
        text = icp.read_text(encoding="utf-8")
        parts.append(f"## From icp.md\n\n{text.strip()}\n")
        for head, body in re.findall(r"^##\s+(.+?)\s*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S):
            if re.search(r"not for us|non[- ]?fit|exclude", head, re.I):
                continue
            name = head.split(":", 1)[1].strip() if ":" in head else head.strip()
            bullets = " ".join(l.strip()[2:].strip() for l in body.splitlines() if l.strip().startswith(("- ", "* ")))
            desc = (bullets or " ".join(body.split()))[:500].strip()
            sid = slug(name)
            if not sid or not desc or any(s["id"] == sid for s in segments):
                continue
            primary = not segments and not re.search(r"secondary", head, re.I)
            segments.append({"id": sid, "display_name": name[:1].upper() + name[1:], "is_primary": primary, "description": desc})
        if segments and not any(s["is_primary"] for s in segments):
            segments[0]["is_primary"] = True
        if not segments:
            gaps.append("segments: icp.md has no '## <segment>' sections with bullets; name at least one segment")
    else:
        gaps.append("segments: icp.md missing in owner folder; ask the owner who buys")
    if offers.is_file():
        try:
            data = json.loads(offers.read_text(encoding="utf-8"))
            cur = data.get("currency", "")
            lines = [f"- {o.get('name', o.get('id'))}: {o.get('price')} {cur} per {o.get('unit', 'item')}" for o in data.get("offers", [])]
            parts.append("## From offers.json\n\n" + ("\n".join(lines) or "No offers listed.") + "\n")
        except (ValueError, AttributeError) as e:
            notes.append(f"offers.json unreadable ({e}); pricing context left out")
    else:
        notes.append("offers.json missing in owner folder; pricing context left out")
    return value_prop, segments, gaps, notes, parts


def config_text(product, sid, value_prop, segments, gaps, notes, context_doc):
    y = [
        "# PMF research config. Fill every gap from the owner's records or by asking, then delete the gap line.",
        "# pmf.py generate refuses while a '# gap:' line remains. Never invent a fact to close a gap.",
        *(f"# gap: {g}" for g in gaps),
        *(f"# note: {n}" for n in notes),
        "",
        'schema_version: "1.1"',
        "",
        "product:",
        f"  display_name: {q(product)}",
        f"  short_id: {q(sid)}",
        f"  value_prop: {q(value_prop or '')}",
        "  is_ai_product: false",
    ]
    if context_doc:
        y.append(f"  context_doc: {q(context_doc)}")
    y += ["", "segments:" + ("" if segments else " []")]
    for s in segments:
        y += [
            f"  - id: {q(s['id'])}",
            f"    display_name: {q(s['display_name'])}",
            f"    is_primary: {'true' if s['is_primary'] else 'false'}",
            f"    description: {q(s['description'])}",
            '    locales: ["en"]',
        ]
    y += [
        "",
        "# note: name the competitors the owner knows of (id, display_name, url). The competitors collector finds more.",
        "competitors: []",
        "",
        "regions: [\"GLOBAL\"]",
        "",
        "collectors:",
        *(f'  - id: "{c}"' for c in BUILT_IN),
        "",
    ]
    return "\n".join(y)


def cmd_init(a):
    c = campaign_dir(a.campaign)
    sid = slug(a.product)
    if not sid:
        fail(f"product name {a.product!r} gives no usable id (needs a letter first, 2 to 32 letters or digits)", 2)
    pmf = c / "pmf"
    cfg = config_path(c)
    ctx = pmf / "product-context.md"
    if cfg.exists() or (a.owner and ctx.exists()):
        fail(f"{cfg if cfg.exists() else ctx} exists; edit it instead", 3)
    value_prop, segments, notes, parts = None, [], [], []
    gaps = ["value_prop: one sentence on what the product does, in the owner's words",
            "segments: who buys; at least one segment with is_primary true"]
    if a.owner:
        owner = Path(a.owner).expanduser()
        if not owner.is_dir():
            fail(f"owner folder not found: {owner}", 2)
        value_prop, segments, gaps, notes, parts = owner_context(owner)
    pmf.mkdir(exist_ok=True)
    try:
        if parts:
            head = f"# Product context: {a.product}\n\nCopied from the owner folder on {dt.date.today()}. The owner folder stays the source of truth.\n\n"
            write_new(ctx, head + "\n".join(parts))
        write_new(cfg, config_text(a.product, sid, value_prop, segments, gaps, notes, "pmf/product-context.md" if parts else None))
    except Refused as e:
        fail(f"{e}; edit it instead", 3)
    out(config=cfg)
    if parts:
        out(context=ctx)
    for g in gaps:
        out(gap=g)
    for n in notes:
        out(note=n)


# ---------------------------------------------------------------- the vendored tool

def tool_cmd():
    override = os.environ.get("PMF_SKILL_CMD")
    if override:
        return shlex.split(override)
    uv = shutil.which("uv")
    if not uv:
        fail("uv not found; install uv (https://docs.astral.sh/uv/) to run the vendored pmf-skill tool", 4)
    cmd = [uv, "run", "--no-project", "--quiet", "--python", ">=3.12"]
    for d in DEPS:
        cmd += ["--with", d]
    return cmd + ["python", "-m", "pmf_skill.cli"]


def run_tool(args):
    env = dict(os.environ, PYTHONPATH=str(VENDOR), PYTHONDONTWRITEBYTECODE="1", NO_COLOR="1", TERM="dumb", COLUMNS="200")
    try:
        return subprocess.run(tool_cmd() + args, env=env, capture_output=True, text=True)
    except FileNotFoundError as e:
        fail(f"pmf-skill command not found: {e.filename}", 4)


def cmd_generate(a):
    c = campaign_dir(a.campaign)
    cfg = config_path(c)
    if not cfg.is_file():
        fail(f"{cfg} not found; run init first", 2)
    gaps = [l[len("# gap:"):].strip() for l in cfg.read_text(encoding="utf-8").splitlines() if l.startswith("# gap:")]
    if gaps:
        for g in gaps:
            print(f"gap={g}")
        fail(f"{len(gaps)} gap(s) left in {cfg}; fill them from the owner's records or by asking, then delete each gap line", 3)
    sid = short_id_of(c)
    if not sid:
        fail(f"{cfg} has no valid product.short_id", 3)
    r = run_tool(["generate", "--config", str(cfg), "--output", str(c / "pmf")])
    if r.returncode:
        sys.stderr.write(r.stdout + r.stderr)
        fail(f"pmf-skill generate failed (exit {r.returncode})", 1)
    pkg = c / "pmf" / f"pmf-{sid}"
    m = re.search(r"created=(\d+) updated=(\d+) unchanged=(\d+)", r.stdout)
    v = run_tool(["validate", "--package", str(pkg)])
    if v.returncode:
        sys.stderr.write(v.stdout + v.stderr)
        fail(f"pmf-skill validate failed for {pkg} (exit {v.returncode})", 1)
    out(skill=pkg)
    if m:
        out(created=m.group(1), updated=m.group(2), unchanged=m.group(3))
    out(validate="ok", collectors=",".join(collectors_of(c)))


# ---------------------------------------------------------------- schema check (the subset the collector schemas use)

ANNOTATIONS = {"$schema", "$id", "title", "description", "default", "$comment", "examples"}


def check_schema(value, schema, root, path, errs):
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            raise ValueError(f"unsupported $ref {ref}")
        target = root
        for part in ref[2:].split("/"):
            target = target[part]
        check_schema(value, target, root, path, errs)
    for k in schema:
        if k not in ANNOTATIONS and k not in KNOWN:
            raise ValueError(f"unsupported schema keyword {k} at {path or '/'}")
    t = schema.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(is_type(value, x) for x in types):
            errs.append(f"{path or '/'}: expected {'/'.join(types)}")
            return
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path or '/'}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path or '/'}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", len(value)):
            errs.append(f"{path or '/'}: length out of range")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path or '/'}: does not match {schema['pattern']}")
        if schema.get("format") == "date" and not parse_date(value):
            errs.append(f"{path or '/'}: {value!r} is not a YYYY-MM-DD date")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", len(value)):
            errs.append(f"{path or '/'}: {len(value)} items out of range")
        if "items" in schema:
            for i, item in enumerate(value):
                check_schema(item, schema["items"], root, f"{path}/{i}", errs)
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path or '/'}: missing {k}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        if len(value) < schema.get("minProperties", 0):
            errs.append(f"{path or '/'}: too few properties")
        for k, v in value.items():
            if k in props:
                check_schema(v, props[k], root, f"{path}/{k}", errs)
            elif extra is False:
                errs.append(f"{path or '/'}: unknown field {k}")
            elif isinstance(extra, dict):
                check_schema(v, extra, root, f"{path}/{k}", errs)
    for sub in schema.get("allOf", []):
        check_schema(value, sub, root, path, errs)
    if "if" in schema:
        probe = []
        check_schema(value, schema["if"], root, path, probe)
        if not probe and "then" in schema:
            check_schema(value, schema["then"], root, path, errs)


KNOWN = {"$ref", "$defs", "type", "const", "enum", "minLength", "maxLength", "pattern", "format", "minItems", "maxItems",
         "items", "required", "properties", "additionalProperties", "minProperties", "allOf", "if", "then"}


def is_type(v, t):
    return {
        "object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
        "boolean": isinstance(v, bool), "null": v is None,
        "integer": isinstance(v, int) and not isinstance(v, bool),
        "number": isinstance(v, (int, float)) and not isinstance(v, bool),
    }.get(t, False)


# ---------------------------------------------------------------- evidence rules

def evidence_errors(f):
    """The rules the schema cannot express. Returns (errors, sourced_claims, unverified_claims)."""
    errs, today = [], dt.date.today()
    run_date = parse_date((f.get("run") or {}).get("run_date"))
    if run_date and run_date > today:
        errs.append(f"run.run_date {run_date} is in the future")
    ids = set()
    for i, s in enumerate(f.get("sources") or []):
        sid = s.get("id") or f"#{i}"
        ids.add(s.get("id"))
        url = s.get("url")
        if not isinstance(url, str) or not re.match(r"^https?://\S+$", url):
            errs.append(f"source {sid}: needs the http(s) URL it was read at")
        d = parse_date(s.get("observed_date"))
        if not d:
            errs.append(f"source {sid}: needs observed_date, the date it was read (YYYY-MM-DD)")
        elif d > today or (run_date and d > run_date):
            errs.append(f"source {sid}: observed_date {d} is after the run date")
    counts = {"sourced": 0, "unverified": 0}

    def walk(o, path):
        if isinstance(o, list):
            for i, x in enumerate(o):
                walk(x, f"{path}/{i}")
            return
        if not isinstance(o, dict):
            return
        if "source_id" in o and o["source_id"] not in ids:
            errs.append(f"{path}: source_id {o['source_id']!r} is not in sources")
        if isinstance(o.get("source_ids"), list):
            refs = o["source_ids"]
            for r in refs:
                if r not in ids:
                    errs.append(f"{path}: source_id {r!r} is not in sources")
            gate = o.get("quality_gate")
            if refs:
                # a cited claim the gate rejected is not evidence
                if not isinstance(gate, dict) or gate.get("status") == "accepted_finding":
                    counts["sourced"] += 1
            elif isinstance(gate, dict):
                # an unsourced claim is kept only as unverified: never accepted, always tagged unsourced
                if gate.get("status") == "accepted_finding" or "unsourced" not in (gate.get("reason_codes") or []):
                    errs.append(f"{path}: no source; mark it unverified (quality_gate status other than accepted_finding, reason code unsourced)")
                counts["unverified"] += 1
            else:
                errs.append(f"{path}: evidence with no source; cite a source or drop it")
        if o.get("origin") == "user_originated" and "wording_or_angle" in o and not QUOTED.fullmatch((o.get("wording_or_angle") or "").strip()):
            errs.append(f"{path}: user_originated wording must quote the customer word for word in \"double quotes\"")
        for k, v in o.items():
            walk(v, f"{path}/{k}")

    walk(f, "")
    if (f.get("quality_summary") or {}).get("overall_status") == "accepted_finding" and not counts["sourced"]:
        errs.append("quality_summary.overall_status is accepted_finding but no accepted claim cites a source")
    return errs, counts["sourced"], counts["unverified"]


def check_finding(c, file):
    p = Path(file).expanduser()
    if not p.is_file():
        fail(f"finding file not found: {p}", 2)
    raw = p.read_bytes()
    if len(raw) > MAX_FINDING_BYTES:
        raise Refused(f"{p} is {len(raw)} bytes; keep a finding under {MAX_FINDING_BYTES} bytes (the audience card reads it whole)")
    try:
        f = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise Refused(f"{p} is not valid JSON: {e}")
    if not isinstance(f, dict):
        raise Refused(f"{p} must hold one JSON object")
    task = (f.get("run") or {}).get("task") if isinstance(f.get("run"), dict) else None
    d = skill_dir(c)
    if not d:
        fail(f"no generated PMF skill under {c / 'pmf'}; run generate first", 1)
    schema_file = d / "schemas" / f"{task}.schema.json"
    if not isinstance(task, str) or task in NOT_COLLECTORS or not schema_file.is_file():
        raise Refused(f"run.task {task!r} is not a collector of {d.name} ({', '.join(collectors_of(c))})")
    schema = json.loads(schema_file.read_text(encoding="utf-8"))
    errs = []
    try:
        check_schema(f, schema, schema, "", errs)
    except ValueError as e:
        fail(f"{schema_file}: {e}", 1)
    ev, sourced, unverified = evidence_errors(f)
    errs += ev
    if errs:
        raise Refused("; ".join(errs[:20]) + (f"; and {len(errs) - 20} more" if len(errs) > 20 else ""))
    return f, task, sourced, unverified


def cmd_finding(a):
    c = campaign_dir(a.campaign)
    file = a.file if a.action == "add" else a.path
    if not file:
        fail("finding needs a file", 2)
    try:
        f, task, sourced, unverified = check_finding(c, file)
        if a.action == "check":
            out(finding="ok", collector=task, sourced_claims=sourced, unverified_claims=unverified)
            return
        if a.collector != task:
            raise Refused(f"--collector {a.collector} does not match run.task {task}")
        dest_dir = c / "pmf" / "findings"
        dest_dir.mkdir(exist_ok=True)
        stem = f"{task}-{f['run']['run_date']}"
        text = json.dumps(f, ensure_ascii=False, indent=2) + "\n"
        n = 1
        while True:
            dest = dest_dir / (f"{stem}.json" if n == 1 else f"{stem}-{n}.json")
            if not dest.exists():
                try:
                    write_new(dest, text)
                    break
                except Refused:
                    pass
            n += 1
        out(finding=dest, collector=task, sourced_claims=sourced, unverified_claims=unverified)
    except Refused as e:
        fail(str(e), 3)


# ---------------------------------------------------------------- status

def cmd_status(a):
    c = campaign_dir(a.campaign)
    cfg, d = config_path(c), skill_dir(c)
    out(config=cfg if cfg.is_file() else "missing", skill=d if d else "missing")
    found = {}
    fdir = c / "pmf" / "findings"
    for p in sorted(fdir.glob("*.json")) if fdir.is_dir() else []:
        m = re.match(r"^(.+)-(\d{4}-\d{2}-\d{2})(?:-\d+)?\.json$", p.name)
        if m and parse_date(m.group(2)):
            found.setdefault(m.group(1), []).append(parse_date(m.group(2)))
    today, missing = dt.date.today(), []
    for col in sorted(set(collectors_of(c)) | set(found)):
        dates = found.get(col)
        if not dates:
            missing.append(col)
            continue
        latest = max(dates)
        print(f"collector={col} findings={len(dates)} latest={latest} age_days={(today - latest).days}")
    out(missing=",".join(missing) or "none")


def main():
    ap = argparse.ArgumentParser(prog="pmf.py", description="PMF research for one product in a campaign folder.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="write pmf/pmf-skill.yaml")
    p.add_argument("--campaign", required=True)
    p.add_argument("--product", required=True)
    p.add_argument("--from", dest="owner", help="owner folder with brand.md, icp.md, offers.json")
    p = sub.add_parser("generate", help="generate and validate pmf/pmf-<product>/")
    p.add_argument("--campaign", required=True)
    p = sub.add_parser("finding", help="check or add one collector finding")
    p.add_argument("action", choices=["check", "add"])
    p.add_argument("path", nargs="?", help="finding JSON (check)")
    p.add_argument("--file", help="finding JSON (add)")
    p.add_argument("--collector", help="collector the finding is for (add)")
    p.add_argument("--campaign", required=True)
    p = sub.add_parser("status", help="which collectors have findings, how old, what is missing")
    p.add_argument("--campaign", required=True)
    a = ap.parse_args()
    if a.cmd == "finding" and a.action == "add" and not (a.collector and a.file):
        ap.error("finding add needs --collector and --file")
    {"init": cmd_init, "generate": cmd_generate, "finding": cmd_finding, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
