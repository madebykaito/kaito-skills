---
name: stickman-whatif-studio
description: Make one 55 to 66 second vertical story Short about a true history event or a "what if", told fast by a lively narrator with flat stick-figure cartoon people (big white heads, bean bodies, hats) inside saturated 3D Blender sets, a camera that never stops, a cut every 1.5 to 2.5 s and 1 to 3 caption words at a time. Picks and fact-checks the story, writes the script, voices it with Kokoro and renders headless. Use when the user wants a stickman history Short, a "why do soldiers break step on bridges" style story or a stick-figure explainer. Free tools only.
---

# Stickman What-If Studio

One finished Short per run: `1080x1920`, `30 fps`, 55 to 66 s, Blender EEVEE, H.264, -14 LUFS, voice only (plus a music file you supply, if any). Everything is free and local: Blender, Python, the Kokoro narrator, faster-whisper word times and the Nunito caption font.

Read `guide.md` once before you build. It holds the story rules, the cast options, the scene API (sets, people, timing, camera) and the look rules. `PROOF.md` has measured timings and a fresh-agent run. `examples/bridge/` is the worked example ("Why Soldiers Break Step on Bridges", 64 s, every fact sourced in `sources.md`). `examples/smoke/` is a 4.6 s kit test.

## When to use

- Use it for one true story or one "what if" that can be drawn as flat people in simple 3D places: streets, bridges, rooms, fields, ships, walls. Big physical moments (a crack, a fall, a crowd) beat abstract ones.
- Every fact must be checked on the web and written into `story/sources.md`. A fact you cannot back is cut.

## Setup (once)

1. Copy this folder to a work folder. The kit writes `kit/env.json` and your `story/` next to itself.
2. `python3 kit/setup.py` finds or installs everything and writes `kit/env.json`: a Python venv under `~/.cache/stickman-studio/` with `kokoro-onnx soundfile numpy pillow faster-whisper imageio-ffmpeg`, Blender 4.2 or newer (on a Mac install it from blender.org first), the Kokoro-82M voice model (about 350 MB), the faster-whisper `base.en` model and the Nunito font.
3. Below, `PY` is the `python` and `BLENDER` is the `blender` path in `kit/env.json`.

## Make one video

1. Pick the story: pitch 8, score each 1 to 5 (a strange act with a reason, a turn, drawable, checkable, a punch line). Fact-check the winner into `story/sources.md`.
2. Script `story/script.json`: 198 to 238 words. A hook in 3 s as plain fact, "You see," setup, the doubt with one quoted line, building steps, a payoff with the mechanism in one sentence, a last line that is the punch. No call to action. Commas and full stops only. Narrator voice `am_liam+am_puck`, speed `1.22`; quoted lines get their own voice and a `who`.
3. Cast `story/cast.json`, then `PY kit/chars.py story`. Open `story/cast/lineup.jpg` and check everyone reads at phone size.
4. Voice: `PY kit/voice.py story` writes `story/voice.wav` and `story/timing.json`. Its last line must say `engine kokoro` and 55 to 66 s.
5. Scene `story/scene.py`: starts with `from studio import *`. Copy the structure of `examples/bridge/scene.py`. One set per beat, 1000 m apart. Tie every event and every shot to a word with `T.at("word")`. Every shot moves. Every outdoor set gets ground, something behind, props in front, `mountains()` and `clouds()`.
6. Stills gate: `BLENDER -b --factory-startup --python kit/render.py -- story --stills auto`. Open every JPG in `story/stills/`. Fix and repeat until each one is right. Use `--stills 12.5,30.2` for exact moments.
7. Render: `BLENDER -b --factory-startup --python kit/render.py -- story`. Frames go to `story/frames/` and a stopped render resumes. `--frames 1-300` renders a part (delete old frames in a range before you redo it). `--preview` is half size with 8 samples. About 1.5 s a frame on an RTX 3070, so about 50 min for 64 s.
8. Finish: `PY kit/finish.py story` adds captions and the voice and writes `story/final.mp4`. Put a free music file in `story/music.mp3` first if you want one (it sits 18 dB under the voice).
9. Check: `PY kit/check.py story`. Every FAIL line names its fix. Open `story/check/sheet.jpg`, `hook.jpg` and `ending.jpg`.
10. Rate (optional): `PY rater/rate_prep.py story/final.mp4`, then ask a fresh Claude to rate that folder with `rater/RATER_PROMPT.md`. GOOD is every row 7 or more and 60 or more out of 80.

## Draft proof

`KIT_OUT=/some/folder sh kit/proof.sh` runs the smoke example end to end (cast, Kokoro voice, half size render, captions) and writes `$KIT_OUT/proof.mp4`, 4.6 s. It downloads the voice model on the first run.

## Rules that matter

1. One video. No series.
2. Free only. No keys, accounts or cards.
3. Original cast and story. Draw people with `kit/chars.py`; never use another channel's characters or scripts.
4. True facts only, each with a source page.
5. Never paint over a broken frame. Fix the scene and re-render it.
6. Headless only: Blender always runs with `-b`.
7. A fallback voice is a failed video. `check.py` fails any voice that is not Kokoro.

## Pitfalls

- A word said more than once needs `after=` in `T.at("word", after=37)`. The kit stops with an error instead of guessing.
- A camera inside a wall or a hill shows one flat colour. Look at the stills.
- People stand on the floor's height: give `at` the deck or bank height, not 0.
- Keep faces 1 to 4 m from the camera, groups 5 to 15 m, wides 20 to 40 m.
- Night sets need lights (`lamp_post(..., lit=True)`, glow bulbs, `light("POINT", ...)`).
- The hook shot starts mid-action. The last frame lands on the punch line.
