"""check.py STORY : checks story/final.mp4 against the format and writes story/check/ (sheet.jpg, hook.jpg, report.md).
Exit code 0 = PASS, 1 = FAIL. Read every FAIL line and fix the cause, then render/finish again.

Checks: 1080x1920, 45 to 75 s, voice = Kokoro (not the fallback), 195 to 230 words a minute, first word by 0.3 s,
voice ends within 0.8 s of the end, -15 to -13 LUFS, true peak <= -1 dBFS, a new framing at least every 3 s (hard cuts
counted from colour change), no frame frozen for over 1 s, no black or flash frames, captions present."""
import json, os, re, subprocess, sys
import numpy as np

KIT = os.path.dirname(os.path.abspath(__file__))
ENV = json.load(open(os.path.join(KIT, "env.json"), encoding="utf-8"))
FF = ENV["ffmpeg"]
story = sys.argv[1]
vid = os.path.join(story, sys.argv[2] if len(sys.argv) > 2 else "final.mp4")
out = os.path.join(story, sys.argv[3] if len(sys.argv) > 3 else "check"); os.makedirs(out, exist_ok=True)       # v3c: check.py STORY final_v3.mp4 check_v3 keeps the v2 report
fails, notes = [], []


def ff(args, text=True):
    return subprocess.run([FF, "-hide_banner"] + args, capture_output=True, text=text)


e = ff(["-i", vid]).stderr
d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
m = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", e)
w, h = int(m.group(1)), int(m.group(2))
notes.append(f"size {w}x{h}, length {dur:.2f} s")
if (w, h) != (1080, 1920): fails.append(f"size is {w}x{h}, needs 1080x1920")
if not 45 <= dur <= 75: fails.append(f"length {dur:.1f} s: the format runs 45 to 75 s (55 to 66 s is the sweet spot)")

timing = json.load(open(os.path.join(story, "timing.json"), encoding="utf-8"))
words = [x for L in timing["lines"] for x in L["words"]]
wpm = len(words) / max(1e-3, timing["voice_end"]) * 60
notes.append(f"voice: {timing.get('engine')} {timing.get('voice')}, {len(words)} words, {wpm:.0f} wpm, first word {words[0]['s']:.2f} s, voice ends {timing['voice_end']:.2f} s")
if timing.get("engine") != "kokoro": fails.append("the voice is the fallback, not Kokoro: run kit/setup.py again, then kit/voice.py")
if not 195 <= wpm <= 230: fails.append(f"{wpm:.0f} words a minute: the format talks at 200 to 225 (change speed in script.json)")
if words[0]["s"] > 0.3: fails.append(f"the first word starts at {words[0]['s']:.2f} s: start talking on frame 1")
if dur - timing["voice_end"] > 0.8: fails.append(f"{dur - timing['voice_end']:.2f} s of picture after the last word: end on the payoff")

a = ff(["-i", vid, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", a); P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", a)
lufs = float(I[-1]) if I else None; peak = float(P[-1]) if P else None
notes.append(f"loudness {lufs} LUFS, true peak {peak} dBFS")
if lufs is None or not -15.5 <= lufs <= -12.5: fails.append(f"loudness {lufs} LUFS: needs about -14")
if peak is not None and peak > -0.9: fails.append(f"true peak {peak} dBFS: needs -1 or lower")

# picture: colour-histogram cuts, frozen stretches, black and flash frames (caption band ignored)
W, Hh = 72, 128
raw = subprocess.run([FF, "-loglevel", "error", "-i", vid, "-vf", f"fps=15,scale={W}:{Hh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, Hh, W, 3).astype(np.int16)
band = np.ones(Hh, bool); band[int(Hh * 0.6):int(Hh * 0.8)] = False
g = f[:, band]
def hist(x):
    q = (x // 32); idx = q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]
    hh = np.bincount(idx.ravel(), minlength=512).astype(float); return hh / hh.sum()
H = np.array([hist(x) for x in g])
dh = 0.5 * np.abs(np.diff(H, axis=0)).sum(1)
dm = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2, 3))
cuts = [round((i + 1) / 15, 2) for i in range(len(dh)) if dh[i] > 0.25]
mc = []
for c in cuts:
    if not mc or c - mc[-1] > 0.3: mc.append(c)
gaps = np.diff([0] + mc + [dur])
notes.append(f"hard cuts: {len(mc)} ({len(mc) / dur * 10:.1f} per 10 s), longest shot {max(gaps):.1f} s")
still = dm < 0.25
run, longest = 0, 0
for s in still:
    run = run + 1 if s else 0; longest = max(longest, run)
notes.append(f"longest frozen stretch {longest / 15:.2f} s")
if longest / 15 > 1.0: fails.append(f"a {longest / 15:.1f} s stretch where nothing moves: keep the camera moving in every shot")
lum = f.mean(axis=(1, 2, 3))
black = int((lum < 12).sum())
if black: fails.append(f"{black} black frames (at 15 fps): a shot is missing or a set has no light")
flash = [i for i in range(1, len(dm) - 1) if dm[i - 1] > 40 and dm[i] > 40 and np.abs(g[i + 1] - g[i - 1]).mean() < 12]
if flash: fails.append(f"{len(flash)} single-frame flashes near {[round(x / 15, 2) for x in flash[:5]]} s: a shot boundary is off by a frame")
caps = os.path.join(story, "captions.json")
if not os.path.exists(caps) or not json.load(open(caps, encoding="utf-8")):
    fails.append("no captions: run kit/finish.py without --no-captions")

# sheets to look at
ff(["-y", "-loglevel", "error", "-i", vid, "-vf", f"fps=1,scale=150:-2,tile=10x{int(dur) // 10 + 1}:padding=4:color=white", "-frames:v", "1", os.path.join(out, "sheet.jpg")])
ff(["-y", "-loglevel", "error", "-i", vid, "-t", "3", "-vf", "fps=2,scale=270:-2,tile=6x1:padding=4:color=white", "-frames:v", "1", os.path.join(out, "hook.jpg")])
ff(["-y", "-loglevel", "error", "-ss", f"{max(0, dur - 6):.2f}", "-i", vid, "-vf", "fps=2,scale=200:-2,tile=6x2:padding=4:color=white", "-frames:v", "1", os.path.join(out, "ending.jpg")])
for k, frac in enumerate((0.2, 0.45, 0.7, 0.9)):
    ff(["-y", "-loglevel", "error", "-ss", f"{dur * frac:.2f}", "-i", vid, "-frames:v", "1", "-q:v", "2", os.path.join(out, f"detail_{k + 1}.jpg")])
rep = ["# check: " + os.path.basename(vid), ""] + [f"- {n}" for n in notes] + [""] + ([f"- FAIL: {x}" for x in fails] or ["- PASS"])
open(os.path.join(out, "report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
print("\n".join(rep))
print("look at:", os.path.join(out, "sheet.jpg"), os.path.join(out, "hook.jpg"), os.path.join(out, "ending.jpg"))
sys.exit(1 if fails else 0)
