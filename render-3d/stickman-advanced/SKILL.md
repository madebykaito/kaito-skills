---
name: stickman-advanced
description: Make one 55 to 66 second vertical true-story Short with flat stick-figure people in drawn costumes inside full 3D Blender sets, using a shipped pack of 129 hand-drawn textures, props and costumes for a European town around 1900 (town hall, market, barracks, range, train, fair, mayor's office, shop, palace hall). Film camera with a new framing every 1.4 s and soft dissolves, Kokoro narrator, 1 to 3 caption words at a time. Use when the user wants the advanced stickman history Short and the story fits a town around 1900 (swindles, inventions, strikes, fires, duels). Free tools only.
---

# Stickman Advanced

One finished Short per run: `1080x1920`, `30 fps`, 55 to 66 s, Blender EEVEE, H.264, -14 LUFS, voice only (plus a music file you supply, if any). Everything is free and local. The art pack (`kit/art_v3b/`, 129 PNGs, 17 MB) is in this folder and needs no download.

Read `guide.md` once before you build. It holds the story rules, the cast and costume options, the scene API (the look, sets, people, timing, `Cam`) and the look rules. `PROOF.md` has measured timings and critic scores. `examples/shoemaker/` is the worked example ("The Shoemaker Who Robbed a Town Hall", 1906) with its script, sources, cast, timing and the full scene.

## When to use

- Use it for a true story (or a "what if") that happens in a European town around 1900. The pack was drawn for that one world: cobbled squares, brick and plaster houses, a town hall with a clock tower, a market, a barracks yard, a range, a steam train, a fair, an office, a shop and a palace hall, with soldiers, a kaiser, a mayor, a cobbler, a policeman and townsfolk to wear.
- Do not promise a drawn thing the pack does not have (`kit/art_v3b/SOURCES.md` lists every file). A story at sea, in a jungle, in space, in Rome or today needs shapes built in code, which look different next to the drawings, or your own drawings added as `kit/art_v3b/<name>.png`. Claude cannot draw new pictures.
- For a plainer stickman Short without the art pack, use `stickman-whatif-studio`.

## Setup (once)

1. Copy this folder to a work folder. The kit writes `kit/env.json` and the drawn hands into `kit/art_v3b/`.
2. `python3 kit/setup.py` finds or installs everything and writes `kit/env.json`: a Python venv under `~/.cache/stickman-studio/` with `kokoro-onnx soundfile numpy pillow faster-whisper imageio-ffmpeg`, Blender 4.2 or newer, the Kokoro-82M voice model, the faster-whisper `base.en` model and the Nunito font. Use Blender 5.2 or newer if you can: on 4.x the kit skips the distance haze and the in-render grade. On a Mac install Blender from blender.org first.
3. Free textures, skies and models (CC0, no account): `python3 kit/assets.py fetch` (about 150 MB into `~/.cache/stickman-studio/polyhaven/`) and `python3 kit/assets.py kenney` (16 MB of Kenney kits).
4. Below, `PY` is the `python` and `BLENDER` is the `blender` path in `kit/env.json`.

## Make one video

1. Pick the story: pitch 8, score each 1 to 5 (a strange act with a reason, a turn, drawable, fits the pack, checkable, a punch line). Fact-check the winner into `story/sources.md`.
2. Script `story/script.json`: 198 to 238 words, hook in 3 s as plain fact, "You see," setup, doubt with one quoted line, building steps, payoff with the mechanism in one sentence, last line is the punch, no call to action. Narrator voice `am_liam+am_puck`, speed `1.22`.
3. Cast: `story/cast.json` (hats, hair, outfits, groups, crowd) and `story/cast_art2.json` (a drawn costume body per character). Run `PY kit/chars.py story` then `PY kit/chars_art2.py story`. Open `story/cast/lineup.jpg`.
4. Voice: `PY kit/voice.py story` writes `story/voice.wav` and `story/timing.json`. It must say `engine kokoro` and 55 to 66 s.
5. Scene `story/scene.py`: starts with `from studio import *` and the look block from section 6.0 of the guide. Copy the structure of `examples/shoemaker/scene.py` (and `scene_v3b.py`): sets 1000 m apart, people tied to words with `W(line, "word")`, `Cam(...)` shots that always move, dissolves, hard cuts only where the script punches.
6. Stills gate: `BLENDER -b --factory-startup --python kit/render.py -- story --stills auto`. Open every JPG in `story/stills/` and fix until each is right. A scene that checks `STUDIO_V3B`, like the example, also needs `--v3b` on every `render.py` line.
7. Render: `BLENDER -b --factory-startup --python kit/render.py -- story` writes `story/frames/` and `story/edit.json`; then `... story --handles` renders the dissolve sides into `story/frames_h/`. Both resume after a stop. `--frames 1-300` renders a part, `--preview` is half size and 8 samples. About 3 s a frame on an RTX 3070, so 1,880 frames take about 97 min plus 16 min of handles.
8. Finish: `PY kit/finish.py story` cross-fades the dissolves, grades, adds captions and the voice and writes `story/final.mp4`. Options: `--no-dissolves`, `--no-grade`, `--out`. A music file `story/music.mp3` sits 18 dB under the voice.
9. Check: `PY kit/check.py story`. Every FAIL names its fix. Open `story/check/sheet.jpg`, `hook.jpg` and `ending.jpg`.
10. Rate (optional): `PY rater/rate_prep.py story/final.mp4`, then ask a fresh Claude to rate that folder with `rater/RATER_PROMPT.md`. GOOD is every row 7 or more and 60 or more out of 80.

## Draft proof

`KIT_OUT=/some/folder sh kit/proof.sh` runs the example in a copy under `$KIT_OUT` (cast, costumes, Kokoro voice, the first second at half size in the art look) and writes `$KIT_OUT/proof.mp4`. Run the setup steps above first. It takes several minutes, mostly drawing 55 characters and building the 16,000 object scene.

## Rules that matter

1. One video. No series.
2. Free only. No keys, accounts or cards.
3. Original cast and story. Never use another channel's characters, scripts, names or logos.
4. True facts only, each with a source page.
5. Never paint over a broken frame. Fix the scene and re-render it.
6. Headless only, one Blender render at a time on one graphics card.
7. Stay inside the pack.

## Pitfalls

- A word said more than once needs `after=` in `W(...)`/`T.at(...)`. The kit stops with an error instead of guessing.
- A camera inside a wall, or a head cut by the frame edge, is not caught in code. Check stills and the frames around every fast move.
- If you change `scene.py` after a render, delete the affected frames in `story/frames/` and `story/frames_h/`, then re-render those and finish again.
- Pictures are sized for the closest view in the example. A much closer shot can look soft.
