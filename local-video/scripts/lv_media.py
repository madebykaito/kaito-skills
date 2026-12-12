#!/usr/bin/env python3
"""Media and system helpers for local_video.py. Python 3 standard library only.

ffmpeg and ffprobe are found through FFMPEG_BIN and FFPROBE_BIN (defaults: ffmpeg and ffprobe on PATH), so tests can
point them at fakes. Free memory comes from vm_stat and sysctl on macOS, /proc/meminfo elsewhere, or from
KAITO_MEM_FREE_GB and KAITO_MEM_TOTAL_GB when set (tests and owners who know better).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

GB = 1024 ** 3
STILL_DIFF = 1.2  # mean inter-frame difference (0 to 255) below this: the model made a still


class ToolMissing(Exception):
    pass


def tool(name):
    """Path of ffmpeg or ffprobe, or None. FFMPEG_BIN and FFPROBE_BIN win over PATH."""
    env = os.environ.get(name.upper() + "_BIN")
    if env is not None:
        if not env:
            return None
        return env if os.path.isfile(env) and os.access(env, os.X_OK) else shutil.which(env)
    return shutil.which(name)


def need_tool(name):
    p = tool(name)
    if not p:
        raise ToolMissing(f"{name} is not installed (brew install ffmpeg), or {name.upper()}_BIN points nowhere")
    return p


# ---------------------------------------------------------------- probing

def probe(path):
    """{duration, fps, frames, width, height, has_audio} from ffprobe, or None when ffprobe is missing or fails."""
    fp = tool("ffprobe")
    if not fp:
        return None
    r = subprocess.run([fp, "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,nb_frames,duration:format=duration",
                        "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        return None
    out = {"has_audio": False}
    for s in j.get("streams", []):
        if s.get("codec_type") == "audio":
            out["has_audio"] = True
        elif s.get("codec_type") == "video" and "width" not in out:
            out["width"], out["height"] = s.get("width"), s.get("height")
            num, _, den = str(s.get("r_frame_rate", "0/1")).partition("/")
            try:
                out["fps"] = round(float(num) / float(den or 1), 3)
            except (ValueError, ZeroDivisionError):
                out["fps"] = None
            try:
                out["frames"] = int(s.get("nb_frames"))
            except (TypeError, ValueError):
                out["frames"] = None
            try:
                out["duration"] = float(s.get("duration"))
            except (TypeError, ValueError):
                pass
    if "duration" not in out:
        try:
            out["duration"] = float((j.get("format") or {}).get("duration"))
        except (TypeError, ValueError):
            out["duration"] = None
    if out.get("frames") is None and out.get("duration") and out.get("fps"):
        out["frames"] = int(round(out["duration"] * out["fps"]))
    return out


def frame_diffs(path, skip_s=0.0):
    """Mean absolute difference between consecutive frames, 0 to 255, one value per frame pair.

    Uses ffmpeg tblend (difference) and signalstats YAVG on a small grey copy. Returns [(time_s, diff), ...]."""
    ff = need_tool("ffmpeg")
    with tempfile.TemporaryDirectory() as td:
        stats = os.path.join(td, "stats.txt")
        vf = ("scale=160:-2,format=gray,tblend=all_mode=difference,signalstats,"
              f"metadata=print:key=lavfi.signalstats.YAVG:file={stats}")
        r = subprocess.run([ff, "-v", "error", "-i", path, "-vf", vf, "-an", "-f", "null", "-"], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("ffmpeg could not read frame statistics: " + r.stderr.strip()[-400:])
        text = open(stats).read() if os.path.exists(stats) else ""
    return parse_diff_stats(text, skip_s)


def parse_diff_stats(text, skip_s=0.0):
    out, t = [], None
    for line in text.splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"lavfi\.signalstats\.YAVG=([0-9.]+)", line)
        if m and t is not None and t >= skip_s - 1e-6:
            out.append((t, float(m.group(1))))
    return out


def pick_window(diffs, length_s, fps, settle_s):
    """Start time of the window of length_s with the steadiest motion after settle_s.

    diffs: [(time_s, diff)]. Windows whose mean is under STILL_DIFF count only when nothing moves enough. Steadiest
    means the lowest spread of the per-frame difference. Ties go to the earlier window."""
    n = max(1, int(round(length_s * fps)))
    vals = [(t, d) for t, d in diffs if t >= settle_s - 1e-6]
    if len(vals) < n:
        return None
    best = None
    for i in range(0, len(vals) - n + 1):
        win = [d for _, d in vals[i:i + n]]
        mean = sum(win) / n
        spread = (sum((d - mean) ** 2 for d in win) / n) ** 0.5
        moving = mean >= STILL_DIFF
        key = (0 if moving else 1, round(spread, 6), i)
        if best is None or key < best[0]:
            best = (key, vals[i][0], mean, spread)
    _, start, mean, spread = best
    # tblend's first value describes the change into frame 1; the window starts one frame earlier
    start = max(0.0, start - 1.0 / fps)
    return {"start": round(start, 3), "mean_diff": round(mean, 3), "spread": round(spread, 3)}


def trim_window(clip_s, length_s, start=None, end=None, settle_s=0.0):
    """Check and settle a kept window. Returns (start, end). Raises ValueError with a plain reason."""
    if length_s <= 0:
        raise ValueError("the shot has no duration_ms")
    if start is None:
        start = settle_s
    if start < 0:
        raise ValueError("--start must be 0 or more")
    if end is None:
        end = start + length_s
    if end <= start:
        raise ValueError("--end must be after --start")
    if end - start < length_s - 1e-3:
        raise ValueError(f"the window is {end - start:.3f}s but the shot needs {length_s:.3f}s")
    end = start + length_s  # cut to the shot's length, never longer
    if clip_s is not None and end > clip_s + 1e-3:
        raise ValueError(f"the window ends at {end:.3f}s but the take is only {clip_s:.3f}s long")
    return round(start, 3), round(end, 3)


def cut(src, dst_tmp, start, length_s, keep_audio, fps=None):
    ff = need_tool("ffmpeg")
    cmd = [ff, "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", src, "-t", f"{length_s:.3f}"]
    if fps:
        cmd += ["-r", str(fps)]
    cmd += ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    cmd += ["-c:a", "aac", "-b:a", "192k"] if keep_audio else ["-an"]
    run_tool(cmd + [dst_tmp], "ffmpeg could not cut the take")


def extract_wav(src, dst_tmp, start=None, length_s=None, rate=48000, mono=False, pad_to=None):
    """Cut src to length_s from start; pad_to pads the cut with silence up to that many seconds."""
    ff = need_tool("ffmpeg")
    cmd = [ff, "-v", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", src]
    if pad_to is not None and length_s is not None and pad_to > length_s:
        cmd += ["-af", f"atrim=0:{length_s:.3f},apad=whole_dur={pad_to:.3f}"]
    elif length_s is not None:
        cmd += ["-t", f"{length_s:.3f}"]
    cmd += ["-vn", "-ac", "1" if mono else "2", "-ar", str(rate), "-c:a", "pcm_s16le", "-f", "wav", dst_tmp]
    run_tool(cmd, "ffmpeg could not write the audio")


def run_tool(cmd, what):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{what}: {r.stderr.strip()[-600:]}")


def test_still(dst, size=(480, 864)):
    ff = need_tool("ffmpeg")
    run_tool([ff, "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size[0]}x{size[1]}:rate=1",
              "-frames:v", "1", dst], "ffmpeg could not make a test still")


# ---------------------------------------------------------------- files

def write_json(path, data):
    """JSON with ensure_ascii=False, two-space indent, final newline; temp file in the same folder, then rename."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def place(tmp, dst):
    """Move tmp to dst without ever replacing an existing dst. Returns False when dst already exists."""
    try:
        os.link(tmp, dst)
    except FileExistsError:
        return False
    except OSError:
        # file systems without hard links: fall back to an exclusive create and a copy
        try:
            with open(dst, "xb") as w, open(tmp, "rb") as r:
                shutil.copyfileobj(r, w)
        except FileExistsError:
            return False
    os.remove(tmp)
    return True


def next_number(folder, prefix, ext):
    """The next free n for <prefix>-<n><ext> in folder (1 when none)."""
    pat = re.compile(re.escape(prefix) + r"-(\d+)" + re.escape(ext) + r"$")
    top = 0
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            m = pat.match(f)
            if m:
                top = max(top, int(m.group(1)))
    return top + 1


# ---------------------------------------------------------------- memory

def memory():
    """{free_gb, total_gb, source} for unified memory on this machine."""
    ef, et = os.environ.get("KAITO_MEM_FREE_GB"), os.environ.get("KAITO_MEM_TOTAL_GB")
    if ef:
        return {"free_gb": float(ef), "total_gb": float(et or ef), "source": "env"}
    if sys.platform == "darwin":
        try:
            vm = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=10).stdout
            page = int(re.search(r"page size of (\d+) bytes", vm).group(1))
            pages = 0
            for key in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"):
                m = re.search(re.escape(key) + r":\s+(\d+)", vm)
                if m:
                    pages += int(m.group(1))
            total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=10).stdout.strip())
            return {"free_gb": round(pages * page / GB, 1), "total_gb": round(total / GB, 1), "source": "vm_stat"}
        except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
            pass
    try:
        info = open("/proc/meminfo").read()
        avail = int(re.search(r"MemAvailable:\s+(\d+)", info).group(1)) * 1024
        total = int(re.search(r"MemTotal:\s+(\d+)", info).group(1)) * 1024
        return {"free_gb": round(avail / GB, 1), "total_gb": round(total / GB, 1), "source": "meminfo"}
    except (OSError, AttributeError, ValueError):
        return {"free_gb": None, "total_gb": None, "source": "unknown"}


# ---------------------------------------------------------------- running engines

def caffeinate():
    """Keep the Mac awake while this process lives (caffeinate -dimsu -w <pid>). Returns the Popen or None."""
    if os.environ.get("KAITO_CAFFEINATE", "1") == "0" or sys.platform != "darwin":
        return None
    exe = shutil.which("caffeinate")
    if not exe:
        return None
    try:
        return subprocess.Popen([exe, "-dimsu", "-w", str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


def engine_env(extra=None):
    env = dict(os.environ)
    env.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")  # torch engines: unsupported MPS ops fall back to CPU
    env.update(extra or {})
    return env


def run_engine(cmd, env=None, timeout=None, log=None, cwd=None):
    """Run an engine, its output streamed to stderr. Returns {rc, seconds, peak_gb, tail}.

    On macOS the command runs under /usr/bin/time -l, which reports the peak memory footprint (Metal included)."""
    timer = os.environ.get("TIME_BIN", "/usr/bin/time")
    wrap = sys.platform == "darwin" and timer and os.path.isfile(timer) and os.access(timer, os.X_OK)
    full = ([timer, "-l"] + list(cmd)) if wrap else list(cmd)
    t0 = time.time()
    tail = []
    try:
        p = subprocess.Popen(full, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True, errors="replace", cwd=cwd)
    except FileNotFoundError as e:
        raise ToolMissing(f"cannot run {cmd[0]}: {e}")
    killer = None
    if timeout:
        killer = threading.Timer(timeout, p.kill)
        killer.start()
    try:
        for line in p.stdout:
            tail.append(line.rstrip("\n"))
            del tail[:-80]
            print(line, end="", file=sys.stderr, flush=True)
        rc = p.wait()
    finally:
        if killer:
            killer.cancel()
    secs = round(time.time() - t0, 1)
    return {"rc": rc, "seconds": secs, "peak_gb": parse_peak(tail), "tail": tail}


TIME_LINE = re.compile(r"^\s*\d+(\.\d+)?\s+(real\b.*|[a-z][a-z /()-]*)$")


def engine_lines(lines, n=6):
    """The last n lines the engine itself printed, without the /usr/bin/time -l report that follows them."""
    return [ln for ln in lines if ln.strip() and not TIME_LINE.match(ln)][-n:]


def parse_peak(lines):
    """Peak memory in GB from /usr/bin/time -l output: the footprint line when present, else max RSS."""
    foot = rss = None
    for ln in lines:
        m = re.match(r"\s*(\d+)\s+peak memory footprint", ln)
        if m:
            foot = int(m.group(1))
        m = re.match(r"\s*(\d+)\s+maximum resident set size", ln)
        if m:
            rss = int(m.group(1))
    v = foot or rss
    return round(v / GB, 2) if v else None


class PsSampler:
    """Polls ps for the largest resident size of processes whose command matches a pattern (ComfyUI in bench)."""

    def __init__(self, pattern, every=2.0):
        self.rx = re.compile(pattern, re.I)
        self.every = every
        self.peak = 0
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)

    def _loop(self):
        while not self._stop.is_set():
            try:
                out = subprocess.run(["ps", "-axo", "pid=,rss=,command="], capture_output=True, text=True, timeout=10).stdout
            except (OSError, subprocess.SubprocessError):
                out = ""
            total = 0
            for ln in out.splitlines():
                parts = ln.strip().split(None, 2)
                if len(parts) == 3 and self.rx.search(parts[2]) and int(parts[0]) != os.getpid():
                    try:
                        total += int(parts[1]) * 1024
                    except ValueError:
                        pass
            self.peak = max(self.peak, total)
            self._stop.wait(self.every)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop.set()
        self._t.join(timeout=5)

    @property
    def peak_gb(self):
        return round(self.peak / GB, 2) if self.peak else None
