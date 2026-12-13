#!/usr/bin/env python3
"""shot-judge: mechanical checks, a local vision judge and a human gate for Reel projects.

Commands
  still        judge still takes of one shot
  clip         judge clip takes of one shot
  final        judge out/final.mp4, build out/contact.png, write judge/final.json and receipt.json
  gate         record the person's decision; disagreements go to judge/feedback.jsonl
  retry-plan   say what to change for the next take, at most three rounds per shot
  doctor       report ffmpeg, OCR, vision judge and identity engine
  calibrate    compare the judge with human labels and suggest thresholds

Engines (all external programs, found through env vars)
  FFMPEG_BIN, FFPROBE_BIN      ffmpeg and ffprobe
  OCR_BIN                      OCR program: prints recognised lines ("confidence<TAB>text" or plain text).
                               Default: scripts/ocr.swift run with `xcrun swift` on macOS, then tesseract.
  JUDGE_PYTHON, JUDGE_MODEL    python with mlx-vlm, and the MLX vision model id or path
  JUDGE_MAX_TOKENS, JUDGE_TIMEOUT
  IDENTITY_PYTHON              python with insightface, onnxruntime, opencv and numpy (buffalo_l)
  LIKENESS_PYTHON              fallback: python with dlib and face_recognition (keyframes score)
  JUDGE_THRESHOLDS             JSON file that overrides rubric thresholds
  KAITO_HEAVY_LOCK             heavy-run lock directory (default /tmp/kaito-heavy.lock)

Python 3 standard library only. Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 4 tool not found, 5 judged and failed.
"""
import argparse
import datetime
import json
import math
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
REPO = os.path.dirname(SKILL)
RUBRIC_PATH = os.path.join(SKILL, "references", "rubric.json")
OCR_SWIFT = os.path.join(HERE, "ocr.swift")
IDENTITY_HELPER = os.path.join(HERE, "identity.py")
KEYFRAMES = os.path.join(REPO, "keyframes", "scripts", "keyframes.py")
DEFAULT_MODEL = "mlx-community/Qwen3-VL-8B-Instruct-4bit"
VERDICTS = ("ship", "hold", "block")
GENERATED_TYPES = {"generated_video", "generated_image", "parallax", "kenburns"}
PEOPLE_RE = re.compile(r"\b(woman|women|man|men|person|people|girl|boy|child|children|kid|someone|face|hands?|"
                       r"she|he|her|his|they|customer|chef|worker|mother|father|friend)\b", re.I)
TESTIMONIAL_RE = re.compile(r"\b(customer|customers|testimonial|reviewer|review|reviews|satisfied|happy client|"
                            r"client says|user says|buyer|endorse|endorsement)\b", re.I)
SPEECH_RE = re.compile(r"\b(speaks?|speaking|talks?|talking|says|saying|lip|lips|to camera|presenter)\b", re.I)


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def out(key, value):
    print(f"{key}={value}", flush=True)


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


# ---------- files ----------

def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        if default is not None:
            return default
        raise Fail(f"missing file: {path}", 1)
    except ValueError as e:
        raise Fail(f"bad JSON in {path}: {e}", 1)


def write_json(path, data):
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def append_jsonl(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def keep_history(path):
    """Move an existing output into judge history instead of overwriting it."""
    if not os.path.exists(path):
        return None
    hist = os.path.join(os.path.dirname(path), "history")
    os.makedirs(hist, exist_ok=True)
    base, ext = os.path.splitext(os.path.basename(path))
    k = 1
    while os.path.exists(os.path.join(hist, f"{base}.{k}{ext}")):
        k += 1
    dest = os.path.join(hist, f"{base}.{k}{ext}")
    os.replace(path, dest)
    return dest


# ---------- rubric and thresholds ----------

def load_rubric():
    return read_json(RUBRIC_PATH)


def load_thresholds(rubric, extra=None):
    """Rubric defaults, then $KAITO_HOME/shot-judge/thresholds.json, then $JUDGE_THRESHOLDS, then --thresholds."""
    t = dict(rubric["thresholds"])
    home = os.environ.get("KAITO_HOME") or os.path.join(os.path.expanduser("~"), ".kaito")
    files = [(os.path.join(home, "shot-judge", "thresholds.json"), False)]
    if os.environ.get("JUDGE_THRESHOLDS"):
        files.append((os.path.expanduser(os.environ["JUDGE_THRESHOLDS"]), True))
    if extra:
        files.append((os.path.expanduser(extra), True))
    for p, required in files:
        if not os.path.isfile(p):
            if required:
                raise Fail(f"thresholds file not found: {p}", 1)
            continue
        data = read_json(p)
        for k, v in (data.get("thresholds", data)).items():
            if k in t and isinstance(v, (int, float)) and not isinstance(v, bool):
                t[k] = v
    return t


def rules_by_id(rubric):
    return {r["id"]: r for r in rubric["rules"]}


def check(rules, rid, passed, value=None, note=""):
    r = rules[rid]
    return {"id": rid, "type": r["type"], "pass": passed, "severity": r["severity"], "value": value, "note": note}


def score_checks(checks, rules, thr):
    total = earned = 0.0
    failed_critical = False
    skipped_critical = False
    for c in checks:
        w = float(rules[c["id"]]["weight"])
        if c["pass"] is None:
            if c["severity"] == "critical" and c.get("value") != "na":
                skipped_critical = True
            continue
        total += w
        if c["pass"]:
            earned += w
        elif c["severity"] == "critical":
            failed_critical = True
    score = int(round(100.0 * earned / total)) if total else 0
    if failed_critical:
        verdict = "block"
    elif score >= thr["ship"]:
        verdict = "ship"
    elif score >= thr["hold"]:
        verdict = "hold"
    else:
        verdict = "block"
    capped = False
    if verdict == "ship" and skipped_critical:
        verdict, capped = "hold", True
    return score, verdict, capped


# ---------- engines ----------

def exe(env, name):
    cand = os.environ.get(env)
    if cand:
        cand = os.path.expanduser(cand)
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
        raise Fail(f"{name} not found: {env}={cand}", 4)
    p = shutil.which(name)
    if not p:
        raise Fail(f"{name} not found. Install it (brew install ffmpeg) or set {env}.", 4)
    return p


def ffmpeg():
    return exe("FFMPEG_BIN", "ffmpeg")


def ffprobe():
    return exe("FFPROBE_BIN", "ffprobe")


def run(cmd, timeout=600, binary=False):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, text=not binary)
    except FileNotFoundError:
        raise Fail(f"cannot run {cmd[0]}", 4)
    except subprocess.TimeoutExpired:
        raise Fail(f"timed out: {os.path.basename(cmd[0])}", 1)
    return r


def run_ok(cmd, what, timeout=600, binary=False):
    r = run(cmd, timeout=timeout, binary=binary)
    if r.returncode != 0:
        err = r.stderr if not binary else r.stderr.decode("utf-8", "replace")
        tail = "\n".join(err.strip().splitlines()[-6:])
        raise Fail(f"{what} failed\n{tail}", 1)
    return r


class HeavyLock:
    def __init__(self):
        self.path = os.environ.get("KAITO_HEAVY_LOCK") or "/tmp/kaito-heavy.lock"
        self.timeout = float(os.environ.get("JUDGE_LOCK_TIMEOUT") or 900)
        self.held = False
        self.prev = None

    def __enter__(self):
        t0, told = time.time(), False
        while True:
            try:
                os.mkdir(self.path)
                self.held = True
                break
            except FileExistsError:
                if time.time() - t0 > self.timeout:
                    raise Fail(f"heavy lock busy for {int(self.timeout)}s: {self.path}", 3)
                if not told:
                    print(f"waiting for the heavy-model lock ({self.path})", file=sys.stderr, flush=True)
                    told = True
                time.sleep(0.2)
        try:  # the pid lets another skill reclaim the lock if this process dies
            with open(os.path.join(self.path, "pid"), "w") as f:
                f.write(str(os.getpid()))
        except OSError:
            pass
        self.prev = signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
        return self

    def __exit__(self, *exc):
        if self.prev is not None:
            signal.signal(signal.SIGTERM, self.prev)
        if self.held:
            try:
                os.remove(os.path.join(self.path, "pid"))
            except OSError:
                pass
            try:
                os.rmdir(self.path)
            except OSError:
                pass
        return False


# ---------- ffmpeg measurements ----------

def probe(path):
    r = run_ok([ffprobe(), "-v", "error", "-show_entries",
                "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", path], "ffprobe")
    try:
        d = json.loads(r.stdout)
    except ValueError:
        raise Fail("ffprobe printed no JSON", 1)
    info = {"width": None, "height": None, "fps": None, "duration": None, "audio": False}
    for s in d.get("streams", []):
        if s.get("codec_type") == "video" and info["width"] is None:
            info["width"], info["height"] = s.get("width"), s.get("height")
            fr = s.get("r_frame_rate") or "0/1"
            try:
                n, m = fr.split("/")
                info["fps"] = float(n) / float(m) if float(m) else None
            except ValueError:
                info["fps"] = None
        elif s.get("codec_type") == "audio":
            info["audio"] = True
    try:
        info["duration"] = float(d.get("format", {}).get("duration"))
    except (TypeError, ValueError):
        pass
    return info


def parse_metadata(text):
    """Parse `metadata=print` output into a list of {t, n, key: value} frames."""
    frames, cur = [], None
    for line in text.splitlines():
        m = re.match(r"frame:(\d+)\s+pts:\S+\s+pts_time:(\S+)", line.strip())
        if m:
            cur = {"n": int(m.group(1)), "t": float(m.group(2)) if m.group(2) not in ("NOPTS", "nan") else 0.0}
            frames.append(cur)
            continue
        m = re.match(r"lavfi\.([\w.]+)=(\S+)", line.strip())
        if m and cur is not None:
            key = m.group(1).split(".")[-1]
            try:
                cur[key] = float(m.group(2))
            except ValueError:
                cur[key] = m.group(2)
    return frames


def signalstats(path, extra=""):
    vf = (extra + "," if extra else "") + "signalstats,metadata=print:file=-"
    r = run_ok([ffmpeg(), "-v", "error", "-i", path, "-vf", vf, "-an", "-f", "null", "-"], "ffmpeg signalstats")
    return parse_metadata(r.stdout)


def pixels(path, w=54, h=96):
    r = run_ok([ffmpeg(), "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=area,format=rgb24",
                "-frames:v", "1", "-f", "rawvideo", "-"], "ffmpeg pixel sample", binary=True)
    raw = r.stdout
    n = len(raw) // 3
    if n < 64:
        raise Fail("ffmpeg returned no pixel sample", 1)
    return [(raw[i * 3], raw[i * 3 + 1], raw[i * 3 + 2]) for i in range(n)]


def cropdetect(path):
    r = run_ok([ffmpeg(), "-hide_banner", "-nostats", "-i", path, "-vf", "cropdetect=limit=24:round=2:skip=0",
                "-an", "-f", "null", "-"], "ffmpeg cropdetect")
    found = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", r.stderr)
    return tuple(int(x) for x in found[-1]) if found else None


def detect_log(path, vf):
    r = run_ok([ffmpeg(), "-hide_banner", "-nostats", "-i", path, "-vf", vf, "-an", "-f", "null", "-"],
               "ffmpeg detect")
    return r.stderr


def parse_black(text):
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", text)]


def parse_freeze(text, duration):
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", text)]
    out_ = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else (duration if duration else s)
        out_.append((s, e))
    return out_


def hexrgb(h):
    h = (h or "").lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return None
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------- project ----------

class Project:
    def __init__(self, root):
        self.root = os.path.abspath(os.path.expanduser(root))
        if not os.path.isdir(self.root):
            raise Fail(f"project folder not found: {self.root}", 1)
        self.shots_path = self.p("shots.json")
        self.shots = read_json(self.shots_path)
        self.look = read_json(self.p("look.json"), {})
        self.brief = read_json(self.p("brief.json"), {})

    def p(self, *rel):
        return os.path.join(self.root, *rel)

    def rel(self, path):
        return os.path.relpath(path, self.root)

    def shot(self, sid):
        for s in self.shots.get("shots", []):
            if s.get("id") == sid:
                return s
        raise Fail(f"shot not found in shots.json: {sid}", 1)

    def size(self):
        s = self.shots.get("size") or [1080, 1920]
        return int(s[0]), int(s[1])

    def takes(self, sid, kind):
        ext = "png" if kind == "still" else "mp4"
        d = self.p("takes", sid)
        found = []
        if os.path.isdir(d):
            for name in os.listdir(d):
                m = re.fullmatch(rf"{kind}-(\d+)\.{ext}", name)
                if m:
                    found.append((int(m.group(1)), os.path.join(d, name)))
        return sorted(found)

    def sidecar(self, take_path):
        return read_json(os.path.splitext(take_path)[0] + ".json", {})

    def judge_path(self, sid, take_path):
        return self.p("judge", sid, os.path.splitext(os.path.basename(take_path))[0] + ".json")

    def save_shot_status(self, sid, **fields):
        """Re-read shots.json, change only this shot's status fields, write atomically."""
        data = read_json(self.shots_path)
        for s in data.get("shots", []):
            if s.get("id") == sid:
                st = s.setdefault("status", {})
                for k, v in fields.items():
                    st[k] = v
                break
        write_json(self.shots_path, data)
        self.shots = data


def shot_has_people(shot):
    v = shot.get("visual") or {}
    if v.get("characters"):
        return True
    text = " ".join(str(v.get(k) or "") for k in ("first_frame", "description", "motion", "last_frame"))
    return bool(PEOPLE_RE.search(text))


def shot_speaks(shot):
    """visual.speaks says whether a person speaks on camera. Without it, guess from the words of the shot."""
    v = shot.get("visual") or {}
    if isinstance(v.get("speaks"), bool):
        return v["speaks"]
    return bool(shot_has_people(shot) and shot.get("line_id") and
                SPEECH_RE.search(str(v.get("motion") or "") + " " + str(v.get("description") or "")))


def shot_stylised(shot):
    """visual.stylised: true for a clearly non-photoreal shot, which needs no AI label."""
    return (shot.get("visual") or {}).get("stylised") is True


def shot_generated(shot):
    return ((shot.get("visual") or {}).get("type") in GENERATED_TYPES)


def testimonial_check(rules, shot):
    v = shot.get("visual") or {}
    text = " ".join(str(v.get(k) or "") for k in ("description", "first_frame", "motion", "prompt"))
    text += " " + " ".join(str(c) for c in (v.get("characters") or []))
    hit = shot_generated(shot) and shot_has_people(shot) and TESTIMONIAL_RE.search(text)
    if hit:
        return check(rules, "IMG-22", False, hit.group(0),
                     f"{shot.get('id')}: a generated person is framed as '{hit.group(0)}'. Use a real person or no person.")
    return check(rules, "IMG-22", True, None, "no generated customer or testimonial person in the plan")


def warm_look(look):
    parts = [json.dumps(look.get("light") or {}), json.dumps(look.get("grade") or {}), json.dumps(look.get("camera") or {})]
    return bool(re.search(r"\b(warm|tungsten|golden|amber|sunset)\b", " ".join(parts), re.I))


def fmt_ctx(text, shot, look):
    v = shot.get("visual") or {}
    light = (look.get("light") or {}).get("direction") or "one side"
    rep = {
        "{subject_position}": str(v.get("subject_position") or "planned position").replace("_", " "),
        "{text_zone}": str(v.get("text_zone") or "planned text"),
        "{first_frame}": str(v.get("first_frame") or v.get("description") or ""),
        "{light_direction}": str(light),
    }
    for k, val in rep.items():
        text = text.replace(k, val)
    return text


# ---------- OCR ----------

def ocr_command():
    """Returns (argv_prefix, name, note). argv_prefix gets the image path appended."""
    cand = os.environ.get("OCR_BIN")
    if cand:
        cand = os.path.expanduser(cand)
        if not (os.path.isfile(cand) and os.access(cand, os.X_OK)):
            return None, None, f"OCR_BIN={cand} is not an executable file"
        if os.path.basename(cand).startswith("tesseract"):
            return [cand], "tesseract", ""
        return [cand], os.path.basename(cand), ""
    xcrun = shutil.which("xcrun")
    if sys.platform == "darwin" and xcrun and os.path.isfile(OCR_SWIFT):
        return [xcrun, "swift", OCR_SWIFT], "apple-vision", ""
    t = shutil.which("tesseract")
    if t:
        return [t], "tesseract", ""
    return None, None, "no OCR engine: set OCR_BIN, or install tesseract, or use macOS with Xcode command line tools"


def run_ocr(image):
    cmd, name, note = ocr_command()
    if not cmd:
        return None, note
    argv = cmd + ([image, "stdout"] if name == "tesseract" else [image])
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"OCR failed to run ({name}): {e}"
    if r.returncode != 0:
        return None, f"OCR exited {r.returncode} ({name}): " + " ".join(r.stderr.strip().splitlines()[-2:])
    lines = []
    for line in r.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^([01](?:\.\d+)?)\t(.*)$", line)
        if m:
            lines.append((float(m.group(1)), m.group(2).strip()))
        else:
            lines.append((1.0, line))
    return lines, name


# ---------- vision judge ----------

def judge_python():
    return os.path.expanduser(os.environ.get("JUDGE_PYTHON") or "python3")


def judge_model():
    return os.environ.get("JUDGE_MODEL") or DEFAULT_MODEL


def vision_available():
    py = judge_python()
    if not (shutil.which(py) or os.path.isfile(py)):
        return False, f"judge python not found: JUDGE_PYTHON={py}"
    try:
        r = subprocess.run([py, "-I", "-c", "import mlx_vlm; print('shot-judge-vlm-ok')"],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"cannot run judge python {py}: {e}"
    if r.returncode != 0 or "shot-judge-vlm-ok" not in r.stdout:
        return False, f"mlx_vlm is not importable in {py} (set JUDGE_PYTHON)"
    return True, ""


def build_prompt(kind, questions, shot, look, images_note):
    v = shot.get("visual") or {}
    lines = [
        f"You are a strict quality judge for one {kind} take of a short vertical video. "
        "You screen for generation defects. Judge only what you can see.",
        f"Planned picture: {v.get('first_frame') or v.get('description') or 'not given'}",
        images_note,
        "Answer every question with yes, no or na. Yes means the take passes. "
        "Use na only when the question does not apply. When unsure, answer no.",
        "Questions:",
    ]
    for rid, q in questions:
        lines.append(f"{rid}: {q}")
    example = ", ".join(f'{{"id": "{rid}", "answer": "yes", "note": "short reason"}}' for rid, _ in questions[:2])
    lines.append("Reply with JSON only, no other text, in this shape: {\"answers\": [" + example + ", ...]}")
    return "\n".join(lines)


def parse_answers(text):
    """Find the answers in model output. Tolerates fences and chat. Returns {id: (answer, note)} or None."""
    if not text:
        return None
    t = re.sub(r"```(?:json)?", "\n", text)
    dec = json.JSONDecoder()
    for i, ch in enumerate(t):
        if ch not in "{[":
            continue
        try:
            obj, _ = dec.raw_decode(t[i:])
        except ValueError:
            continue
        items = obj.get("answers") if isinstance(obj, dict) else obj if isinstance(obj, list) else None
        if not isinstance(items, list):
            continue
        res = {}
        for it in items:
            if not isinstance(it, dict) or "id" not in it:
                continue
            a = str(it.get("answer", it.get("pass", ""))).strip().lower()
            if a in ("true", "pass"):
                a = "yes"
            elif a in ("false", "fail"):
                a = "no"
            elif a in ("n/a", "none", "not applicable"):
                a = "na"
            if a in ("yes", "no", "na"):
                res[str(it["id"]).strip()] = (a, str(it.get("note") or "")[:300])
        if res:
            return res
    return None


def ask_vision(images, prompt):
    py = judge_python()
    cmd = [py, "-m", "mlx_vlm.generate", "--model", judge_model(),
           "--max-tokens", str(int(os.environ.get("JUDGE_MAX_TOKENS") or 800)),
           "--temperature", "0.0", "--prompt", prompt, "--image", *images]
    timeout = float(os.environ.get("JUDGE_TIMEOUT") or 900)
    last = ""
    for attempt in (1, 2):
        with HeavyLock():
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                last = "timed out"
                continue
            except OSError as e:
                return None, f"cannot run judge: {e}", attempt
        if r.returncode != 0:
            last = "judge exited %d: %s" % (r.returncode, " ".join(r.stderr.strip().splitlines()[-2:]))
            continue
        ans = parse_answers(r.stdout)
        if ans is not None:
            return ans, "", attempt
        last = "unreadable answer"
    return None, last, 2


def vision_checks(rules, kind, items, images, shot, look, images_note, avail):
    """items: list of rule ids. Returns (checks, judge_error)."""
    if not items:
        return [], False
    ok, why = avail
    if not ok:
        return [check(rules, rid, None, None, f"skipped: {why}") for rid in items], False
    questions = [(rid, fmt_ctx(rules[rid]["question"], shot, look)) for rid in items]
    ans, err, attempts = ask_vision(images, build_prompt(kind, questions, shot, look, images_note))
    if ans is None:
        return [check(rules, rid, False, None, f"vision judge gave no usable answer after {attempts} tries ({err}); not a pass")
                for rid in items], True
    res = []
    for rid in items:
        if rid not in ans:
            res.append(check(rules, rid, False, None, "vision judge did not answer this question; not a pass"))
            continue
        a, note = ans[rid]
        if a == "na":
            res.append(check(rules, rid, None, "na", f"not applicable: {note}".strip()))
        else:
            res.append(check(rules, rid, a == "yes", a, note))
    return res, False


# ---------- identity ----------

def identity_engine():
    py = os.environ.get("IDENTITY_PYTHON")
    if py:
        py = os.path.expanduser(py)
        if shutil.which(py) or os.path.isfile(py):
            try:
                r = subprocess.run([py, "-I", "-c", "import insightface, onnxruntime, cv2, numpy; print('shot-judge-identity-ok')"],
                                   capture_output=True, text=True, timeout=120)
                if r.returncode == 0 and "shot-judge-identity-ok" in r.stdout:
                    return "insightface", py, ""
            except (OSError, subprocess.TimeoutExpired):
                pass
    lp = os.path.expanduser(os.environ.get("LIKENESS_PYTHON") or "")
    if lp and (shutil.which(lp) or os.path.isfile(lp)) and os.path.isfile(KEYFRAMES):
        try:
            r = subprocess.run([lp, "-I", "-c", "import dlib, face_recognition, numpy; print('keyframes-likeness-ok')"],
                               capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and "keyframes-likeness-ok" in r.stdout:
                return "dlib", lp, ""
        except (OSError, subprocess.TimeoutExpired):
            pass
    return None, None, "no identity engine: set IDENTITY_PYTHON (insightface buffalo_l) or LIKENESS_PYTHON (dlib)"


def identity_distance(refs, cand):
    """Returns (engine, distance or None, note)."""
    eng, py, note = identity_engine()
    if not eng:
        return None, None, note
    with HeavyLock():
        if eng == "insightface":
            r = subprocess.run([py, "-I", IDENTITY_HELPER, "--candidate", cand, "--ref", *refs],
                               capture_output=True, text=True, timeout=600)
        else:
            env = dict(os.environ, LIKENESS_PYTHON=py)
            r = subprocess.run([sys.executable, KEYFRAMES, "score", "--ref", *refs, "--candidate", cand],
                               capture_output=True, text=True, timeout=600, env=env)
    if eng == "insightface":
        if r.returncode != 0:
            return eng, None, "identity helper failed: " + " ".join(r.stderr.strip().splitlines()[-2:])
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return eng, None, "identity helper printed no JSON"
        if res.get("noface"):
            return eng, None, "no face found in the take or the sheet"
        return eng, float(res["distance"]), ""
    m = re.search(r"\tmean ([\d.]+)", r.stdout)
    if not m:
        return eng, None, "no face found (keyframes score)" if "noface" in (r.stdout + r.stderr) else "keyframes score failed"
    return eng, float(m.group(1)), ""


def identity_checks(rules, rid, proj, shot, cand, thr):
    chars = (shot.get("visual") or {}).get("characters") or []
    sheets = [(c, proj.p("sheets", f"{c}.png")) for c in chars]
    sheets = [(c, s) for c, s in sheets if os.path.isfile(s)]
    if not chars:
        return []
    if not sheets:
        return [check(rules, rid, None, None, "skipped: no character sheet in sheets/")]
    worst, notes, eng_used = None, [], None
    for c, sheet in sheets:
        eng, d, note = identity_distance([sheet], cand)
        if eng is None:
            return [check(rules, rid, None, None, f"skipped: {note}")]
        eng_used = eng
        if d is None:
            return [check(rules, rid, None, None, f"skipped: {c}: {note}; check by eye")]
        notes.append(f"{c} {d:.3f}")
        worst = d if worst is None else max(worst, d)
    limit = thr["identity_insightface_max"] if eng_used == "insightface" else thr["identity_dlib_max"]
    return [check(rules, rid, worst <= limit, round(worst, 4),
                  f"{eng_used} distance {', '.join(notes)} (pass at {limit} or less)")]


# ---------- still ----------

def size_check(rules, rid, w, h, W, H, final, later, tol=0.01):
    """A finished still must be the project size. A draft take is made at the model's own generation size,
    so it passes when its aspect matches (within tol, 1% for stills); finishing or the edit scales it."""
    if (w, h) == (W, H):
        return check(rules, rid, True, f"{w}x{h}", f"{w}x{h}, the project size")
    if final or not (w and h and W and H):
        return check(rules, rid, False, f"{w}x{h}", f"want {W}x{H}")
    ok = abs((w / h) / (W / H) - 1) <= tol
    return check(rules, rid, ok, f"{w}x{h}", f"draft at {w}x{h}; {later} to {W}x{H}" if ok else
                 f"aspect of {w}x{h} does not match {W}x{H}")


def ocr_words(text):
    return [w for w in re.split(r"\W+", text.casefold()) if w]


_LABELS = {}


def product_words(proj, shot):
    """The words printed on the shot's product, read by OCR from its sheet images. A product shot
    shows the real label, so IMG-1 does not count that text as generated."""
    pid = ((shot or {}).get("visual") or {}).get("product")
    if not pid:
        return set()
    sheet = read_json(proj.p("sheets", f"{pid}.json"), default={})
    paths = [i.get("path") for i in sheet.get("images") or [] if i.get("path")] or [f"sheets/{pid}.png"]
    words = set()
    for rel in paths:
        img = proj.p(rel)
        if not os.path.isfile(img):
            continue
        if img not in _LABELS:
            lines, _ = run_ocr(img)
            _LABELS[img] = {w for _, t in (lines or []) for w in ocr_words(t)}
        words |= _LABELS[img]
    return words


def still_mechanical(rules, proj, shot, path, thr):
    checks = []
    W, H = proj.size()
    info = probe(path)
    w, h = info["width"], info["height"]
    checks.append(size_check(rules, "IMG-6", w, h, W, H, final=bool(re.search(r"/final-\d+\.png$", path)),
                             later="keyframes finish scales it"))

    ocr_lines, name = run_ocr(path)
    if ocr_lines is None:
        checks.append(check(rules, "IMG-1", None, None, f"skipped: {name}"))
    else:
        found = [t for c, t in ocr_lines
                 if c >= thr["ocr_confidence_min"] and len(re.sub(r"\W", "", t)) >= thr["ocr_chars_min"]]
        label = product_words(proj, shot)
        printed = [t for t in found if label and set(ocr_words(t)) <= label]
        found = [t for t in found if t not in printed]
        note = (f"{name} found text: " + " | ".join(found[:5])) if found else f"{name}: no text found"
        if printed:
            note += "; the product's own label: " + " | ".join(printed[:5])
        checks.append(check(rules, "IMG-1", not found, len(found), note))

    frames = signalstats(path)
    st = frames[0] if frames else {}
    yavg, ymin, ymax = st.get("YAVG", 0.0), st.get("YMIN", 0.0), st.get("YMAX", 0.0)
    black = yavg < thr["black_yavg_max"]
    blank = (ymax - ymin) < thr["blank_range_min"]
    checks.append(check(rules, "IMG-5", not (black or blank), round(yavg, 2),
                        "black frame" if black else "blank frame" if blank else f"luma mean {yavg:.1f}, range {ymin:.0f}-{ymax:.0f}"))

    crop = cropdetect(path)
    if crop and w and h:
        cw, ch = crop[0], crop[1]
        lost = max(1 - cw / w, 1 - ch / h)
        checks.append(check(rules, "IMG-7", lost <= thr["bars_fraction_max"], round(lost, 4), f"cropdetect {cw}x{ch}"))
    else:
        checks.append(check(rules, "IMG-7", True, 0, "cropdetect found no bars"))

    px = pixels(path)
    sats, neutral = [], []
    for r_, g_, b_ in px:
        mx, mn = max(r_, g_, b_), min(r_, g_, b_)
        v = mx / 255.0
        s = (mx - mn) / mx if mx else 0.0
        if v > 0.1:
            sats.append(s)
        if s < 0.15 and 0.15 < v < 0.95:
            neutral.append((r_, b_))
    sat = statistics.mean(sats) if sats else 0.0
    smax = proj.look.get("saturation_max")
    smax = float(smax) if isinstance(smax, (int, float)) else thr["saturation_max_default"]
    checks.append(check(rules, "IMG-3", sat <= smax, round(sat, 3), f"mean saturation {sat:.2f}, ceiling {smax}"))

    warm = warm_look(proj.look)
    cmax = thr["cast_ratio_warm_max"] if warm else thr["cast_ratio_max"]
    if len(neutral) < thr["neutral_share_min"] * len(px):
        checks.append(check(rules, "IMG-2", True, None, "too few neutral pixels to measure a cast"))
    else:
        rm = statistics.mean(r for r, _ in neutral)
        bm = statistics.mean(b for _, b in neutral) or 1.0
        ratio = rm / bm
        ok = (1.0 / cmax) <= ratio <= cmax
        tint = "warm" if ratio > 1 else "cool"
        checks.append(check(rules, "IMG-2", ok, round(ratio, 3),
                            f"R/B {ratio:.2f} in neutral areas ({tint}); allowed {1 / cmax:.2f}-{cmax:.2f}" + (" (warm look)" if warm else "")))

    pal = proj.look.get("palette") or {}
    wanted = [("dominant", hexrgb(pal.get("dominant")), thr["palette_dominant_share_min"]),
              ("accent", hexrgb(pal.get("accent")), thr["palette_accent_share_min"])]
    wanted = [x for x in wanted if x[1]]
    if not wanted:
        checks.append(check(rules, "IMG-4", None, None, "skipped: look.json has no palette"))
    else:
        missing, shares = [], []
        dist2 = thr["palette_distance"] ** 2
        for name_, rgb, need in wanted:
            hit = sum(1 for p in px if (p[0] - rgb[0]) ** 2 + (p[1] - rgb[1]) ** 2 + (p[2] - rgb[2]) ** 2 <= dist2)
            share = hit / len(px)
            shares.append(f"{name_} {share:.1%}")
            if share < need:
                missing.append(name_)
        checks.append(check(rules, "IMG-4", not missing, ", ".join(shares),
                            ("missing: " + ", ".join(missing)) if missing else "palette present"))
    checks.append(testimonial_check(rules, shot))
    return checks


def still_vision_items(rules, proj, shot):
    v = shot.get("visual") or {}
    people = shot_has_people(shot)
    product = v.get("product")
    packshot = proj.p("sheets", f"{product}.png") if product else None
    items = []
    for r in rules.values():
        if r["kind"] != "still" or r["type"] != "vision":
            continue
        w = r.get("when")
        if w == "people" and not people:
            continue
        if w == "text_zone" and not v.get("text_zone"):
            continue
        if w == "product" and not (packshot and os.path.isfile(packshot)):
            continue
        items.append(r["id"])
    return items, (packshot if packshot and os.path.isfile(packshot) else None)


def judge_still(proj, shot, path, rubric, thr, avail):
    rules = rules_by_id(rubric)
    checks = still_mechanical(rules, proj, shot, path, thr)
    items, packshot = still_vision_items(rules, proj, shot)
    images = [path] + ([packshot] if packshot else [])
    note = "Image 1 is the take." + (" Image 2 is the real product packshot." if packshot else "")
    vc, jerr = vision_checks(rules, "still", items, images, shot, proj.look, note, avail)
    checks += vc
    checks += identity_checks(rules, "IMG-21", proj, shot, path, thr)
    return finish(rules, thr, rubric, proj.rel(path), "still", checks, jerr)


def finish(rules, thr, rubric, target, kind, checks, jerr, extra=None):
    score, verdict, capped = score_checks(checks, rules, thr)
    doc = {"version": 1, "rubric": str(rubric["version"]), "target": target, "kind": kind,
           "checks": checks, "score": score, "verdict": verdict}
    if capped:
        doc["capped"] = "a critical check was skipped, so ship is held for a person"
    if jerr:
        doc["judge_error"] = True
    doc["judged_at"] = now()
    if extra:
        doc.update(extra)
    return doc


# ---------- clip ----------

def pick_frames(stats, motion, duration, thr):
    """stats: per-frame signalstats; motion: tblend diff per frame. Returns sorted frame indices."""
    n_frames = len(stats)
    if n_frames == 0:
        return []
    target = int(round((duration or n_frames / 24.0) * thr["frames_per_second"]))
    target = max(4, min(int(thr["frames_max"]), target, n_frames))
    chosen = {0, n_frames - 1}
    gap = max(1, n_frames // (target * 2))
    ranked = sorted(range(len(motion)), key=lambda i: -motion[i].get("YAVG", 0.0))
    for i in ranked:
        if len(chosen) >= max(2, target // 2):
            break
        idx = min(n_frames - 1, i + 1)  # tblend frame i compares frames i and i+1
        if all(abs(idx - c) >= gap for c in chosen):
            chosen.add(idx)
    k = 0
    while len(chosen) < target and k < target * 4:
        for j in range(target):
            if len(chosen) >= target:
                break
            idx = int(round(j * (n_frames - 1) / max(1, target - 1)))
            chosen.add(idx)
        k += target
    return sorted(chosen)[:max(target, 2)]


def extract_frames(path, indices, workdir):
    sel = "+".join(f"eq(n\\,{i})" for i in indices)
    pattern = os.path.join(workdir, "f%03d.png")
    run_ok([ffmpeg(), "-v", "error", "-i", path, "-vf", f"select='{sel}'", "-fps_mode", "vfr", "-an", pattern],
           "ffmpeg frame extraction")
    files = sorted(os.path.join(workdir, f) for f in os.listdir(workdir) if re.fullmatch(r"f\d{3}\.png", f))
    if not files:
        raise Fail("ffmpeg extracted no frames", 1)
    return files


def contact_sheet(frames_dir, count, dest, cols=4, w=270, h=480):
    rows = max(1, math.ceil(count / cols))
    cols = min(cols, count) if count else cols
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp.png"
    run_ok([ffmpeg(), "-v", "error", "-y", "-framerate", "1", "-i", os.path.join(frames_dir, "f%03d.png"),
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,tile={cols}x{rows}",
            "-frames:v", "1", tmp], "ffmpeg contact sheet")
    if not os.path.isfile(tmp):
        raise Fail("ffmpeg wrote no contact sheet", 1)
    os.replace(tmp, dest)
    return dest


def judge_clip(proj, shot, path, rubric, thr, avail, contact_dest):
    rules = rules_by_id(rubric)
    checks = []
    W, H = proj.size()
    info = probe(path)
    checks.append(size_check(rules, "VID-9", info["width"], info["height"], W, H, final=False,
                             later="upscale or the edit scales it", tol=0.02))
    fps_want = float(proj.shots.get("fps") or 24)
    fps = info["fps"] or 0.0
    checks.append(check(rules, "VID-7", abs(fps - fps_want) <= thr["fps_tolerance"] * fps_want + 1e-6,
                        round(fps, 3), f"want {fps_want:g} fps"))
    side = proj.sidecar(path)
    dur = info["duration"] or 0.0
    trim = side.get("trim") if isinstance(side.get("trim"), dict) else None
    usable = (float(trim["end"]) - float(trim["start"])) if trim and "end" in trim and "start" in trim else dur
    need = float(shot.get("duration_ms") or 0) / 1000.0
    checks.append(check(rules, "VID-6", usable >= need * (1 - thr["duration_tolerance"]), round(usable, 3),
                        f"usable {usable:.2f}s, shot needs {need:.2f}s"))
    keep = bool((shot.get("audio") or {}).get("keep_clip_audio"))
    if keep:
        checks.append(check(rules, "VID-8", info["audio"], info["audio"], "shot keeps clip audio" + ("" if info["audio"] else "; clip has none")))
    else:
        checks.append(check(rules, "VID-8", True, info["audio"],
                            "clip audio will be dropped in the edit" if info["audio"] else "no clip audio, none asked"))

    stats = signalstats(path)
    motion = signalstats(path, "tblend=all_mode=difference")
    mvals = [m.get("YAVG", 0.0) for m in motion]
    mean_motion = statistics.mean(mvals) if mvals else 0.0
    checks.append(check(rules, "VID-1", mean_motion >= thr["motion_floor"], round(mean_motion, 3),
                        f"mean inter-frame difference {mean_motion:.2f} (floor {thr['motion_floor']})" +
                        ("; the model made a near-still" if mean_motion < thr["motion_floor"] else "")))
    ys = [s.get("YAVG", 0.0) for s in stats]
    # a jump is a luma step that reverses within the next two frames (flicker), not a steady fade
    jumps = 0
    for i in range(1, len(ys) - 1):
        d1 = ys[i] - ys[i - 1]
        nxt = ys[i + 1] - ys[i] if i + 1 < len(ys) else 0
        nxt2 = ys[i + 2] - ys[i] if i + 2 < len(ys) else nxt
        if abs(d1) >= thr["flicker_jump"] and (d1 * nxt < 0 or d1 * nxt2 < 0):
            jumps += 1
    checks.append(check(rules, "VID-2", jumps <= thr["flicker_jumps_max"], jumps,
                        f"{jumps} luma jumps of {thr['flicker_jump']} or more that reverse"))
    if stats:
        f0, f1 = stats[0], stats[-1]
        dl = abs(f1.get("YAVG", 0) - f0.get("YAVG", 0))
        ds = abs(f1.get("SATAVG", 0) - f0.get("SATAVG", 0))
        ok = dl <= thr["drift_luma_max"] and ds <= thr["drift_sat_max"]
        checks.append(check(rules, "VID-3", ok, round(dl, 2), f"first to last: luma {dl:.1f}, saturation {ds:.1f}"))
    else:
        checks.append(check(rules, "VID-3", False, None, "no frames measured"))

    log = detect_log(path, f"blackdetect=d=0.05:pix_th=0.10,freezedetect=n=-60dB:d={thr['freeze_seconds_max']}")
    blacks = parse_black(log)
    checks.append(check(rules, "VID-4", not blacks, len(blacks),
                        ("black at " + ", ".join(f"{a:.2f}-{b:.2f}s" for a, b in blacks[:4])) if blacks else "no black frames"))
    freezes = parse_freeze(log, dur)
    long_f = [(a, b) for a, b in freezes if b - a >= thr["freeze_seconds_max"]]
    checks.append(check(rules, "VID-5", not long_f, len(long_f),
                        ("frozen " + ", ".join(f"{a:.2f}-{b:.2f}s" for a, b in long_f[:4])) if long_f else "no frozen stretch"))
    checks.append(testimonial_check(rules, shot))

    indices = pick_frames(stats, motion, dur, thr)
    work = tempfile.mkdtemp(prefix="shot-judge-")
    try:
        files = extract_frames(path, indices, work) if indices else []
        if files:
            contact_sheet(work, len(files), contact_dest)
        v = shot.get("visual") or {}
        speech = shot_speaks(shot)
        items = []
        for rid in ("VID-10", "VID-11", "VID-12", "VID-13"):
            if rid == "VID-12" and not speech:
                continue
            items.append(rid)
        jerr = False
        if files:
            vc, e1 = vision_checks(rules, "clip", items, [contact_dest], shot, proj.look,
                                   "Image 1 is a contact sheet of frames sampled from the clip, in time order, left to right and top to bottom.", avail)
            checks += vc
            vc2, e2 = vision_checks(rules, "clip", ["VID-14"], [files[0], files[-1]], shot, proj.look,
                                    "Image 1 is the first frame of the clip and image 2 is the last frame.", avail)
            checks += vc2
            jerr = e1 or e2
            mid = files[len(files) // 2]
            checks += identity_checks(rules, "VID-15", proj, shot, mid, thr)
        else:
            checks += [check(rules, rid, False, None, "no frames could be sampled") for rid in items + ["VID-14"]]
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return finish(rules, thr, rubric, proj.rel(path), "clip", checks, jerr,
                  {"contact": proj.rel(contact_dest) if os.path.isfile(contact_dest) else None,
                   "frames_sampled": len(indices), "motion_mean": round(mean_motion, 3)})


# ---------- shot commands ----------

def run_takes(a, kind):
    proj = Project(a.project)
    shot = proj.shot(a.shot)
    rubric = load_rubric()
    thr = load_thresholds(rubric, a.thresholds)
    takes = proj.takes(a.shot, kind)
    if a.take is not None:
        takes = [t for t in takes if t[0] == a.take]
        if not takes:
            raise Fail(f"take not found: takes/{a.shot}/{kind}-{a.take}", 1)
    if not takes:
        raise Fail(f"no {kind} takes in takes/{a.shot}", 1)
    ffmpeg(), ffprobe()
    avail = None
    results = []
    for n, path in takes:
        jp = proj.judge_path(a.shot, path)
        if os.path.isfile(jp) and not a.rejudge:
            doc = read_json(jp)
            reused = True
        else:
            if avail is None:
                avail = vision_available()
            contact = os.path.splitext(jp)[0] + ".contact.png"
            if a.rejudge:
                keep_history(jp)
                if kind == "clip":
                    keep_history(contact)
            if kind == "still":
                doc = judge_still(proj, shot, path, rubric, thr, avail)
            else:
                doc = judge_clip(proj, shot, path, rubric, thr, avail, contact)
            write_json(jp, doc)
            reused = False
        results.append((n, path, doc))
        failed = [c["id"] for c in doc["checks"] if c["pass"] is False]
        skipped = [c["id"] for c in doc["checks"] if c["pass"] is None]
        out("target", doc["target"])
        out("score", doc["score"])
        out("verdict", doc["verdict"])
        out("failed", ",".join(failed) or "none")
        out("skipped", ",".join(skipped) or "none")
        out("judge", proj.rel(jp) + (" (cached; --rejudge to run again)" if reused else ""))
    passing = [r for r in results if r[2]["verdict"] != "block"]
    if a.all:
        if passing:
            order = {"ship": 0, "hold": 1}
            best = sorted(passing, key=lambda r: (order[r[2]["verdict"]], -r[2]["score"], r[0]))[0]
            best_rel = proj.rel(best[1])
            st = shot.get("status") or {}
            cur = st.get(kind)
            # keep a finished still, a trimmed or an upscaled clip that was made from the same best take
            kept = cur if cur and cur != best_rel and source_take(proj, cur) == best_rel else best_rel
            stage = "approved" if st.get("stage") == "approved" and cur == kept and best[2]["verdict"] == "ship" else "judged"
            fields = {kind: kept, "score": best[2]["score"], "verdict": best[2]["verdict"], "stage": stage}
            proj.save_shot_status(a.shot, **fields)
            out("best", best_rel)
            if kept != best_rel:
                out(f"status.{kind}", kept)
            out("status.score", best[2]["score"])
            out("status.verdict", best[2]["verdict"])
        else:
            top = max(results, key=lambda r: r[2]["score"])
            proj.save_shot_status(a.shot, score=top[2]["score"], verdict="block", stage="failed")
            out("best", "none")
            out("status.verdict", "block")
    if not passing:
        print(f"error: no {kind} take of {a.shot} passes. Run retry-plan --shot {a.shot}.", file=sys.stderr)
        return 5
    return 0


TAKE_RE = re.compile(r"takes/[^/]+/(?:still|clip)-\d+\.(?:png|mp4)")
MADE_RE = re.compile(r"takes/(s\d+)/(?:(?:still|clip)-\d+|final-\d+|kept-\d+(?:-\d+)?|up-\d+)\.(?:png|mp4)")


def source_take(proj, rel):
    """The still-<n> or clip-<n> take a finished still, a trimmed clip or an upscaled clip was made from.
    keyframes writes from_take in final-<k>.json; local-video writes source in kept-<n>.json and up-<n>.json."""
    seen = 0
    while rel and not TAKE_RE.fullmatch(rel) and seen < 4:
        side = proj.sidecar(proj.p(rel))
        rel = side.get("from_take") or side.get("source")
        seen += 1
    return rel if rel and TAKE_RE.fullmatch(rel) else None


def cmd_still(a):
    return run_takes(a, "still")


def cmd_clip(a):
    return run_takes(a, "clip")


# ---------- final ----------

def words(text):
    return set(w for w in re.findall(r"\w+", (text or "").lower()) if len(w) > 2)


def originality(proj, against):
    mine = words(" ".join(str((s.get("visual") or {}).get("first_frame") or "") + " " + str((s.get("visual") or {}).get("description") or "")
                          for s in proj.shots.get("shots", [])))
    script = read_json(proj.p("script.json"), {})
    hook = next((h for h in script.get("hooks", []) if h.get("id") == script.get("chosen_hook")), {})
    mine_hook = words(" ".join(str(hook.get(k) or "") for k in ("visual", "spoken", "text")))
    worst, name = 0.0, None
    for other in against:
        od = os.path.abspath(os.path.expanduser(other))
        sj = read_json(os.path.join(od, "shots.json"), {})
        theirs = words(" ".join(str((s.get("visual") or {}).get("first_frame") or "") + " " + str((s.get("visual") or {}).get("description") or "")
                                for s in sj.get("shots", [])))
        osc = read_json(os.path.join(od, "script.json"), {})
        oh = next((h for h in osc.get("hooks", []) if h.get("id") == osc.get("chosen_hook")), {})
        their_hook = words(" ".join(str(oh.get(k) or "") for k in ("visual", "spoken", "text")))
        j1 = len(mine & theirs) / len(mine | theirs) if (mine | theirs) else 0.0
        j2 = len(mine_hook & their_hook) / len(mine_hook | their_hook) if (mine_hook | their_hook) else 0.0
        o = max(j1, j2)
        if o > worst:
            worst, name = o, other
    return worst, name


def cv(values):
    values = [v for v in values if v > 0]
    if len(values) < 2:
        return 0.0
    m = statistics.mean(values)
    return statistics.pstdev(values) / m if m else 0.0


def kept_take(shot):
    st = shot.get("status") or {}
    return st.get("clip") or st.get("still")


def cmd_final(a):
    proj = Project(a.project)
    rubric = load_rubric()
    rules = rules_by_id(rubric)
    thr = load_thresholds(rubric, a.thresholds)
    final = proj.p("out", "final.mp4")
    if not os.path.isfile(final):
        raise Fail("missing out/final.mp4: run reel-assemble first", 1)
    ffmpeg(), ffprobe()
    info = probe(final)
    shots = proj.shots.get("shots", [])
    checks = []
    W, H = proj.size()
    checks.append(check(rules, "EDT-4", (info["width"], info["height"]) == (W, H), f"{info['width']}x{info['height']}", f"want {W}x{H}"))
    fps_want = float(proj.shots.get("fps") or 24)
    fps = info["fps"] or 0.0
    checks.append(check(rules, "EDT-5", abs(fps - fps_want) <= thr["fps_tolerance"] * fps_want + 1e-6, round(fps, 3), f"want {fps_want:g} fps"))
    dur = info["duration"] or 0.0
    plan_s = float(proj.shots.get("duration_ms") or sum(int(s.get("duration_ms") or 0) for s in shots)) / 1000.0
    checks.append(check(rules, "EDT-11", abs(dur - plan_s) <= thr["final_duration_tolerance_s"], round(dur, 3), f"planned {plan_s:.2f}s"))

    lufs = tp = None
    if info["audio"]:
        r = run_ok([ffmpeg(), "-hide_banner", "-nostats", "-i", final, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], "ffmpeg ebur128")
        li = re.findall(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", r.stderr)
        pk = re.findall(r"Peak:\s+(-?[\d.]+|-inf)\s+dBFS", r.stderr)
        lufs = float(li[-1]) if li and li[-1] != "-inf" else None
        tp = float(pk[-1]) if pk and pk[-1] != "-inf" else None
    if lufs is None:
        checks.append(check(rules, "AUD-1", False, None, "no audio or no loudness reading"))
        checks.append(check(rules, "AUD-2", False, None, "no audio or no true peak reading"))
    else:
        checks.append(check(rules, "AUD-1", abs(lufs - thr["lufs_target"]) <= thr["lufs_tolerance"], lufs,
                            f"integrated {lufs} LUFS, want {thr['lufs_target']} +/- {thr['lufs_tolerance']}"))
        checks.append(check(rules, "AUD-2", tp is not None and tp < thr["true_peak_max"], tp,
                            f"true peak {tp} dBTP, want under {thr['true_peak_max']}"))

    log = detect_log(final, f"blackdetect=d=0.1:pix_th=0.10,freezedetect=n=-60dB:d={thr['freeze_seconds_max']}")
    blacks = parse_black(log)
    checks.append(check(rules, "EDT-2", not blacks, len(blacks),
                        ("black at " + ", ".join(f"{x:.2f}-{y:.2f}s" for x, y in blacks[:4])) if blacks else "no black gaps"))
    freezes = parse_freeze(log, dur)
    first = [(x, y) for x, y in freezes if x <= 0.05]
    checks.append(check(rules, "EDT-3", not first, round(first[0][1] - first[0][0], 3) if first else 0,
                        f"first frame frozen for {first[0][1] - first[0][0]:.2f}s" if first else "first frame moves"))

    r = run_ok([ffmpeg(), "-v", "error", "-i", final, "-vf", f"select='gt(scene\\,{thr['scene_cut']})',metadata=print:file=-",
                "-an", "-f", "null", "-"], "ffmpeg scene detection")
    cuts = [f["t"] for f in parse_metadata(r.stdout)]
    planned = [float(s.get("duration_ms") or 0) / 1000.0 for s in shots]
    if cuts:
        bounds = [0.0] + sorted(cuts) + [dur]
        measured = [b - a_ for a_, b in zip(bounds, bounds[1:]) if b - a_ > 0.05]
        var = cv(measured)
        src = f"{len(cuts)} cuts detected"
    else:
        var = cv(planned)
        src = "no cuts detected; planned durations used"
    checks.append(check(rules, "EDT-1", var >= thr["length_cv_min"], round(var, 3),
                        f"shot length variation {var:.2f} (want {thr['length_cv_min']} or more), {src}"))

    cap = proj.p("captions", "captions.json")
    if os.path.isfile(cap):
        cj = read_json(cap)
        items = cj.get("captions") or []
        missing = [c.get("file") for c in items if not c.get("file") or not os.path.isfile(os.path.join(proj.p("captions"), c["file"]))]
        late = [c for c in items if float(c.get("end") or 0) > dur + 0.5]
        ok = bool(items) and not missing and not late
        note = "captions ready" if ok else ("no captions in captions.json" if not items else
                                            f"missing caption files: {', '.join(map(str, missing[:3]))}" if missing else "captions run past the end")
        checks.append(check(rules, "EDT-6", ok, len(items), note))

    gen = [s for s in shots if shot_generated(s)]
    for s in shots:
        tk = kept_take(s)
        if tk and s not in gen and proj.sidecar(proj.p(tk)).get("ai_generated"):
            gen.append(s)
    realistic = [s for s in gen if not shot_stylised(s)]
    need_label = bool(realistic)
    label = proj.shots.get("ai_label") is True
    checks.append(check(rules, "EDT-7", label or not need_label, label,
                        f"{len(realistic)} realistic generated shot(s); ai_label is {proj.shots.get('ai_label')}" if need_label
                        else ("generated shots are all stylised" if gen else "no generated shots")))

    anchors = [x for x in (proj.brief.get("real_anchors") or []) if x in ("packshot", "footage", "person")]
    if anchors:
        used = []
        for s in shots:
            v = s.get("visual") or {}
            if v.get("type") == "footage":
                used.append(s["id"])
            elif "packshot" in anchors and v.get("product") and os.path.isfile(proj.p("sheets", f"{v['product']}.png")):
                used.append(s["id"])
        checks.append(check(rules, "EDT-8", bool(used), ",".join(used) or None,
                            f"real anchor in {', '.join(used)}" if used else f"brief lists {', '.join(anchors)} but no shot uses real material"))

    blocked = [s["id"] for s in shots if (s.get("status") or {}).get("verdict") == "block"]
    unjudged = [s["id"] for s in shots if s.get("visual", {}).get("type") in GENERATED_TYPES and not (s.get("status") or {}).get("verdict")]
    checks.append(check(rules, "EDT-9", not blocked, ",".join(blocked) or None,
                        ("blocked shots: " + ", ".join(blocked)) if blocked else
                        ("not judged: " + ", ".join(unjudged)) if unjudged else "every shot passed its judge"))
    if unjudged and not blocked:
        checks[-1]["pass"] = None
        checks[-1]["note"] = "skipped for " + ", ".join(unjudged) + ": not judged yet"

    t22 = [testimonial_check(rules, s) for s in shots]
    bad = [c for c in t22 if c["pass"] is False]
    checks.append(bad[0] if bad else t22[0] if t22 else check(rules, "IMG-22", True, None, "no shots"))

    if a.against:
        o, name = originality(proj, a.against)
        checks.append(check(rules, "EDT-10", o <= thr["originality_overlap_max"], round(o, 3),
                            f"largest word overlap {o:.2f} with {name}" if name else "no overlap"))

    total_ms = sum(int(s.get("duration_ms") or 0) for s in shots) or 1
    share = round(sum(int(s.get("duration_ms") or 0) for s in gen) / total_ms, 3)

    contact = proj.p("out", "contact.png")
    keep_history(contact)
    work = tempfile.mkdtemp(prefix="shot-judge-final-")
    try:
        k = 0
        for s in shots:
            t = (float(s.get("start_ms") or 0) + float(s.get("duration_ms") or 0) / 2) / 1000.0
            t = min(max(0.0, t), max(0.0, dur - 0.05))
            k += 1
            run_ok([ffmpeg(), "-v", "error", "-ss", f"{t:.3f}", "-i", final, "-frames:v", "1",
                    os.path.join(work, f"f{k:03d}.png")], "ffmpeg shot frame")
        if k:
            contact_sheet(work, k, contact, cols=min(k, 6), w=216, h=384)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    doc = finish(rules, thr, rubric, "out/final.mp4", "final", checks, False,
                 {"contact": "out/contact.png" if os.path.isfile(contact) else None, "generated_share": share,
                  "cuts": cuts, "lufs": lufs, "true_peak": tp, "duration_s": round(dur, 3)})
    jp = proj.p("judge", "final.json")
    keep_history(jp)
    write_json(jp, doc)
    write_receipt(proj, doc, info)
    failed = [c["id"] for c in checks if c["pass"] is False]
    out("target", "out/final.mp4")
    out("score", doc["score"])
    out("verdict", doc["verdict"])
    out("failed", ",".join(failed) or "none")
    out("generated_share", share)
    out("contact", doc["contact"])
    out("judge", "judge/final.json")
    out("receipt", "receipt.json")
    if doc["verdict"] == "block":
        print("error: the final is blocked. Fix the failed checks before the person reviews it.", file=sys.stderr)
        return 5
    return 0


def write_receipt(proj, doc, info):
    old = read_json(proj.p("receipt.json"), {})
    stages = {}
    shots_out = []
    for s in proj.shots.get("shots", []):
        counts = {}
        for kind in ("still", "clip"):
            takes = proj.takes(s["id"], kind)
            counts[kind] = len(takes)
            for _, path in takes:
                sc = proj.sidecar(path)
                name = "stills" if kind == "still" else "clips"
                if isinstance(sc.get("seconds"), (int, float)):
                    st = stages.setdefault(name, {"name": name, "seconds": 0.0, "peak_gb": None})
                    st["seconds"] += float(sc["seconds"])
                    if isinstance(sc.get("peak_gb"), (int, float)):
                        st["peak_gb"] = max(st["peak_gb"] or 0.0, float(sc["peak_gb"]))
        kept = kept_take(s)
        sc = proj.sidecar(proj.p(kept)) if kept else {}
        v = s.get("visual") or {}
        st = s.get("status") or {}
        jf = proj.judge_path(s["id"], kept) if kept else None
        judge_score = read_json(jf, {}).get("score") if jf and os.path.isfile(jf) else None
        shots_out.append({
            "id": s["id"],
            "model": sc.get("model") or v.get("model"),
            "seed": sc.get("seed") if sc.get("seed") is not None else v.get("seed"),
            "takes_made": counts["still"] + counts["clip"],
            "takes": counts,
            "take_kept": kept,
            "score": st.get("score") if st.get("score") is not None else judge_score,
            "verdict": st.get("verdict"),
        })
    for st in stages.values():
        st["seconds"] = round(st["seconds"], 1)
    rec = {
        "version": 1,
        "asked": proj.brief.get("one_idea") or proj.brief.get("goal") or "",
        "stages": list(stages.values()),
        "shots": shots_out,
        "final": {"path": "out/final.mp4", "duration_s": round(info["duration"] or 0.0, 3), "lufs": doc.get("lufs"),
                  "true_peak": doc.get("true_peak"), "score": doc["score"], "verdict": doc["verdict"]},
        "ai_label": proj.shots.get("ai_label"),
        "generated_share": doc.get("generated_share"),
        "judge": {"rubric": doc["rubric"], "model": judge_model(), "file": "judge/final.json"},
        "gates": old.get("gates", []),
    }
    write_json(proj.p("receipt.json"), rec)


# ---------- gate ----------

def cmd_gate(a):
    proj = Project(a.project)
    if a.shot and a.target:
        raise Fail("give --shot or --target, not both", 2)
    if a.shot:
        st = proj.shot(a.shot).get("status") or {}
        target = st.get("clip") or st.get("still")
        if not target:
            raise Fail(f"{a.shot} has no chosen take (status.clip or status.still): judge its takes first", 1)
    else:
        target = a.target or "out/final.mp4"
    if target == "out/final.mp4":
        jp = proj.p("judge", "final.json")
        if not os.path.isfile(proj.p("receipt.json")):
            raise Fail("no receipt.json: run final first", 1)
    else:
        m = MADE_RE.fullmatch(target)
        if not m:
            raise Fail("--target must be out/final.mp4 or takes/<shot>/<still|clip|final|kept|up>-<n>.<png|mp4>", 2)
        if not os.path.isfile(proj.p(target)):
            raise Fail(f"{target} does not exist", 1)
        src = source_take(proj, target)  # the judge file belongs to the take it was made from
        jp = proj.p("judge", m.group(1), os.path.splitext(os.path.basename(src or target))[0] + ".json")
    judged = read_json(jp, {})
    jv = judged.get("verdict")
    row = {"at": now(), "target": target, "verdict": a.verdict, "judge_verdict": jv, "note": a.note or ""}
    rec = read_json(proj.p("receipt.json"), {"version": 1})
    rec.setdefault("gates", []).append(row)
    if target == "out/final.mp4":
        rec["human"] = row
    write_json(proj.p("receipt.json"), rec)
    if target != "out/final.mp4" and a.verdict == "ship":
        sid = target.split("/")[1]
        kind = "clip" if target.endswith(".mp4") else "still"
        proj.save_shot_status(sid, **{kind: target, "verdict": "ship", "stage": "approved"})
        out("approved", sid)
    elif target == "out/final.mp4" and a.verdict == "ship":
        data = read_json(proj.shots_path)
        for s in data.get("shots", []):
            st = s.setdefault("status", {})
            if st.get("verdict") in ("ship", "hold"):
                st["stage"] = "approved"
        write_json(proj.shots_path, data)
    out("target", target)
    out("verdict", a.verdict)
    out("judge_verdict", jv)
    if jv != a.verdict:
        fb = {"at": row["at"], "target": target, "kind": judged.get("kind"), "rubric": judged.get("rubric"),
              "rules": [c["id"] for c in judged.get("checks", []) if c.get("pass") is False],
              "judge_score": judged.get("score"), "judge_verdict": jv, "human_verdict": a.verdict, "note": a.note or ""}
        append_jsonl(proj.p("judge", "feedback.jsonl"), fb)
        out("feedback", "judge/feedback.jsonl")
    out("receipt", "receipt.json")
    return 0


# ---------- retry plan ----------

def cmd_retry(a):
    proj = Project(a.project)
    shot = proj.shot(a.shot)
    rubric = load_rubric()
    rules = rules_by_id(rubric)
    thr = load_thresholds(rubric, a.thresholds)
    jdir = proj.p("judge", a.shot)
    kind = a.kind
    if not kind:
        kind = "clip" if os.path.isdir(jdir) and any(re.fullmatch(r"clip-\d+\.json", f) for f in os.listdir(jdir)) else "still"
    files = []
    if os.path.isdir(jdir):
        for f in os.listdir(jdir):
            m = re.fullmatch(rf"{kind}-(\d+)\.json", f)
            if m:
                files.append((int(m.group(1)), os.path.join(jdir, f)))
    if not files:
        raise Fail(f"no {kind} judge files for {a.shot}: run {kind} first", 1)
    n, latest = max(files)
    doc = read_json(latest)
    state_path = os.path.join(jdir, "retry.json")
    state = read_json(state_path, {"version": 1, "shot": a.shot, "rounds": []})
    rounds = state.get("rounds", [])
    out("shot", a.shot)
    out("kind", kind)
    out("from", doc.get("target"))
    if doc.get("verdict") == "ship":
        out("action", "none")
        out("note", "the latest take ships; nothing to retry")
        return 0
    if doc.get("judge_error"):
        out("action", "rejudge")
        out("command", f"shot_judge.py {kind} --project {a.project} --shot {a.shot} --take {n} --rejudge")
        out("note", "the vision judge gave no usable answer; rerun it before changing the take (not counted as a round)")
        return 0
    limit = int(thr["retry_rounds_max"])
    if len(rounds) >= limit:
        out("rounds", len(rounds))
        out("action", "ask_user")
        out("note", f"{limit} retry rounds used for {a.shot}. Show the person the contact sheet and the failed checks and ask what to change.")
        return 5
    failed = [c for c in doc.get("checks", []) if c.get("pass") is False]
    rnd = len(rounds) + 1
    side = proj.sidecar(proj.p(doc["target"]))
    seed = side.get("seed")
    seed = seed if isinstance(seed, int) else 0
    new_seed = (seed * 31 + rnd * 7919 + 17) % 2147483647
    hints, negs, notes = [], [], []
    switch = rnd >= limit
    for c in failed:
        r = rules.get(c["id"], {})
        rt = r.get("retry") or {}
        if rt.get("hint"):
            hints.append(fmt_ctx(rt["hint"], shot, proj.look))
        if rt.get("negative"):
            negs.append(rt["negative"])
        if rt.get("switch_model") and any(x.get("from_rule") == c["id"] for x in rounds):
            switch = True
        notes.append(f"{c['id']}: {c.get('note') or r.get('text')}")
    plan = {"round": rnd, "at": now(), "from": doc.get("target"), "score": doc.get("score"), "verdict": doc.get("verdict"),
            "failed": [c["id"] for c in failed], "seed": new_seed, "hints": hints, "negative": negs}
    sat_fail = next((c for c in failed if c["id"] == "IMG-3"), None)
    if sat_fail:
        smax = proj.look.get("saturation_max")
        smax = float(smax) if isinstance(smax, (int, float)) else thr["saturation_max_default"]
        plan["saturation_target"] = round(smax - 0.05, 2)
    if switch:
        cur = side.get("model") or (shot.get("visual") or {}).get("model")
        options = [m for m in rubric.get("models", {}).get(kind, []) if m != cur]
        if options:
            plan["model"] = options[0]
    if failed:
        plan["from_rule"] = failed[0]["id"]
    rounds.append(plan)
    state["rounds"] = rounds
    write_json(state_path, state)
    out("round", f"{rnd}/{limit}")
    out("seed", new_seed)
    for h in hints:
        out("hint", h)
    if negs:
        out("negative", ", ".join(negs))
    if "saturation_target" in plan:
        out("saturation_target", plan["saturation_target"])
    if "model" in plan:
        out("model", plan["model"])
    for nline in notes:
        out("failed", nline)
    out("action", "retake")
    out("plan", proj.rel(state_path))
    return 0


# ---------- doctor ----------

def cmd_doctor(a):
    rows = {}
    for env, name in (("FFMPEG_BIN", "ffmpeg"), ("FFPROBE_BIN", "ffprobe")):
        try:
            rows[name] = exe(env, name)
        except Fail:
            rows[name] = "missing"
    cmd, name, note = ocr_command()
    rows["ocr"] = name if cmd else "missing"
    rows["ocr_cmd"] = " ".join(cmd) if cmd else note
    ok, why = vision_available()
    rows["judge_python"] = judge_python()
    rows["judge"] = "ok" if ok else "missing"
    if not ok:
        rows["judge_note"] = why
    model = judge_model()
    rows["judge_model"] = model
    if os.path.isdir(os.path.expanduser(model)):
        rows["judge_model_cached"] = "yes"
    else:
        hub = os.path.join(os.path.expanduser(os.environ.get("HF_HOME") or "~/.cache/huggingface"), "hub")
        rows["judge_model_cached"] = "yes" if os.path.isdir(os.path.join(hub, "models--" + model.replace("/", "--"))) else "no"
    eng, py, note = identity_engine()
    rows["identity"] = eng or "missing"
    if not eng:
        rows["identity_note"] = note
    rows["rubric"] = str(load_rubric().get("version"))
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for k, v in rows.items():
            out(k, v)
    return 0 if rows["ffmpeg"] != "missing" and rows["ffprobe"] != "missing" else 4


# ---------- calibrate ----------

def evaluate(proj, target, rubric, thr, avail):
    if target == "out/final.mp4" or target.endswith("final.mp4"):
        raise Fail("calibrate judges still and clip takes; label finals with gate instead", 2)
    m = re.fullmatch(r"takes/(s\d+)/(still|clip)-(\d+)\.(png|mp4)", target)
    if not m:
        raise Fail(f"bad target in labels: {target}", 1)
    shot = proj.shot(m.group(1))
    path = proj.p(target)
    if not os.path.isfile(path):
        raise Fail(f"take not found: {target}", 1)
    if m.group(2) == "still":
        return judge_still(proj, shot, path, rubric, thr, avail)
    tmpd = tempfile.mkdtemp(prefix="shot-judge-cal-")
    try:
        return judge_clip(proj, shot, path, rubric, thr, avail, os.path.join(tmpd, "contact.png"))
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


def best_cut(pairs, pass_if):
    """pairs: (value, human_ok). Find the threshold that best separates them. Returns (threshold, agreement)."""
    vals = sorted(set(v for v, _ in pairs))
    if not vals:
        return None, None
    cands = vals + [vals[-1] + 1e-6, vals[0] - 1e-6]
    best = (None, -1)
    for t in cands:
        agree = 0
        for v, ok in pairs:
            passes = v <= t if pass_if == "below" else v >= t
            agree += (passes == ok)
        if agree > best[1]:
            best = (t, agree)
    return round(best[0], 4), round(best[1] / len(pairs), 3)


def cmd_calibrate(a):
    rubric = load_rubric()
    rules = rules_by_id(rubric)
    thr = load_thresholds(rubric, a.thresholds)
    rows = []
    with open(os.path.expanduser(a.labels), encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                raise Fail(f"labels line {i} is not JSON", 1)
    if not rows:
        raise Fail("no labels", 1)
    ffmpeg(), ffprobe()
    avail = vision_available()
    projects = {}
    results = []
    for row in rows:
        hv = row.get("human_verdict")
        if hv not in VERDICTS:
            raise Fail(f"human_verdict must be ship, hold or block: {row}", 1)
        pd = row.get("project") or a.project
        if not pd:
            raise Fail("each label needs project, or pass --project", 2)
        proj = projects.get(pd) or Project(pd)
        projects[pd] = proj
        doc = evaluate(proj, row["target"], rubric, thr, avail)
        results.append((row, doc))
    n = len(results)
    exact = sum(1 for r, d in results if d["verdict"] == r["human_verdict"]) / n
    ship = sum(1 for r, d in results if (d["verdict"] == "ship") == (r["human_verdict"] == "ship")) / n
    per_rule = {}
    for r, d in results:
        bad = r["human_verdict"] != "ship"
        for c in d["checks"]:
            pr = per_rule.setdefault(c["id"], {"fired": 0, "true": 0, "bad": 0, "caught": 0, "pairs": []})
            if c["pass"] is None:
                continue
            if bad:
                pr["bad"] += 1
            if c["pass"] is False:
                pr["fired"] += 1
                if bad:
                    pr["true"] += 1
            if c["pass"] is False and bad:
                pr["caught"] += 1
            if isinstance(c.get("value"), (int, float)) and not isinstance(c.get("value"), bool):
                pr["pairs"].append((float(c["value"]), not bad))
    report = {"labels": n, "agreement": round(exact, 3), "ship_agreement": round(ship, 3), "rules": {}, "suggest": {}}
    pairs = [(float(d["score"]), r["human_verdict"] == "ship") for r, d in results]
    t, ag = best_cut(pairs, "above")
    report["suggest"]["ship"] = int(math.ceil(t)) if t is not None else thr["ship"]
    report["suggest_agreement"] = {"ship": ag}
    for rid, pr in sorted(per_rule.items()):
        report["rules"][rid] = {
            "fired": pr["fired"],
            "precision": round(pr["true"] / pr["fired"], 3) if pr["fired"] else None,
            "recall": round(pr["caught"] / pr["bad"], 3) if pr["bad"] else None,
        }
        th = rules.get(rid, {}).get("threshold")
        if th and len(pr["pairs"]) >= 2:
            tv, tag = best_cut(pr["pairs"], th["pass_if"])
            if tv is not None:
                report["suggest"][th["key"]] = tv
                report["suggest_agreement"][th["key"]] = tag
    if a.out:
        dest = os.path.expanduser(a.out)
        if os.path.exists(dest):
            raise Fail(f"refusing to overwrite {dest}", 1)
        write_json(dest, {"version": 1, "from_labels": n, "thresholds": report["suggest"]})
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        out("labels", n)
        out("agreement", report["agreement"])
        out("ship_agreement", report["ship_agreement"])
        for rid, r in report["rules"].items():
            out(f"rule.{rid}", f"fired={r['fired']} precision={r['precision']} recall={r['recall']}")
        for k, v in report["suggest"].items():
            out(f"suggest.{k}", v)
        if a.out:
            out("thresholds", a.out)
    return 0


# ---------- main ----------

def main(argv=None):
    p = argparse.ArgumentParser(prog="shot_judge.py", description="Judge Reel takes and finals.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("still", cmd_still), ("clip", cmd_clip)):
        s = sub.add_parser(name)
        s.add_argument("--project", required=True)
        s.add_argument("--shot", required=True)
        g = s.add_mutually_exclusive_group(required=True)
        g.add_argument("--take", type=int)
        g.add_argument("--all", action="store_true")
        s.add_argument("--rejudge", action="store_true", help="judge again; the old judge file moves to judge/<shot>/history/")
        s.add_argument("--thresholds")
        s.set_defaults(fn=fn)
    s = sub.add_parser("final")
    s.add_argument("--project", required=True)
    s.add_argument("--against", nargs="+", help="earlier project folders in the series")
    s.add_argument("--thresholds")
    s.set_defaults(fn=cmd_final)
    s = sub.add_parser("gate")
    s.add_argument("--project", required=True)
    s.add_argument("--verdict", required=True, choices=VERDICTS)
    s.add_argument("--note")
    s.add_argument("--target", help="out/final.mp4 (default) or takes/<shot>/<take>")
    s.add_argument("--shot", help="approve (or reject) the shot's chosen take: status.clip, else status.still")
    s.set_defaults(fn=cmd_gate)
    s = sub.add_parser("retry-plan")
    s.add_argument("--project", required=True)
    s.add_argument("--shot", required=True)
    s.add_argument("--kind", choices=("still", "clip"))
    s.add_argument("--thresholds")
    s.set_defaults(fn=cmd_retry)
    s = sub.add_parser("doctor")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_doctor)
    s = sub.add_parser("calibrate")
    s.add_argument("--labels", required=True)
    s.add_argument("--project", help="project for labels that do not name one")
    s.add_argument("--thresholds")
    s.add_argument("--out", help="write suggested thresholds to this new file")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_calibrate)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return e.code
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
