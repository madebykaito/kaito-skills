"""place_sfx.py: Mix user-supplied SFX audio files onto a frame-accurate timeline into one sfx.wav.

Pure audio placement and mixing ONLY (zero synthesized tones, zero noise generation).
Uses numpy + the bundled imageio-ffmpeg binary (from kit/env.json) so MP3, WAV, OGG, or M4A
clips from Pixabay Sound Effects, personal recordings, or ElevenLabs all mix cleanly.

cues.json schema:
{
  "duration_s": 20.0,
  "sample_rate": 48000,
  "cues": [
    {"time_s": 1.65, "file": "sfx/air_cannon.mp3", "gain_db": -4.0, "label": "Tier 1 fire"},
    {"time_s": 1.80, "file": "sfx/cardboard_rip.wav", "gain_db": -3.0, "label": "Cardboard shatter"}
  ]
}

Usage:
  python kit/place_sfx.py examples/pink_studio_armor/cues.json --out examples/pink_studio_armor/sfx.wav
  python kit/finish.py STORY --audio STORY/sfx.wav --out STORY/final_with_sfx.mp4
"""
import argparse
import json
import os
import subprocess
import sys
import wave
import numpy as np

KIT = os.path.dirname(os.path.abspath(__file__))


def find_ffmpeg():
    env_p = os.path.join(KIT, "env.json")
    if os.path.exists(env_p):
        ff = json.load(open(env_p, encoding="utf-8")).get("ffmpeg")
        if ff and os.path.exists(ff):
            return ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    import shutil
    return shutil.which("ffmpeg")


def decode_audio(ff_bin, path, sr=48000):
    """Decode any audio file to float32 stereo numpy array shaped (N, 2)."""
    cmd = [
        ff_bin, "-loglevel", "error", "-i", path,
        "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(sr), "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        raise RuntimeError(f"ffmpeg decode failed for {path}: {proc.stderr.decode('utf-8', 'replace')}")
    arr = np.frombuffer(proc.stdout, dtype=np.float32)
    return arr.reshape(-1, 2)


def main():
    ap = argparse.ArgumentParser(description="Place and mix external SFX files from cues.json into one sfx.wav.")
    ap.add_argument("cues", help="Path to cues.json")
    ap.add_argument("--out", default=None, help="Output WAV path (default: sfx.wav next to cues.json)")
    ap.add_argument("--strict", action="store_true", help="Fail if any cue audio file is missing")
    args = ap.parse_args()

    ff = find_ffmpeg()
    if not ff:
        sys.exit("Missing ffmpeg. Run python kit/setup.py first.")

    cues_path = os.path.abspath(args.cues)
    base_dir = os.path.dirname(cues_path)
    spec = json.load(open(cues_path, encoding="utf-8"))
    dur_s = float(spec.get("duration_s", 20.0))
    sr = int(spec.get("sample_rate", 48000))
    cues = spec.get("cues", [])

    total_samples = int(round(dur_s * sr))
    mix = np.zeros((total_samples, 2), dtype=np.float32)
    placed, missing = 0, []

    for i, c in enumerate(cues, 1):
        rel = c.get("file", "")
        fpath = rel if os.path.isabs(rel) else os.path.join(base_dir, rel)
        if not rel or not os.path.exists(fpath):
            missing.append(f"#{i} ({c.get('time_s')}s): {rel}")
            continue
        t_s = max(0.0, float(c.get("time_s", 0.0)))
        gain_db = float(c.get("gain_db", 0.0))
        gain = 10.0 ** (gain_db / 20.0)
        clip = decode_audio(ff, fpath, sr=sr)
        if c.get("max_dur_s"):
            max_n = int(round(float(c["max_dur_s"]) * sr))
            clip = clip[:max_n]
        start_idx = int(round(t_s * sr))
        if start_idx >= total_samples:
            continue
        end_idx = min(total_samples, start_idx + len(clip))
        mix[start_idx:end_idx] += clip[: end_idx - start_idx] * gain
        placed += 1

    if missing and args.strict:
        sys.exit("Missing cue files:\n  " + "\n  ".join(missing))

    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    if peak > 0.89:
        mix *= 0.89 / peak

    pcm16 = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    out_wav = os.path.abspath(args.out) if args.out else os.path.join(base_dir, "sfx.wav")
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    print(f"PLACE_SFX OK: {out_wav} ({dur_s:.2f} s, {placed}/{len(cues)} cues mixed)")
    if missing:
        print(f"Skipped {len(missing)} missing cue file(s) (drop your WAV/MP3 files into sfx/ and re-run):")
        for m in missing[:10]:
            print(f"  - {m}")


if __name__ == "__main__":
    main()
