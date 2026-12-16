---
name: story-video-studio
description: Make a 60 to 90 second vertical second-person survival thriller ("Imagine you...") for Reels, Shorts or TikTok. Real low-poly 3D sets with flat 2D stickmen, a narrator, word-timed captions, a DAY and clock HUD, 3 to 4 rules that pay off, a twist, and a two-choice ending people argue about. Built in code with three.js driven by Playwright, no AI images or video. Use when the user wants a stickman survival story, a "rules" thriller, a "Day 1" series, or says "story video studio". Free tools only.
---

# Story Video Studio

One run makes one finished part: `1080x1920`, 30 fps, 60 to 90 s (60 to 75 s works best), a new shot every 1.5 to 3 s. It ends with a two-option choice screen, "COMMENT BELOW" and "FOLLOW FOR DAY 2".

The look: low-poly 3D sets with real lights and shadows, flat stickmen with dot eyes, a HUD with `DAY n` and a clock that moves forward, tilted rule stickers, chunky captions with one accent word, a dark music bed made in code, sound effects.

Not for: real footage, glossy 3D characters, AI frames, or music with vocals. Never use Blender here: every set is simple shapes in code.

## What is in this folder

| file | what it is |
|---|---|
| `story_video_prompt.md` | the full spec: format, story checklist, look, shots, build steps, gotchas, and the six engine files |
| `scripts/extract_engine.py` | writes the six engine files from the prompt into `PROJECT/engine/` |
| `scripts/make.sh` | voice, sound mix, frames and encode for one part |
| `examples/proof/` | a 7 second scene (`lines.json`, `film.html`, `sfx.json`) that runs end to end |
| `rater/` | the optional AI animation rater (`rate_prep.py`, `RATER_PROMPT.md`, `HOWTO.md`) |
| `PROOF.md` | how two full videos were made and how they rated |

## Setup (once)

1. Python 3.10 or newer, ffmpeg (or `imageio-ffmpeg`), and Chrome or Playwright Chromium.
2. `python3 -m pip install playwright kokoro-onnx soundfile faster-whisper edge-tts numpy pillow imageio-ffmpeg`, then `python3 -m playwright install chromium` if Chrome is missing.
3. Make an empty project folder. Do not copy the prompt into it as `CLAUDE.md`: read `story_video_prompt.md` from this folder instead.
4. `python3 scripts/extract_engine.py PROJECT` writes `PROJECT/engine/` (`stage.js`, `render.py`, `voice.py`, `sound.py`, `encode.py`, `fetch_vendor.py`). Then `python3 PROJECT/engine/fetch_vendor.py` downloads three.js and cannon-es into it (about 2 MB).
5. First runs download, free and once: the Kokoro voice (about 350 MB), a timing model (about 145 MB) and the Mixkit sound effects. All of it lands in `PROJECT/engine/`.

## Steps for one video

Read `story_video_prompt.md` sections 1 to 8 and follow them. In short:

1. **Start gate.** Ask once, with defaults filled in: the idea (or pitch 10 premises and score them), the setting, the length (default 70 s), the narrator (`free` is Kokoro `am_michael`; ElevenLabs only if the user already pays for it).
2. **Story.** Write the beat sheet and the script, and show both. Fill the 10-row story checklist (a cold open at a clock time, a real dilemma, a reversal at 30 to 70%, rules and one fact with a number, a cost that stays lost, false relief, an image or dialogue as the last line, a 50/50 choice, no filler, the 12-year-old test). Write numbers twice: `text` for the caption, `say` for the voice.
3. **`PART/lines.json`.** 20 to 30 lines with `text`, optional `say`, `pause`, `key` and `voice`. Narrator `am_michael`; characters `bm_george`, `af_bella`, `bf_emma`, `am_puck`, `am_fenrir`.
4. **Voice.** `python3 engine/voice.py PART` writes `narration.wav` and `timing.js` (the time of every word). It warns when a caption word has no voice under it. Length must land between 58 and 85 s.
5. **`PART/film.html`.** One canvas `#film` (1080x1920), an import map for `three`, `timing.js`, and one module that imports `../engine/stage.js`, builds every set once, and defines `window.TOTAL`, `window.seek(t)` (a pure function of time) and `window.READY`. Copy the shape of `examples/proof/film.html`.
6. **Six stills.** `python3 engine/render.py PART/film.html PART/stills --at t1,t2,...` on the key shots. Show them. Check that the subject is near the aim point, every figure has light, light and shadow read, no text sits over text, and no counter fails to show its spoken number.
7. **Motion check.** Render 2 s around each cut at 30 images a second and look at them in order.
8. **Sound.** Write `PART/sfx.json`, then `python3 engine/sound.py PART TOTAL` (TOTAL is `voice_end` plus the end card). It mixes the voice, a ducking music bed 13 dB under it, a room tone and the effects, to -14 LUFS, and scans for dropouts.
9. **Render.** `python3 engine/render.py PART/film.html PART/frames`. It refuses a full render if a caption chunk ends on a function word. Software WebGL is slow (0.5 to 1.5 frames a second): split with `--from N --to M` across three terminals, or add `--gpu` where a graphics card is free.
10. **Encode.** `python3 engine/encode.py PART` writes `PART.mp4` (phone copy under 10 MB), `PART_master.mp4`, `sheet.jpg` and a pacing check. Fix any `PACING WARNING` or `STOP` and encode again.
11. **Cover and post kit.** `python3 engine/render.py "PART/film.html#cover" PART/cover`, then write `PART/post.md` (title, caption, 5 hashtags, pinned comment).
12. **Clean up.** Delete `frames/`, `vo/` and `stills/`. Deliver `PART.mp4`, `cover.jpg`, `post.md`.

`bash scripts/make.sh PROJECT/part1 [OUT_DIR]` runs steps 4, 8, 9 and 10 in one go (set `TAIL` if the end card is not 3.5 s). The folder above the part is the project, so its `engine/` is written there on first use.

## Checks before you call it done

- Captions are within 120 ms of the voice and read by meaning ("never open / the door / after dark"), at most 3 words each.
- Loudness is about -14 LUFS, the dropout scan is clean, and `encode.py` prints `pacing OK` (3.3 or more cuts per 10 s).
- Frame 0 shows the hero and the threat, with the first caption already on screen.
- Every counter reaches its final value no later than the word that says it, and stays 0.5 s.
- Every rule is paid off on screen, one rule breaks in the twist, and both ending options cost something.
- `seek(t)` is pure: no `Date.now()`, no unseeded random. Never use `ctx.filter` blur (it crashes long renders).
- Tell the user to listen once before posting. Claude cannot hear the audio.

Optional: run the rater (`rater/HOWTO.md`) on the MP4. A good video scores GOOD with no point under 7.

## Voice

Kokoro is the default. If it cannot run, `voice.py` falls back to `edge-tts`, then to the computer's own voice (macOS `say`, Windows SAPI, Linux `espeak-ng`). Force one with `"engine": "kokoro" | "edge" | "offline"` in `lines.json`. Word times always come from the local faster-whisper model. A finished voice file is not an input here: `voice.py` voices and times the lines itself.

## Part 2

Only when the user asks, with the vote result. Answer the vote in the first 8 s, keep every set, stickman and number, carry the rules over and add one, and end on a new choice.

## Licences

Sound effects come from Mixkit under its free licence and are downloaded into the user's project, never shipped here. The music is made in code. Kokoro is Apache 2.0. three.js and cannon-es are MIT.
