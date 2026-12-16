---
name: military-history-explainers
description: Make ONE 60-75 second vertical 3D explainer Short about how a historic machine worked (a WW1 gun gear, an early tank, a siege engine, a ship's rangefinder...), rendered in Blender with plain shapes made in code, narrated, captioned and timed to the voice. Use when the user names a historic machine or mechanism and wants a "3D military engineering explainer" Short. Free tools only.
---

# Military History Explainers (v1)

One finished Short per run: `1080x1920`, `30 fps`, 60-75 s, Blender EEVEE, narration + word-timed captions + name pills + whip cuts, `-16 LUFS`. Tested on **Blender 5.2.3 LTS** (Windows, RTX 3070: 9 to 11 minutes for a full render) and Blender 5.3.1 on a Mac (preview size, 67 s in 6 minutes). Any GPU works, a CPU is slower.

The look: a bright cloudy sky over patchwork fields for "out in the world" shots, a warm wooden workshop with the machine on a test stand for "how it works" shots, the working parts in **orange**, a green/red ring that shows when the path is clear, heavy white captions at 62% height with key words in orange or green.

## 1. Hard rules (never break these)

1. **History only, encyclopedia level.** The subject is a machine or mechanism from history (roughly 1950 or earlier) and the video explains how it worked and why it mattered, the way an encyclopedia or museum sign does. Never give build, manufacture, modification or repair steps, working dimensions, materials or tolerances for any weapon, and nothing about ammunition or explosives beyond "it fired". If the user asks for that, say no and offer the history version.
2. **No current wars.** No live-conflict footage, no weapons from a war that is going on, no "which side is better today" angles.
3. **Our own geometry only.** Models are made in code with `kit/bkit.py` parts and helpers. A CC0 model is allowed only after you read its licence page the same day and note the URL + date in `STORY/sources.md`. Never game rips, never another channel's models or footage.
4. **Every fact has a source.** Each script line traces to a row in `STORY/sources.md` (encyclopedia, museum, book). Numbers must appear there word for word; `kit/check.py` fails a number that does not. Write the narration in your own words: never copy any video's script.
5. **One Blender render at a time, always headless.** `kit/render.py` refuses to start when another Blender runs. No windows pop up, nothing plays sound.
6. **Free tools only.** Claude subscription, Blender, Python, the free voice. No accounts or keys are needed. Music only if the user has the rights to a file (or none: the video works with voice alone). Never make music or sound effects with code.

## 2. Ask once, then build

Send one short message and wait:
1. **The machine** (default if they say "you pick": the 1915 synchronised machine gun, the worked example). If it breaks rule 1 or 2, offer the nearest history subject instead.
2. **Voice:** the free Kokoro voice (default), the computer's own voice, or their own recording (`STORY/voice.wav`, read from `script.md`).
3. **Music:** none (default) or a music file they have the rights to.

## 3. Steps

1. **Setup once:** `python kit/setup.py` (finds Blender, installs the Python packages, fetches a CC0 sky, the Montserrat font and the Kokoro voice; writes `kit/env.json`). `--offline` uses Blender's own sky and your computer's font and voice. `--no-kokoro` skips the 340 MB voice files and uses the computer's voice (macOS `say`).
2. **Make the story folder:** `stories/<slug>/`. Two worked examples to copy from: `examples/propeller_gun/` (a plane, a gun gear on a test stand) and `examples/mark1_tank/` (a tracked vehicle: track plates running round a rhomboid hull, a hull that rests on trench walls and slopes, a fields plane with a hole for the trench).
3. **Research → `sources.md`:** 8-12 facts with the source, dated. You need: the problem, a first attempt with a named person and a date, why it failed, the clever fix and how its parts move, one striking number, what happened after.
4. **Script → `script.md`:** one beat per line `[beat_id] words`. About 200-215 words, 14-16 beats. Mark key words `*orange*` or `+green+` (green = "it works / clear"). The arc that works:
   - `pov` a "you / this pilot / this crew" hook that states the problem in one line;
   - the year and why the problem exists;
   - what goes wrong (one vivid line);
   - the first fix, with a named person (gets a **pill**: `Name · Month Year`);
   - it works, with a number; then the setback;
   - the clever fix, **slowed down**: name each moving part (cam, rod, track, gear...) in the order it moves;
   - the one striking number;
   - what it changed (a second pill);
   - a two-line kicker that flips the opening line.
   Plain words, one idea per line, no "X, not Y" lines. Key-word marks work per word: mark a phrase word by word (`*barbed* *wire*`) and keep a possessive inside the marks (`*Wilson's*`).
5. **Voice + timing:** `python kit/voice.py STORY` (free voice) or put your own `STORY/voice.wav` there and run `python kit/voice.py STORY --align-only`. It shortens long pauses to 0.3 s (the format talks fast, about 190-215 words a minute), times every word with faster-whisper and writes `timing.json`. Aim for 60-75 s.
6. **Plan → `plan.json`:** the pills (`text`, `beat`, `seconds`) and cuts (`whip` by default).
7. **Scene → `scene.py`:** one shot per beat, each with a `build(ctx)` and an `update(state, t, u, ctx)`. Use the parts in `kit/bkit.py` (`monoplane`, `propeller`, `machine_gun`, `rotary_engine`, `cam_disc`, `ring_overlay`, `shed`, `stand`, `Shards`, `Smoke`, `trench_lines`...) and the helpers (`box`, `cyl`, `loft`, `extrude_poly`, `wing`, `strut`, `torus`) for anything new. Shot rules:
   - "World" shots: `K.sky_sun()` + `K.fields_mat()`, the machine stays still and the ground slides under it.
   - "How it works" shots: `world="dark"` + `K.shed(...)` with the mechanism on `K.stand(...)`, moving parts in orange, slowed down so each part is readable.
   - Every shot moves (slow push, orbit or tracking); nothing holds still longer than 1.5 s.
   - A vertical frame is narrow (about 36° across at 21 mm): line things up toward the camera or stack them top to bottom, never side by side.
   - First shot and last shot rhyme (same viewpoint), so the kicker lands where the video began.
8. **Stills gate (seconds):** `python kit/render.py STORY --stills auto --preview` → look at `STORY/stills/sheet.jpg`. `auto` takes the middle of each shot; for timed moments (a hit, a reveal, a ring turning red) add exact times: `--stills 12.4,18.3,46.6 --preview`. Every shot must show its subject clearly in the middle 60% of the frame with no seam at the horizon. Long machines (a tank, a ship) may be cropped on purpose in close shots, as long as the moving part the line is about is whole. Fix and repeat until all pass.
9. **Full render:** `python kit/render.py STORY` (`--resume` continues after a stop).
10. **Finish:** `python kit/finish.py STORY [--music bed.mp3]` → `STORY/final.mp4`.
11. **Check:** `python kit/check.py STORY` must say PASS; open `STORY/qc_sheet.jpg` and look at every tile before calling it done.

## 4. Pitfalls

- Hiding a group: use `K.hide_tree(obj)`; `hide_render` on a parent does not hide its children.
- A propeller blade sweeping through the camera: hide the propeller while the camera crosses its disc (see `u_gap` in the example).
- Fast spinning parts: above 6 turns a second show `prop_blur_disc` and turn the blades at a slow visual speed (`K.spin`); slow-motion shots turn them for real.
- Blender 5 changed some names; `bkit._try()` sets a property only if it exists, so the kit runs on 4.2 to 5.2.
- Long render? `--preview` renders at half size for a fast motion check first.
- Anything dug into the ground (trenches, craters): one big `fields_mat` plane at ground level hides it. Build the ground around the hole instead (`fields_around()` in `examples/mark1_tank/scene.py`).
- Bullets and tracers: the example's `Volley` flies along +Y only. Real-speed tracers aimed at the camera cross a vertical frame in 1-2 frames and vanish; slow them to about 30 m/s and let them pass close to the lens (`b_cut` / `u_cut` in the tank example).
- Whisper sometimes gives a word zero length; `voice.py` only cuts pauses where the audio is really quiet, so no word gets clipped. If a caption still shows a wrong word, check `words.json`.
