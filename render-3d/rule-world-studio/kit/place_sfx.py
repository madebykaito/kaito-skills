"""place_sfx.py: Place user-supplied SFX clips onto exact pop times from STORY/plan.json -> sfx.wav.

Pure mixing only: nothing is synthesized here. Drop your own 7 sound clips (from Pixabay Sound
Effects, personal recordings, or ElevenLabs) into STORY/sounds/ with any ffmpeg-readable format
(.mp3, .wav, .ogg, .m4a):
  - coin_pop
  - coin_shower
  - sparkle_burst
  - big_coin_clang
  - cash_register
  - fail_buzzer
  - success_ding

Usage:
  python kit/place_sfx.py examples/sound_town
  python kit/place_sfx.py STORY --sounds STORY/sounds --out STORY/sfx.wav
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

KIT = Path(__file__).resolve().parent
SR = 48000
EXTS = (".mp3", ".wav", ".ogg", ".m4a", ".flac")

# pop kind -> list of (clip_stem, target peak dBFS, extra delay s)
SOUNDS = {
    "coin": [("coin_pop", -11, 0.0)],
    "fail": [("fail_buzzer", -15, 0.0)],
    "shower": [("coin_shower", -12, 0.0), ("coin_pop", -12, 0.0)],
    "starburst": [("sparkle_burst", -13, 0.0), ("coin_pop", -12, 0.05)],
    "giant_coin": [("big_coin_clang", -9, 0.0)],
}
EXTRA = {
    "$1,000,000": [("cash_register", -10, 0.10), ("success_ding", -12, 0.45)],
}


def find_ffmpeg() -> str:
    env_p = KIT / "env.json"
    if env_p.exists():
        ff = json.loads(env_p.read_text(encoding="utf-8")).get("ffmpeg")
        if ff and os.path.exists(ff):
            return ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    w = shutil.which("ffmpeg")
    if not w:
        sys.exit("Missing ffmpeg. Run python kit/setup.py or put ffmpeg on PATH.")
    return w


def resolve_clip(sounds_dir: Path, stem: str) -> Path | None:
    for ext in EXTS:
        cand = sounds_dir / f"{stem}{ext}"
        if cand.exists():
            return cand
    return None


def load_clip(ffmpeg: str, path: Path) -> tuple[np.ndarray, float]:
    raw = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
        check=True,
        capture_output=True,
    ).stdout
    clip = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    peak = float(np.abs(clip).max()) or 1.0
    clip /= peak
    loud = np.nonzero(np.abs(clip).max(axis=1) > 0.1)[0]
    return clip, (loud[0] / SR if len(loud) else 0.0)


def main() -> None:
    ap = argparse.ArgumentParser(description="Mix user-supplied SFX clips onto plan.json pop times.")
    ap.add_argument("story", help="Story folder containing plan.json (e.g. examples/sound_town)")
    ap.add_argument("--sounds", default=None, help="Folder with the 7 sound clips (default: STORY/sounds)")
    ap.add_argument("--out", default=None, help="Output WAV path (default: STORY/sfx.wav)")
    ap.add_argument("--strict", action="store_true", help="Exit with error if any sound clip is missing")
    args = ap.parse_args()

    story_dir = Path(args.story).resolve()
    plan_path = story_dir / "plan.json"
    if not plan_path.exists():
        sys.exit(f"Missing plan.json in {story_dir}")

    sounds_dir = Path(args.sounds).resolve() if args.sounds else (story_dir / "sounds")
    out_wav = Path(args.out).resolve() if args.out else (story_dir / "sfx.wav")

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    length_s = float(plan["duration_s"])
    ffmpeg = find_ffmpeg()

    mix = np.zeros((int(SR * length_s), 2), dtype=np.float32)
    cache: dict[str, tuple[np.ndarray, float] | None] = {}
    missing: set[str] = set()
    cues = []
    for pop in plan.get("pops", []):
        for name, db, delay in SOUNDS.get(pop["kind"], []) + EXTRA.get(pop.get("text", ""), []):
            cues.append((float(pop["start"]) + delay, name, db))

    placed = 0
    for t, name, db in cues:
        if name not in cache:
            clip_p = resolve_clip(sounds_dir, name)
            if clip_p is None:
                missing.add(name)
                cache[name] = None
            else:
                cache[name] = load_clip(ffmpeg, clip_p)
        item = cache[name]
        if item is None:
            continue
        clip, lead = item
        start = max(0, int((t - lead) * SR))
        end = min(len(mix), start + len(clip))
        if end <= start:
            continue
        seg = clip[: end - start] * (10 ** (db / 20))
        fade = min(len(seg), int(0.03 * SR))
        if end == len(mix) and fade:
            seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
        mix[start:end] += seg
        placed += 1

    if missing and args.strict:
        sys.exit("Missing sound clip(s) in " + str(sounds_dir) + ": " + ", ".join(sorted(missing)))

    tail = int(0.4 * SR)
    if len(mix) > tail:
        mix[-tail:] *= np.linspace(1, 0, tail)[:, None]
    peak = float(np.abs(mix).max())
    if peak > 0.89:
        mix *= 0.89 / peak

    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())

    print(f"PLACE_SFX OK: {out_wav} ({length_s:.1f} s, {placed}/{len(cues)} cues mixed, pre-limit peak {peak:.2f})")
    if missing:
        print(f"Skipped missing clips in {sounds_dir}: {', '.join(sorted(missing))}")
        print("Expected stems: coin_pop, coin_shower, sparkle_burst, big_coin_clang, cash_register, fail_buzzer, success_ding")


if __name__ == "__main__":
    main()
