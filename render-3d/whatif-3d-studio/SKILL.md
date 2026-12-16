---
name: whatif-3d-studio
description: Make one 60 to 75 second vertical 3D explainer Short in the "How a Hole in Your Yard Becomes a ___" format. A suburban house and striped lawn sit over a soil block cut open like a cake, and a calm narrator builds an everyday thing step by step (If you dig a hole and fill it with water, you have a pond. But... So you... This is a liner). Photo-real Blender scene from free CC0 assets, Kokoro voice, one caption word at a time, a synthesized music bed. Use when the user wants a "how it works" cross-section explainer of a pond, septic tank, cistern, drain or other yard build. Free tools only.
---

# What-If 3D Studio

One finished Short per run: `1080x1920`, `30 fps`, 60 to 75 s, Blender EEVEE, H.264. Also `final_x78.mp4` (`1008x1152`) for X. The narrator is Kokoro `am_michael`, word times come from faster-whisper, captions use Nunito, and the music bed and sound effects are synthesized in `kit/sound.py`. Textures, skies and models are Poly Haven CC0 downloads.

Read `guide.md` once before you build. It holds the script formula, the world API (`kit/world.py`), the camera rules and the look rules from blind ratings. `PROOF.md` has every rating. `examples/pond/` is the worked example (script and scene). `examples/smoke/` is a 4.6 s kit test.

## When to use

- Use it for an everyday thing that can be "built" in or under a backyard and has 5 to 7 real problem and fix rounds with named parts (pond, cistern, French drain, compost heap, root cellar, retaining wall).
- Skip the premises the original page already made. `guide.md` lists them.
- Every "But" and every "This is a ___" must be real engineering. Cut a fact you are unsure of.

## Setup (once)

1. Copy this folder to a work folder.
2. Mac or Linux: `sh kit/setup.sh`. It puts a Python venv and about 570 MB of assets (Poly Haven textures, sky and models, the Nunito font, the Kokoro voice model) under `$WHATIF_ROOT`, default `~/.cache/whatif-3d-studio`, and prints the Blender path. Export the same `WHATIF_ROOT` in every later command. Blender 4.2 or newer must be installed (tested on 5.3.1 on a Mac and 5.2 on Windows). Windows: follow section 1 of `guide.md`.
3. Below, `PY` is `$WHATIF_ROOT/venv/bin/python` and `BLENDER` is the Blender path.

## Make one video

1. Premise: pitch 10 things, score each 1 to 5 (everyone knows it, 5 to 7 real "But" rounds, one "huh" fact, drawable with the kit, a pretty last shot).
2. Script `story/script.json`, 240 to 270 words: line 1 "If you [naive way], you have a [thing]"; 5 to 7 rounds of "But [failure]", "So you [fix]", "This is a [named part]"; one twist; "Add [touches]. Congratulations, you have built a [thing]." Give each line an `id`. List every claim with sure or unsure in `story/facts.md` and cut the unsure ones.
3. Voice: `PY kit/voice.py story` writes `story/narration.wav` and `story/timing.json`. It must print `voice: kokoro` and 64 to 76 s.
4. Scene `story/scene.py` with `build(W, T)` returning the camera shots. Copy the structure of `examples/pond/scene.py`. The cut face is the plane y = 0 and the camera stays at y < 0. Key every event to a word with `T.word(...)` and `T[id]`.
5. Stills gate: `BLENDER -b --factory-startup --python kit/build.py -- story --stills 0.5,4,9,15,22,30,38,46,55,63,70`. Look at every tile (subject big enough, nothing hidden in soil, no grey objects, water reads as water, photo-real). Fix and repeat.
6. Render: `BLENDER -b --factory-startup --python kit/build.py -- story --final` writes `story/frames/` (about 1.5 s a frame on an RTX 3070). `--preview` is half size with 8 samples (`story/preview_frames/`). `--range START-END` re-renders frames (frame = seconds x 30 + 1). `--cuts` re-renders the two frames at each cut. A stopped render resumes; delete frames before you re-render changed ones.
7. Sound, finish, check: `PY kit/sound.py story`, `PY kit/finish.py story`, `PY kit/check.py story`. `check.py` must print PASS and writes `story/qa_sheet.jpg`. Open it and look at every tile.
8. Rate (optional): `PY rater/rate_prep.py story/final.mp4`, then ask a fresh Claude to score that folder with `rater/RATER_PROMPT.md`. Done means every row is 7 or more of 10.

## Draft proof

`KIT_OUT=/some/folder sh kit/proof.sh` runs the smoke example end to end (Kokoro voice, half size render, sound, captions) and writes `$KIT_OUT/proof.mp4`, 4.6 s. The first run downloads about 570 MB.

## Rules that matter

1. One video. No series.
2. Free only. No keys, accounts or cards.
3. The voice is Kokoro `am_michael`. A fallback voice is a failed video and `check.py` fails it.
4. True facts only.
5. Never paint over a problem. Fix the scene and re-render.

## Pitfalls

- Keep your build between x -6 and 6 and y 0 and 6.
- Underground things show only at the cut face (y 0 to about 0.05) or inside an open hole.
- Build fins and tails into the body mesh. Thin boxes or planes used as fins render as opaque squares.
- If you change `scene.py` after a render, delete `story/frames/` first.
- `WHATIF_ROOT` must be the same in every command, or the kit cannot find its assets.
