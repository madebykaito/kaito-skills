#!/usr/bin/env python3
"""Voiceover: one TTS request per line, trim, short fades, loudnorm, timed parts and word timings.

Usage: voiceover.py --lines lines.json --out-dir DIR [--engine NAME] [--owner ID]
                    [--voice NAME] [--language CODE] [--cloud-ok] [--lufs -16] [--breath 0.12]
       voiceover.py --project DIR [--lines FILE] [--engine NAME] [--align auto|mlx|whisper|none] [--redo]
       voiceover.py --list-engines

lines.json: {"language": "bn-IN", "voice": "...", "lines": [{"id": "l01", "text": "...", "tone": "warm", "pause_after": 0.3}]}
(a bare list of lines also works). Writes DIR/voice.wav (48 kHz mono, -16 LUFS), DIR/lines/lineNN.wav,
DIR/parts.json, DIR/words.json and DIR/stats.json. --project reads lines.json or script.json in the project,
writes voice/ there and sets vo.measured_ms in shots.json.
Exit codes: 0 ok, 1 error, 2 usage, 3 needs consent or refused (lock busy, output exists), 4 engine not found.
Python 3 standard library and ffmpeg only.
"""
import argparse
import base64
import contextlib
import json
import math
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.parse
import urllib.request
import zlib

SR = 48000
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse")
SVARA_MODEL = "kenpath/svara-tts-v1"
PARLER_MODEL = "ai4bharat/indic-parler-tts"
SARVAM_API = "https://api.sarvam.ai/text-to-speech"
ALIGN_MODEL = "mlx-community/Qwen3-ForcedAligner-0.6B-8bit"
LOCK_PATH = "/tmp/kaito-heavy.lock"
HOME = pathlib.Path(os.environ.get("HOME") or str(pathlib.Path.home()))
FADE_IN, FADE_OUT = 0.012, 0.025  # seconds; no click where two line clips meet

# svara has no tone control (emotion tags made generation hang), so tone only reaches parler and sarvam.
PARLER_TONE = {
    "neutral": "speaks in a clear, even tone",
    "warm": "speaks in a warm, friendly tone",
    "excited": "speaks in an excited, energetic tone, slightly fast",
    "calm": "speaks in a calm, soft, unhurried tone",
    "serious": "speaks in a serious, measured tone",
}
SARVAM_TONE = {  # pitch, pace, loudness
    "neutral": (0, 1.0, 1.0),
    "warm": (0.05, 1.0, 1.0),
    "excited": (0.1, 1.2, 1.1),
    "calm": (-0.05, 0.9, 0.95),
    "serious": (-0.1, 0.95, 1.0),
}
# Engines with no tone input get the line's tone as pace: a small tempo change after synthesis.
TONE_TEMPO = {"neutral": 1.0, "warm": 1.0, "excited": 1.05, "calm": 0.96, "serious": 0.98}
RUMIK_TONE = {"neutral": "clear and even", "warm": "warm and friendly", "excited": "excited and energetic",
              "calm": "calm and soft", "serious": "serious and measured"}
CHATTERBOX_TONE = {"neutral": 0.4, "warm": 0.5, "excited": 0.7, "calm": 0.3, "serious": 0.35}
SVARA_VOICE = {"bn": "Bengali (Female)", "en": "English (India) (Female)", "hi": "Hindi (Female)"}
LANG_NAME = {"as": "Assamese", "bn": "Bengali", "en": "English", "gu": "Gujarati", "hi": "Hindi", "kn": "Kannada",
             "ml": "Malayalam", "mr": "Marathi", "or": "Odia", "od": "Odia", "pa": "Punjabi", "ta": "Tamil",
             "te": "Telugu", "ur": "Urdu"}
# Qwen3-ForcedAligner languages, from its README in mlx-audio (December 2026). No Indic language is listed.
ALIGN_LANGS = {"zh": "Chinese", "yue": "Cantonese", "en": "English", "de": "German", "es": "Spanish", "fr": "French",
               "it": "Italian", "pt": "Portuguese", "ru": "Russian", "ko": "Korean", "ja": "Japanese"}

# The engine table. $KAITO_HOME/voice/engines.json may override a row or add an mlx row after a listening test:
# {"engines": {"rumik": {"voice": "Siya"}, "my-voice": {"kind": "mlx", "model": "org/model", "tone": "tempo"}}}
ENGINE_TABLE = {
    "svara": {"kind": "svara", "model": SVARA_MODEL, "tone": "tempo", "local": True},
    "parler": {"kind": "parler", "model": PARLER_MODEL, "tone": "description", "local": True},
    "sarvam": {"kind": "sarvam", "model": "bulbul:v4-flash", "tone": "prosody", "local": False},
    "maya2": {"kind": "mlx", "model": "maya-research/maya2-native", "voice": "Ahana", "lang_flag": True,
              "tone": "tempo", "local": True,
              "languages": ["as", "bn", "en", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te"]},
    "rumik": {"kind": "mlx", "model": "rumik-ai/rumik-oss-1-mlx-8bit", "voice": "Ira", "lang_flag": False,
              "tone": "instruct", "local": True, "languages": None},
    "chatterbox": {"kind": "mlx", "model": "mlx-community/chatterbox-multilingual-v3", "voice": None,
                   "lang_flag": True, "tone": "exaggeration", "local": True,
                   "languages": ["ar", "da", "de", "el", "en", "es", "fi", "fr", "he", "hi", "it", "ja", "ko", "ms",
                                 "nl", "no", "pl", "pt", "ru", "sv", "sw", "tr", "zh"]},
}
KINDS = {"svara", "parler", "sarvam", "mlx"}


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise Fail(f"{os.path.basename(cmd[0])} failed: {(r.stderr or r.stdout).strip()[-400:]}")
    return r


EMOTION_TAG = re.compile(r"<[^<>\n]{1,24}>")
OWNER_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def run_engine(cmd, module, **kw):
    """Like run, but a python without the engine's package is 'not found' (exit 4), not a crash."""
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        err = (r.stderr or r.stdout)
        if "No module named" in err:
            raise Fail(f"{module} is not installed in {cmd[0]}. Install it there or point the engine variable at another python.", 4)
        raise Fail(f"{os.path.basename(cmd[0])} failed: {err.strip()[-400:]}")
    return r


def need_ffmpeg():
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            raise Fail(f"{t} not found. Install ffmpeg (brew install ffmpeg).", 4)


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(r.stdout.strip())


def write_json(path, data):
    """Atomic: a temp file in the same folder, then a rename."""
    path = pathlib.Path(path)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, path)


def load_lines(path):
    try:
        spec = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read lines file: {e}", 2)
    if isinstance(spec, list):
        spec = {"lines": spec}
    if not isinstance(spec, dict):
        raise Fail("lines file must be a JSON object or a list", 2)
    lines = spec.get("lines")
    if not isinstance(lines, list) or not lines:
        raise Fail("lines file needs a non-empty \"lines\" list", 2)
    out = []
    for i, ln in enumerate(lines):
        if isinstance(ln, str):
            ln = {"text": ln}
        if not isinstance(ln, dict) or not isinstance(ln.get("text"), str) or not ln["text"].strip():
            raise Fail(f"line {i} needs a text string", 2)
        try:
            pause = float(ln.get("pause_after", 0.3))
        except (TypeError, ValueError):
            raise Fail(f"line {i}: pause_after must be a number", 2)
        if not 0 <= pause <= 10:
            raise Fail(f"line {i}: pause_after must be between 0 and 10 seconds", 2)
        text = EMOTION_TAG.sub("", ln["text"]).strip()  # unspoken tags must not reach the engine or the captions
        if not text:
            raise Fail(f"line {i} has no text after removing tags", 2)
        lid = ln.get("id")
        if lid is not None and not isinstance(lid, str):
            raise Fail(f"line {i}: id must be a string", 2)
        spoken = ln.get("provider_text")
        if spoken is not None and (not isinstance(spoken, str) or not EMOTION_TAG.sub("", spoken).strip()):
            raise Fail(f"line {i}: provider_text must be a non-empty string", 2)
        lang = ln.get("language")
        if lang is not None and not isinstance(lang, str):
            raise Fail(f"line {i}: language must be a string", 2)
        out.append({"id": lid, "text": text, "tone": str(ln.get("tone", "neutral")), "pause_after": pause,
                    "spoken": EMOTION_TAG.sub("", spoken).strip() if spoken else text, "language": lang})
    for k in ("language", "voice"):
        if spec.get(k) is not None and not isinstance(spec[k], str):
            raise Fail(f"{k} must be a string", 2)
    return spec, out


def loudnorm_filter(path, lufs, tp=-1.5):
    """Two passes: measure, then a linear correction. Falls back to one pass if the measurement cannot be read."""
    base = f"loudnorm=I={lufs}:TP={tp}:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", base + ":print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        vals = [float(m[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")]
    except (ValueError, KeyError):
        return base
    if not all(math.isfinite(v) for v in vals):  # a very short or silent clip measures as -inf
        return base
    return (f"{base}:measured_I={vals[0]}:measured_TP={vals[1]}:measured_LRA={vals[2]}:"
            f"measured_thresh={vals[3]}:offset={vals[4]}:linear=true")


def lang_key(code):
    return (code or "bn-IN").split("-")[0].lower()


# ---- the heavy-model lock: one heavy model at a time on this Mac ----

@contextlib.contextmanager
def heavy_lock(timeout):
    path = os.environ.get("KAITO_HEAVY_LOCK") or LOCK_PATH
    poll = float(os.environ.get("KAITO_LOCK_POLL", 2))
    t0, told = time.time(), False
    while True:
        try:
            os.mkdir(path)
            break
        except FileExistsError:
            pass
        if time.time() - t0 >= timeout:
            raise Fail(f"another heavy model run holds {path} and did not finish within {timeout:.0f}s. "
                       "Try later, or check that nothing is stuck.", 3)
        if not told:
            print(f"waiting for the heavy-model lock ({path})", file=sys.stderr, flush=True)
            told = True
        time.sleep(poll)
    with contextlib.suppress(OSError):
        pathlib.Path(path, "pid").write_text(str(os.getpid()))
    old = None
    with contextlib.suppress(ValueError):
        old = signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        yield path
    finally:
        if old is not None:
            signal.signal(signal.SIGTERM, old)
        shutil.rmtree(path, ignore_errors=True)


# ---- engines: each returns a path to a raw wav for one line ----

def mlx_python():
    py = os.environ.get("MLX_AUDIO_PYTHON") or os.environ.get("SVARA_PYTHON") or str(HOME / "AI-Tools/tts/mlx/bin/python")
    if not os.path.exists(py) and not shutil.which(py):
        raise Fail(f"mlx-audio python not found at {py}. Set MLX_AUDIO_PYTHON (or SVARA_PYTHON) to a python with "
                   "mlx-audio installed.", 4)
    return py


def svara_line(text, tone, a, tmp, i):
    py = os.environ.get("SVARA_PYTHON", str(HOME / "AI-Tools/tts/mlx/bin/python"))
    if not os.path.exists(py) and not shutil.which(py):
        raise Fail(f"svara python not found at {py}. Set SVARA_PYTHON to a python with mlx-audio installed.", 4)
    voice = a.voice or SVARA_VOICE.get(lang_key(a.language), "Bengali (Female)")
    run_engine([py, "-m", "mlx_audio.tts.generate", "--model", a.row.get("model") or SVARA_MODEL, "--voice", voice,
                "--text", text, "--output_path", tmp, "--file_prefix", f"l{i}", "--audio_format", "wav",
                "--max_tokens", "1200"], "mlx_audio", timeout=600)
    raw = pathlib.Path(tmp) / f"l{i}_000.wav"
    if not raw.exists():
        raise Fail(f"svara wrote no audio for line {i}")
    return raw


def mlx_line(text, tone, a, tmp, i):
    """Any mlx-audio TTS model through its CLI: python -m mlx_audio.tts.generate (flags checked upstream)."""
    row, py = a.row, mlx_python()
    lk = lang_key(a.line_language)
    langs = row.get("languages")
    if langs and lk not in langs:
        raise Fail(f"engine {a.engine} does not speak {lk}; it covers {', '.join(langs)}", 2)
    cmd = [py, "-m", "mlx_audio.tts.generate", "--model", row["model"], "--text", text, "--output_path", tmp,
           "--file_prefix", f"m{i}", "--audio_format", "wav", "--join_audio"]
    voice = a.voice or row.get("voice")
    if voice:
        cmd += ["--voice", voice]
    if row.get("lang_flag"):
        cmd += ["--lang_code", lk]
    if row.get("tone") == "instruct":
        cmd += ["--instruct", f"{RUMIK_TONE.get(tone, RUMIK_TONE['neutral'])}, "
                              f"{LANG_NAME.get(lk, 'Indian')} accent, steady pace"]
    elif row.get("tone") == "exaggeration":
        cmd += ["--exaggeration", str(CHATTERBOX_TONE.get(tone, 0.4))]
    run_engine(cmd, "mlx_audio", timeout=900)
    joined = pathlib.Path(tmp) / f"m{i}.wav"
    if joined.exists():
        return joined
    parts = sorted(pathlib.Path(tmp).glob(f"m{i}_[0-9][0-9][0-9].wav"))
    if not parts:
        raise Fail(f"{a.engine} wrote no audio for line {i}")
    if len(parts) == 1:
        return parts[0]
    return concat_wavs(parts, pathlib.Path(tmp) / f"m{i}-all.wav")


def concat_wavs(files, out):
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{f.name}'\n" for f in files))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-ar", str(SR), "-ac", "1", str(out)])
    return out


PARLER_RUNNER = r'''
import sys, torch, soundfile as sf
from transformers import AutoTokenizer
from parler_tts import ParlerTTSForConditionalGeneration
model_id, text, desc, out = sys.argv[1:5]
dev = "mps" if torch.backends.mps.is_available() else "cpu"
model = ParlerTTSForConditionalGeneration.from_pretrained(model_id).to(dev)
tok = AutoTokenizer.from_pretrained(model_id)
dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
d = dtok(desc, return_tensors="pt").to(dev)
p = tok(text, return_tensors="pt").to(dev)
audio = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                       prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
sf.write(out, audio.cpu().numpy().squeeze(), model.config.sampling_rate)
'''


def parler_line(text, tone, a, tmp, i):
    root = pathlib.Path(os.environ.get("PARLER_HOME", str(HOME / "AI-Tools/tts/parler")))
    py = os.environ.get("PARLER_PYTHON", str(root / "bin/python"))
    if not os.path.exists(py) and not shutil.which(py):
        raise Fail(f"parler python not found at {py}. Set PARLER_HOME or PARLER_PYTHON.", 4)
    speaker = a.voice or "Aditi"
    desc = (f"{speaker} {PARLER_TONE.get(tone, PARLER_TONE['neutral'])}, with very clear audio and no background noise, "
            "close to the microphone.")
    out = pathlib.Path(tmp) / f"l{i}.wav"
    run_engine([py, "-c", PARLER_RUNNER, os.environ.get("PARLER_MODEL", PARLER_MODEL), text, desc, str(out)],
               "parler_tts", timeout=900)
    return out


def sarvam_key(owner):
    if not OWNER_ID.match(owner or ""):
        raise Fail("--owner must be an owner id such as lumen-tea", 2)
    f = HOME / ".config" / "sarvam" / f"{owner}.env"
    if not f.is_file():
        raise Fail(f"no Sarvam key file for owner {owner}: expected {f}", 4)
    for raw in f.read_text().splitlines():
        k, _, v = raw.partition("=")
        if k.strip() in ("SARVAM_API_KEY", "SARVAM_KEY") and v.strip():
            return v.strip().strip("'\"")
    raise Fail(f"{f} has no SARVAM_API_KEY line", 4)


def check_consent(a):
    """Sarvam is a cloud service: the text leaves this machine. Needs the owner's consent."""
    if not a.owner or not OWNER_ID.match(a.owner):
        raise Fail("sarvam needs --owner <id>, such as lumen-tea (its key file and consent are per owner)", 2)
    here = pathlib.Path(__file__).resolve()
    kh = pathlib.Path(os.environ.get("KAITO_HOME", str(HOME / ".kaito")))
    for base in (kh / "store" / "business", here.parents[3] / "ops" / "business"):  # the store link, then this checkout
        eng = base / "scripts/kaito-engines.mjs"
        if eng.is_file():
            if not shutil.which("node"):
                raise Fail("node not found, cannot check cloud consent", 4)
            r = subprocess.run(["node", str(eng), "consent", "sarvam", "--owner", a.owner, "--status"],
                               capture_output=True, text=True)
            # the tool exits 0 for both answers and prints "... granted" or "... not granted"
            if r.returncode == 0 and re.search(r":\s*granted\s*$", r.stdout.strip()):
                return
            raise Fail("cloud consent for sarvam not given: " + (r.stdout + r.stderr).strip()[-300:], 3)
    if a.cloud_ok:
        return
    raise Fail("sarvam is a cloud engine and sends the script text to Sarvam. No consent tool is installed; "
               "pass --cloud-ok only if the owner agreed.", 3)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):  # the key header must never follow a redirect
        return None


NO_REDIRECT = urllib.request.build_opener(_NoRedirect)


def sarvam_url():
    """The key and script go only to Sarvam. SARVAM_API may point at a local stub (tests), nowhere else."""
    u = os.environ.get("SARVAM_API")
    if u and urllib.parse.urlparse(u).hostname in ("127.0.0.1", "localhost", "::1"):
        return u
    return SARVAM_API


INDIC = re.compile(r"[ऀ-෿]")
SENTENCE_END = re.compile(r"(?<=[।?!.])\s+")


def sarvam_text(text, language):
    """Prepare a line for Bulbul. Only punctuation and spaces change; letters and marks pass through untouched.

    Sarvam's guidance: the danda ends an Indic sentence, commas give short pauses, avoid the ellipsis,
    write numbers as printed and let preprocessing expand them.
    """
    t = text.replace("…", ", ").replace("...", ", ")
    if lang_key(language) != "en":
        t = re.sub(r"(?<=[ऀ-෿])\.(?=\s|$)", "।", t)  # a full stop after Indic letters becomes a danda
    t = re.sub(r"\s*,\s*(,\s*)+", ", ", t)
    t = re.sub(r",\s*(?=[।?!.]|$)", "", t)
    return re.sub(r"\s+", " ", t).strip()


def sarvam_chunks(text, limit):
    """Split only at sentence ends, and only when the text is over the request limit."""
    if len(text) <= limit:
        return [text]
    out, cur = [], ""
    for s in SENTENCE_END.split(text):
        if cur and len(cur) + 1 + len(s) > limit:
            out.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        out.append(cur)
    if any(len(c) > limit for c in out):
        raise Fail(f"a sentence is longer than {limit} characters; split it in the script", 2)
    return out


def sarvam_line(text, tone, a, tmp, i):
    key = a.sarvam_key
    pitch, pace, loud = SARVAM_TONE.get(tone, SARVAM_TONE["neutral"])
    text = sarvam_text(text, a.line_language)
    files = []
    for j, chunk in enumerate(sarvam_chunks(text, int(os.environ.get("SARVAM_MAX_CHARS", "2500")))):
        body = {"text": chunk, "language_code": a.sarvam_numerals or a.line_language,
                "model": os.environ.get("SARVAM_MODEL", a.row.get("model") or "bulbul:v4-flash"),
                "speaker": a.voice or "roopa_bn_conversational", "pitch": pitch, "pace": pace, "loudness": loud,
                "speech_sample_rate": 44100, "output_audio_codec": "wav", "enable_preprocessing": True}
        req = urllib.request.Request(sarvam_url(), data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "api-subscription-key": key})
        try:
            with NO_REDIRECT.open(req, timeout=120) as r:
                audio = base64.b64decode(json.load(r)["audios"][0])
        except Exception as e:  # never echo the request: it carries the key header
            raise Fail(f"sarvam request failed for line {i}: {type(e).__name__}")
        raw = pathlib.Path(tmp) / f"l{i}-{j}.wav"
        raw.write_bytes(audio)
        files.append(raw)
    return files[0] if len(files) == 1 else concat_wavs(files, pathlib.Path(tmp) / f"l{i}.wav")


GENERATORS = {"svara": svara_line, "parler": parler_line, "sarvam": sarvam_line, "mlx": mlx_line}
ENGINES = {k: GENERATORS[v["kind"]] for k, v in ENGINE_TABLE.items()}  # kept for callers of the old name


def preflight(a):
    """Find the engine's python before taking the lock or writing anything."""
    kind = a.row["kind"]
    if kind == "svara":
        py = os.environ.get("SVARA_PYTHON", str(HOME / "AI-Tools/tts/mlx/bin/python"))
        if not os.path.exists(py) and not shutil.which(py):
            raise Fail(f"svara python not found at {py}. Set SVARA_PYTHON to a python with mlx-audio installed.", 4)
    elif kind == "mlx":
        mlx_python()
    elif kind == "parler":
        root = pathlib.Path(os.environ.get("PARLER_HOME", str(HOME / "AI-Tools/tts/parler")))
        py = os.environ.get("PARLER_PYTHON", str(root / "bin/python"))
        if not os.path.exists(py) and not shutil.which(py):
            raise Fail(f"parler python not found at {py}. Set PARLER_HOME or PARLER_PYTHON.", 4)
    if a.align == "mlx":
        mlx_python()
    if a.align == "whisper" and not (find_whisper() and os.path.isfile(os.environ.get("WHISPER_MODEL") or "")):
        raise Fail("whisper.cpp not found: set WHISPER_CPP and WHISPER_MODEL (a ggml model file)", 4)


def kaito_home():
    return pathlib.Path(os.environ.get("KAITO_HOME", str(HOME / ".kaito")))


def engine_table():
    table = {k: dict(v) for k, v in ENGINE_TABLE.items()}
    f = kaito_home() / "voice" / "engines.json"
    if not f.is_file():
        return table
    try:
        extra = json.loads(f.read_text(encoding="utf-8")).get("engines", {})
    except (OSError, ValueError, AttributeError) as e:
        raise Fail(f"cannot read {f}: {e}", 2)
    if not isinstance(extra, dict):
        raise Fail(f"{f}: \"engines\" must be an object", 2)
    for name, row in extra.items():
        if not isinstance(row, dict) or not re.match(r"^[a-z0-9][a-z0-9_-]{0,31}$", name):
            raise Fail(f"{f}: engine {name!r} must be an object with a short lowercase name", 2)
        merged = {**table.get(name, {"kind": "mlx", "local": True, "tone": "tempo"}), **row}
        if merged.get("kind") not in KINDS or (merged["kind"] == "mlx" and not isinstance(merged.get("model"), str)):
            raise Fail(f"{f}: engine {name} needs kind in {sorted(KINDS)} and, for mlx, a model id", 2)
        if name == "sarvam" or merged["kind"] == "sarvam":
            merged["local"] = False  # the cloud engine can never be relabelled local, so consent always runs
        table[name] = merged
    return table


# ---- word timings ----

def weight(word):
    """Spoken weight of a word: its letters, marks and digits. Punctuation takes no time."""
    return max(1, sum(1 for c in word if unicodedata.category(c)[0] in "LMN"))


def spread(words, start, end):
    """The honest fallback: share the speech span by character weight."""
    total = sum(weight(w) for w in words) or 1
    out, t = [], start
    for w in words:
        d = (end - start) * weight(w) / total
        out.append((w, round(t, 3), round(t + d, 3)))
        t += d
    return out


def map_onto(words, ref):
    """Place the script's words on timed reference words (from an aligner or whisper) by character position.

    ref is [(text, start, end)]. Pauses inside the line stay where the reference heard them.
    """
    ref = [(t, s, e) for t, s, e in ref if e >= s]
    if not ref:
        return None
    rtot = sum(weight(t) for t, _, _ in ref)
    knots, c = [], 0
    for t, s, e in ref:
        knots.append((c / rtot, s))
        c += weight(t)
        knots.append((c / rtot, e))

    def at(frac, start):
        same = [t for f, t in knots if abs(f - frac) < 1e-9]
        if same:  # on a word boundary: a word starts where the next heard word starts, ends where the last ended
            return max(same) if start else min(same)
        for (f0, t0), (f1, t1) in zip(knots, knots[1:]):
            if frac <= f1:
                return t0 if f1 == f0 else t0 + (t1 - t0) * (frac - f0) / (f1 - f0)
        return knots[-1][1]

    wtot = sum(weight(w) for w in words) or 1
    out, c = [], 0
    for w in words:
        a = at(c / wtot, True)
        c += weight(w)
        b = at(c / wtot, False)
        out.append((w, round(a, 3), round(max(b, a + 0.01), 3)))
    return out


def find_whisper():
    w = os.environ.get("WHISPER_CPP")
    if w:
        p = pathlib.Path(w)
        if p.is_dir():
            for n in ("whisper-cli", "main"):
                for c in (p / n, p / "build/bin" / n):
                    if c.is_file():
                        return str(c)
            return None
        return str(p) if p.is_file() else None
    return shutil.which("whisper-cli")


def whisper_words(wav, language, tmp, tag):
    """whisper.cpp word timestamps: -ml 1 -sow gives one word per segment (whisper-cli 1.9 --help)."""
    exe, model = find_whisper(), os.environ.get("WHISPER_MODEL")
    if not exe or not model or not os.path.isfile(model):
        return None
    w16 = pathlib.Path(tmp) / f"{tag}-16k.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-ac", "1", "-ar", "16000", str(w16)])
    prefix = pathlib.Path(tmp) / f"{tag}-whisper"
    r = subprocess.run([exe, "-m", model, "-f", str(w16), "-l", lang_key(language), "-ml", "1", "-sow", "-oj",
                        "-of", str(prefix)], capture_output=True, text=True, timeout=600)
    jf = pathlib.Path(str(prefix) + ".json")
    if r.returncode != 0 or not jf.exists():
        raise Fail(f"whisper-cli failed: {(r.stderr or r.stdout).strip()[-300:]}")
    try:
        segs = json.loads(jf.read_text(encoding="utf-8")).get("transcription", [])
        return [(s["text"].strip(), s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000)
                for s in segs if s.get("text", "").strip()]
    except (ValueError, KeyError, TypeError):
        raise Fail("whisper-cli wrote JSON that could not be read")


ALIGN_RUNNER = r'''
import json, sys
from mlx_audio.stt import load
model_id, audio, text, language = sys.argv[1:5]
model = load(model_id)
res = model.generate(audio=audio, text=text, language=language)
items = getattr(res, "items", res)
print("ALIGN" + json.dumps([[i.text, float(i.start_time), float(i.end_time)] for i in items], ensure_ascii=False))
'''


def mlx_align_words(wav, text, language):
    """Qwen3-ForcedAligner through mlx-audio's Python entry point (mlx_audio.stt.load(...).generate)."""
    name = ALIGN_LANGS.get(lang_key(language))
    if not name:
        return None
    py = mlx_python()
    r = run_engine([py, "-c", ALIGN_RUNNER, os.environ.get("ALIGN_MODEL", ALIGN_MODEL), str(wav), text, name],
                   "mlx_audio", timeout=600)
    m = re.search(r"^ALIGN(\[.*\])\s*$", r.stdout, re.M)
    if not m:
        raise Fail("the aligner printed no word timings")
    return [(t, float(s), float(e)) for t, s, e in json.loads(m.group(1))]


def align_line(p, wav, mode, language, tmp, i):
    """Return (words, aligner, drift_ms). words are absolute in voice.wav; aligner is None for the fallback."""
    words = p["text"].split()
    spoken = p.get("spoken") or p["text"]
    off = p["clip_start"]
    got, used, drift = None, None, None
    if mode in ("auto", "mlx"):
        try:
            ref = mlx_align_words(wav, spoken, language)
        except Fail as e:
            if mode == "mlx":
                raise
            print(f"note: forced aligner skipped for line {i}: {e}", file=sys.stderr)
            ref = None
        if ref is None and mode == "mlx":
            raise Fail(f"the forced aligner does not cover {lang_key(language)}; use --align whisper", 2)
        if ref:
            got, used = map_onto(words, [(t, s + off, e + off) for t, s, e in ref]), "qwen3-forced-aligner"
    if mode in ("auto", "whisper"):
        try:
            ref = whisper_words(wav, language, tmp, f"w{i}")
        except Fail as e:
            if mode == "whisper":
                raise
            print(f"note: whisper.cpp skipped for line {i}: {e}", file=sys.stderr)
            ref = None
        if ref is None and mode == "whisper":
            raise Fail("whisper.cpp not found: set WHISPER_CPP and WHISPER_MODEL (a ggml model file)", 4)
        if ref:
            w = map_onto(words, [(t, s + off, e + off) for t, s, e in ref])
            if got and w:  # the cross-check: how far whisper and the aligner disagree
                drift = round(1000 * sum(abs(x[1] - y[1]) for x, y in zip(got, w)) / len(w))
            elif w:
                got, used = w, "whisper.cpp"
    if not got:
        got = spread(words, p["start"], p["end"])
    return got, used, drift


# ---- runs ----

def tone_tempo(row, tone):
    return TONE_TEMPO.get(tone, 1.0) if row.get("tone") == "tempo" else 1.0


def natural_pause(ln):
    """A planned pause, nudged so the joins are not metronomic: a little longer after a sentence end,
    a little shorter after a comma, and a fixed small jitter from the line id (the same line always gets the same)."""
    p = ln["pause_after"]
    if p <= 0:
        return 0.0
    last = ln["text"].rstrip()[-1:]
    if last in "।.?!":
        p += 0.06
    elif last in ",;:":
        p -= 0.04
    j = (zlib.crc32((ln.get("id") or ln["text"]).encode("utf-8")) % 1000) / 1000 - 0.5  # -0.5 .. 0.5
    return round(max(0.05, p * (1 + 0.16 * j)), 3)


def render_lines(lines, a, out, tmp):
    gen = GENERATORS[a.row["kind"]]
    parts, t = [], 0.0
    for i, ln in enumerate(lines):
        a.line_language = ln.get("language") or a.language
        raw = gen(ln["spoken"], ln["tone"], a, tmp, i)
        pause = natural_pause(ln) if a.vary_pauses else ln["pause_after"]
        tempo = tone_tempo(a.row, ln["tone"])
        speech = pathlib.Path(tmp) / f"speech{i:02d}.wav"
        af = TRIM + (f",atempo={tempo}" if tempo != 1.0 else "")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", af, "-ar", str(SR), "-ac", "1", str(speech)])
        sd = duration(speech)
        wav = out / "lines" / f"line{i:02d}.wav"
        # short fades on the speech, a short breath of room before it, the pause after it
        fo = max(sd - FADE_OUT, 0)
        af = (f"afade=t=in:d={FADE_IN},afade=t=out:st={fo:.3f}:d={FADE_OUT},"
              f"adelay={int(a.breath * 1000)}:all=1,apad=pad_dur={pause}")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(speech), "-af", af, "-ar", str(SR), "-ac", "1", str(wav)])
        d = duration(wav)
        speech_end = max(d - pause, a.breath)
        part = {"index": i, "id": ln.get("id"), "text": ln["text"], "tone": ln["tone"],
                "start": round(t + a.breath, 3), "end": round(t + speech_end, 3),
                "pause_after": pause, "clip_start": round(t, 3), "clip_end": round(t + d, 3),
                "file": f"lines/line{i:02d}.wav", "duration": round(d, 3)}
        if ln["spoken"] != ln["text"]:
            part["spoken"] = ln["spoken"]
        if ln.get("language"):
            part["language"] = ln["language"]
        if pause != ln["pause_after"]:
            part["pause_planned"] = ln["pause_after"]
        if tempo != 1.0:
            part["tempo"] = tempo
        parts.append(part)
        t += d
    return parts


def build_words(parts, a, out, tmp):
    words, used, drifts, aligned_all = [], set(), [], True
    for i, p in enumerate(parts):
        lang = p.get("language") or a.language
        got, aligner, drift = align_line(p, out / p["file"], a.align, lang, tmp, i)
        p["aligned"] = aligner is not None
        aligned_all = aligned_all and p["aligned"]
        if aligner:
            used.add(aligner)
        if drift is not None:
            drifts.append(drift)
        for w, s, e in got:
            words.append({"text": w, "start": s, "end": e, "line_id": p.get("id")})
    doc = {"version": 1, "language": a.language, "aligned": aligned_all,
           "aligner": ",".join(sorted(used)) or None, "words": words}
    if drifts:
        doc["cross_check_ms"] = round(sum(drifts) / len(drifts))
    return doc


def make_stats(parts, words_doc, a):
    per_line, langs = [], {}
    for p in parts:
        n = len(p["text"].split())
        sec = max(p["end"] - p["start"], 0.001)
        lang = p.get("language") or a.language
        per_line.append({"id": p.get("id"), "language": lang, "words": n, "chars": len(p["text"].replace(" ", "")),
                         "speech_s": round(sec, 3), "wps": round(n / sec, 2)})
        agg = langs.setdefault(lang, {"words": 0, "seconds": 0.0})
        agg["words"] += n
        agg["seconds"] = round(agg["seconds"] + sec, 3)
    for v in langs.values():
        v["wps"] = round(v["words"] / max(v["seconds"], 0.001), 2)
    return {"version": 1, "engine": a.engine, "aligned": words_doc["aligned"], "lines": per_line, "languages": langs}


def learn_rates(stats, engine):
    """Append this run to $KAITO_HOME/voice/rates.json so words per second per language comes from real audio."""
    d = kaito_home() / "voice"
    d.mkdir(parents=True, exist_ok=True)
    f = d / "rates.json"
    try:
        doc = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except (OSError, ValueError):
        doc = {}
    if not isinstance(doc.get("rates"), dict):
        doc = {"version": 1, "rates": {}}
    for lang, v in stats["languages"].items():
        row = doc["rates"].setdefault(lang, {}).setdefault(engine, {"words": 0, "seconds": 0.0, "runs": 0})
        row["words"] += v["words"]
        row["seconds"] = round(row["seconds"] + v["seconds"], 3)
        row["runs"] += 1
        row["wps"] = round(row["words"] / max(row["seconds"], 0.001), 2)
    write_json(f, doc)
    return f


# ---- the project folder ----

def load_json(path, what):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Fail(f"cannot read {what}: {e}", 2)


def project_setup(a):
    proj = pathlib.Path(a.project).resolve()
    if not proj.is_dir():
        raise Fail(f"project folder not found: {proj}", 2)
    src = pathlib.Path(a.lines) if a.lines else next((p for p in (proj / "lines.json", proj / "script.json") if p.is_file()), None)
    if not src:
        raise Fail("the project has no lines.json or script.json", 2)
    spec, lines = load_lines(src)
    for i, ln in enumerate(lines):
        if not ln.get("id"):
            raise Fail(f"line {i} in {src.name} has no id; project lines need ids", 2)
    shots = load_json(proj / "shots.json", "shots.json") if (proj / "shots.json").is_file() else None
    brief = load_json(proj / "brief.json", "brief.json") if (proj / "brief.json").is_file() else {}
    if shots is not None and not isinstance(shots.get("shots"), list):
        raise Fail("shots.json has no \"shots\" list", 2)
    # what the engine reads: the line's provider_text, else the shots' vo.provider_text joined in order
    if shots:
        for ln in lines:
            if ln["spoken"] != ln["text"]:
                continue
            mine = sorted((s for s in shots["shots"] if isinstance(s, dict) and s.get("line_id") == ln["id"]),
                          key=lambda s: s.get("start_ms") or 0)
            said = [((s.get("vo") or {}).get("provider_text") or "").strip() for s in mine]
            if mine and all(said):
                ln["spoken"] = EMOTION_TAG.sub("", " ".join(said)).strip() or ln["text"]
    tts = brief.get("tts") if isinstance(brief.get("tts"), dict) else {}
    planned = tts.get("engine") or "svara"
    a.engine = a.engine or planned
    # The brief's voice name belongs to the brief's engine (svara's "Bengali (Female)" is not a Maya2 or
    # rumik voice), so a different --engine uses its own table default instead.
    if a.engine == planned:
        a.voice = a.voice or spec.get("voice") or tts.get("voice")
    a.language = a.language or spec.get("language") or (shots or {}).get("language") or brief.get("language") or "bn-IN"
    return proj, lines, shots


def set_aside(folder):
    """Never overwrite: an earlier output folder moves to <name>.prev-<n>."""
    n = 1
    while folder.with_name(f"{folder.name}.prev-{n}").exists():
        n += 1
    dest = folder.with_name(f"{folder.name}.prev-{n}")
    folder.rename(dest)
    return dest


def write_measured(proj, shots, parts):
    """Set vo.measured_ms on each shot (its share of its line's clip) and leave every other key alone."""
    by_id = {p["id"]: p for p in parts if p.get("id")}
    fresh = load_json(proj / "shots.json", "shots.json")  # re-read: another stage may have written meanwhile
    n = 0
    for s in fresh.get("shots", []):
        if not isinstance(s, dict) or s.get("line_id") not in by_id:
            continue
        p = by_id[s["line_id"]]
        try:
            share = float(s.get("share", 1.0))
        except (TypeError, ValueError):
            share = 1.0
        vo = s.get("vo") if isinstance(s.get("vo"), dict) else None
        if vo is None:
            vo = s["vo"] = {}
        vo["measured_ms"] = int(round((p["clip_end"] - p["clip_start"]) * 1000 * share))
        n += 1
    write_json(proj / "shots.json", fresh)
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lines")
    ap.add_argument("--out-dir")
    ap.add_argument("--project")
    ap.add_argument("--engine")
    ap.add_argument("--owner")
    ap.add_argument("--voice")
    ap.add_argument("--language")
    ap.add_argument("--cloud-ok", action="store_true")
    ap.add_argument("--lufs", type=float, default=-16.0)
    ap.add_argument("--breath", type=float, default=0.12, help="seconds of room before each line")
    ap.add_argument("--align", choices=["auto", "mlx", "whisper", "none"],
                    help="word timings: auto (default with --project), mlx, whisper or none (default otherwise)")
    ap.add_argument("--vary-pauses", dest="vary_pauses", action="store_true", default=None,
                    help="nudge pauses by punctuation (default with --project)")
    ap.add_argument("--even-pauses", dest="vary_pauses", action="store_false")
    ap.add_argument("--sarvam-numerals", help="language_code sent to Sarvam when numerals should be read in another language")
    ap.add_argument("--lock-timeout", type=float, default=1800, help="seconds to wait for the heavy-model lock")
    ap.add_argument("--redo", action="store_true", help="with --project: move the earlier voice/ aside and render again")
    ap.add_argument("--list-engines", action="store_true")
    a = ap.parse_args(argv)
    try:
        table = engine_table()
        if a.list_engines:
            for k, v in table.items():
                print(f"{k}={v['kind']} {v.get('model') or ''} {'local' if v.get('local') else 'cloud'}".rstrip())
            return 0
        proj = shots = None
        if a.project:
            proj, lines, shots = project_setup(a)
            out = proj / "voice"
            if out.exists() and any(out.iterdir()):
                if not a.redo:
                    raise Fail(f"{out} already holds a voiceover; pass --redo to move it aside and render again", 3)
            a.align = a.align or "auto"
            a.vary_pauses = True if a.vary_pauses is None else a.vary_pauses
        else:
            if not a.lines or not a.out_dir:
                raise Fail("give --lines and --out-dir, or --project", 2)
            spec, lines = load_lines(a.lines)
            planned = spec.get("engine") or "svara"
            a.engine = a.engine or planned
            a.language = a.language or spec.get("language") or "bn-IN"
            if a.engine == planned:  # a lines.json voice is named for its own engine, svara unless it says
                a.voice = a.voice or spec.get("voice")
            a.align = a.align or "none"
            a.vary_pauses = bool(a.vary_pauses)
            out = pathlib.Path(a.out_dir).resolve()
        if a.engine not in table:
            raise Fail(f"unknown engine {a.engine}; one of {', '.join(sorted(table))}", 2)
        a.row = table[a.engine]
        a.sarvam_key = None
        if a.row["kind"] == "sarvam":  # consent first: nothing else runs for a refused cloud call
            check_consent(a)
            a.sarvam_key = sarvam_key(a.owner)
        need_ffmpeg()
        preflight(a)
        if a.project and out.exists() and any(out.iterdir()):
            print(f"previous={set_aside(out)}")
        (out / "lines").mkdir(parents=True, exist_ok=True)
        local = a.row.get("local", True)
        model_align = a.align in ("auto", "mlx", "whisper")
        with tempfile.TemporaryDirectory() as tmp:
            with (heavy_lock(a.lock_timeout) if local else contextlib.nullcontext()):
                parts = render_lines(lines, a, out, tmp)
                if local:
                    words_doc = build_words(parts, a, out, tmp)
            if not local:  # a cloud voice: the lock covers only the local aligner
                with (heavy_lock(a.lock_timeout) if model_align else contextlib.nullcontext()):
                    words_doc = build_words(parts, a, out, tmp)
        lst = out / "lines" / "concat.txt"
        lst.write_text("".join(f"file 'line{p['index']:02d}.wav'\n" for p in parts))  # relative to the list
        joined = out / "lines" / "joined.wav"
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
        voice = out / "voice.wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", str(joined), "-af", loudnorm_filter(joined, a.lufs),
             "-ar", str(SR), "-ac", "1", str(voice)])
        joined.unlink()
        lst.unlink()
        meta = {"version": 1, "engine": a.engine, "voice_name": a.voice, "language": a.language, "sample_rate": SR,
                "lufs": a.lufs, "voice": "voice.wav", "duration": round(duration(voice), 3), "lines": parts}
        write_json(out / "parts.json", meta)
        write_json(out / "words.json", words_doc)
        stats = make_stats(parts, words_doc, a)
        write_json(out / "stats.json", stats)
        rates = learn_rates(stats, a.engine)
        print(f"voice={voice}")
        print(f"parts={out / 'parts.json'}")
        print(f"words={out / 'words.json'}")
        print(f"aligned={'true' if words_doc['aligned'] else 'false'}")
        print(f"duration={meta['duration']}")
        for lang, v in stats["languages"].items():
            print(f"wps_{lang}={v['wps']}")
        print(f"rates={rates}")
        if proj is not None and shots is not None:
            print(f"shots_measured={write_measured(proj, shots, parts)}")
        return 0
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
