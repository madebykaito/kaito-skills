# PROOF.md: Measured Proof Render (`rule-world-studio`, v1 — Sound Town)

Built and verified locally on Windows with free tools only (**Blender 5.2.3 LTS**, Python 3.13, `pillow`, `numpy`, `imageio-ffmpeg`, `faster-whisper`, RTX 3070 8 GB, single-GPU safe runner).

## Proof Run Summary
- **Worked example:** `examples/sound_town/` ("Sound Town": every time someone makes your assigned sound you get one dollar; our hero's sound is a quiet page flip)
- **Format:** `1080x1920`, `30.00 fps`, `86.00 s` (`2,580` frames), H.264 `yuv420p`, `11.02 MB`, `audio=True` (voice-only narration; zero code-generated music or SFX)
- **Full EEVEE render time (16 samples, 1080x1920):** `787.0 s` (`13 min 07 s`, **`0.30 s/frame`** on RTX 3070)
- **Caption + coin pop composite & H.264 encode:** `69.44 s`
- **Automated QC (`kit/check.py`):** **PASS** (`0` black frames, mean luma min `48.9` / median `139.8` / max `216.2`, `1080x1920`, `30.00 fps`, `86.00 s`, voice audio verified)

## Visual Highlights
- **36 hard cuts (`1.4 to 3.4 s` each)** snapped cleanly to `words.json` across 9 packed, sunlit and moonlit toy-town sets (high aerial town opener with mountains, clouds, roads, toy cars, `SOUND BANK`, and 24+ plaza townsfolk; sunlit golden hot tub villa terrace; stocked 3-story pastel shopping mall with 60+ product boxes, indoor palms, and smiling shop banner; bright windowed gym; sunny porch; multi-level night party with string lights and balcony crowd; moonlit quiet park bench; sunny outdoor quiz stage with `50 - 0` scoreboard; and low-angle `SOUND BANK` + grand library finale with falling 3D confetti).
- **Captions & money pops:** One spoken word at a time from `words.json`, lime-yellow vertical gradient (`#E6F24A` to `#F7E23A`) with thick black outline at `60%` height, plus floating gold `$` coins, gold starbursts, silver `$0` fail pops, giant `$9` coin, and `+$200` / `$1,000,000` showers placed clear of signs and faces.
- **Optional SFX:** Run `python kit/place_sfx.py examples/sound_town` with your own 7 sound clips (`coin_pop`, `coin_shower`, `sparkle_burst`, `big_coin_clang`, `cash_register`, `fail_buzzer`, `success_ding`) in `examples/sound_town/sounds/` and mux via `ffmpeg`.
