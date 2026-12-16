"""Exact armor-test rebuild: place ElevenLabs effects on the ORIGINAL's sound times -> sfx_exact.wav (19.73 s, 48 kHz stereo).

The cue times come from the original Short's own audio (onsets per 0.1 s band map, 2026-12-08); the original has no music,
so neither do we. Each clip is peak-normalised, then set to its target peak. `lead` shifts a clip so its first loud
moment (not its file start) lands on the cue. Mixing only: nothing is synthesised here.
Usage: python mix_sfx_exact.py <ffmpeg.exe>
"""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SR = 48000
LENGTH_S = 19.73

# (event seconds, file, target peak dBFS, lead = clip's own onset in seconds)
CUES = [
    # leather tier
    (0.02, "intro_whoosh", -9, 0.00),
    (0.35, "leather_equip", -9, 0.08),
    (0.50, "cardboard_thud", -16, 0.00),
    (1.30, "shotgun_rack", -12, 0.09),
    (1.72, "shotgun_blast", -3, 0.00),
    (1.80, "cardboard_rip", -11, 0.20),
    (2.10, "ok_chime_tinkle", -20, 0.00),
    (2.30, "dizzy_birds", -14, 0.00),
    (2.60, "cardboard_scatter", -17, 0.26),
    (3.40, "cardboard_scatter", -19, 0.26),
    (4.10, "cardboard_thud", -20, 0.00),
    (4.60, "fail_buzzer", -8, 0.00),
    (5.00, "sub_thump", -7, 0.02),
    # iron tier
    (6.20, "metal_equip", -8, 0.15),
    (6.90, "rifle_cock", -11, 0.07),
    (7.25, "rifle_cock", -12, 0.07),
    (7.78, "rifle_burst", -4, 0.00),
    (8.30, "rifle_burst", -4, 0.00),
    (8.80, "rifle_burst", -5, 0.00),
    (7.85, "ricochets", -13, 0.00),
    (8.60, "ricochets", -12, 0.00),
    (9.20, "huh_grunt", -13, 0.03),
    (9.45, "success_ding", -8, 0.00),
    # diamond tier
    (10.10, "diamond_equip", -10, 0.04),
    (10.75, "rifle_cock", -10, 0.07),
    (11.30, "sniper_bolt", -14, 0.06),
    (11.70, "sniper_shot", -2, 0.00),
    (12.30, "slowmo_rumble", -6, 0.39),
    (14.20, "slowmo_rumble", -7, 0.39),
    (13.40, "slowmo_impact", -6, 0.03),
    (16.40, "glass_creak", -9, 0.13),
    (16.70, "crystal_shatter", -1, 0.11),
    (17.30, "shards_settle", -8, 0.17),
    (17.80, "shards_settle", -10, 0.17),
    # verdict
    (18.30, "question_chord", -8, 0.00),
    (18.70, "sub_thump", -10, 0.02),
    (18.70, "ui_pop", -11, 0.00),
]


def load(ffmpeg: str, name: str) -> np.ndarray:
    raw = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(HERE / f"{name}.mp3"), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
        check=True, capture_output=True,
    ).stdout
    clip = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    peak = float(np.abs(clip).max()) or 1.0
    return clip / peak


def main() -> None:
    ffmpeg = sys.argv[1]
    mix = np.zeros((int(SR * LENGTH_S), 2), dtype=np.float32)
    cache: dict[str, np.ndarray] = {}
    for t, name, db, lead in CUES:
        clip = cache.setdefault(name, load(ffmpeg, name))
        start = max(0, int((t - lead) * SR))
        end = min(len(mix), start + len(clip))
        seg = clip[: end - start] * (10 ** (db / 20))
        fade = min(len(seg), int(0.03 * SR))
        if end == len(mix) and fade:
            seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
        mix[start:end] += seg
    tail = int(0.4 * SR)
    mix[-tail:] *= np.linspace(1, 0, tail)[:, None]
    peak = float(np.abs(mix).max())
    if peak > 0.89:
        mix *= 0.89 / peak
    pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
    with wave.open(str(HERE / "sfx_exact.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"sfx_exact.wav {LENGTH_S} s, {len(CUES)} cues, pre-limit peak {peak:.2f}")


if __name__ == "__main__":
    main()
