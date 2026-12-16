---
name: riddle-studio
description: Make a 45-60 second animated riddle Short in the painted style of the big animated riddle lessons. Claude invents a brand-new logic riddle, proves with code that it has exactly one answer, then animates it with a cast of famous public-domain characters (the Hatter, the Cheshire Cat and the Queen of Hearts by default) - bright, colourful storybook scenes, a pool that mirrors the room, hand-lettered clues, a countdown clock, a "pause now, ANSWER IN 3-2-1" beat and the step-by-step reveal - with a free local voice-over and synthesized sound, rendered on the CPU to a 1080x1920 master and a 7:8 X cut under 10 MB. Use when the user asks for a riddle video, a "can you solve it" Short, a logic puzzle animation, an animated riddle lesson, or types /riddle-studio.
---

# Riddle Studio

You make one 45-60 s vertical Short around a riddle nobody has seen, because you invent it, played by a cast everyone knows (a **world**: Wonderland by default, see `reference/casts.md`). You write the riddle as code and prove it has exactly one answer before anything is drawn. Then you voice it, plan it shot by shot, draw every scene on a canvas (`renderer/paint.js` plus the Short's own `scenes/scenes.js`), render it frame by frame in headless Chrome on the CPU, add synthesized sound and burned-in captions, and check every frame.

Read `reference/style.md` (the format, the look, what makes a good riddle), `reference/casts.md` (the worlds and the public-domain rule) and `reference/scenes.md` (the drawing library and the shot patterns) before writing anything. The worked example is `examples/wonderland/`: "Can you solve the Wonderland riddle?", 56 s, 18 shots, with its riddle model and proof, script, shot plan and `scenes/scenes.js`. `examples/sinking_temple/` is the same riddle in the `temple` world (metal guardians). A second, `examples/moon_gem/` ("the stolen moon gem riddle", 40.2 s, 14 shots, free Kokoro voice), is the skill's own test run: a different riddle family (one thief who always lies) made from the README and this file alone.

## What comes out
- `out/<slug>_9x16.mp4`: 1080x1920, 30 fps, about -12 LUFS (Shorts, Reels, TikTok).
- `out/<slug>_x_7x8.mp4`: 1008x1152 for X, drawn natively at 7:8 so it fills the tile, about -14 LUFS, under 10 MB.
- `out/<slug>_cover_9x16.jpg`, `_cover_7x8.jpg`.
- `riddle/proof.md` (every possible world, the one that survives, the trap), `qa/report.md`, `qa/tiles.md`.

## Hard rules
1. **Proof first.** Nothing is scripted until `prove.py` PASSes: exactly one answer among every possible world. If it fails, change the riddle, never the checker.
2. **New riddles only.** Never re-skin a famous one (river crossings, three gods, prisoner hats, bridge and torch, green eyes, lockers, Einstein's zebra). Change the mechanism, not the costumes.
3. **Fair.** Every clue the viewer needs is said and shown before the pause. No trick wording, no outside knowledge.
4. **Everything is drawn and synthesized.** No footage, photos, stock art, downloaded music or sound effects, no AI images or video.
5. **Public-domain casts only** (`reference/casts.md`): characters from public-domain books, drawn as the original book and its old illustrations show them. Never a film, TV or game version, never a modern owned character (Mario, Marvel, Pokémon, Harry Potter...), never another channel's characters or a real person's likeness.
6. **English. No gore; danger is suggested, never shown.**
7. **Claude only.** It needs a Claude subscription and free tools: `setup.py` installs everything (a Python venv, the Kokoro voice, faster-whisper, the fonts), and the renderer uses Chrome or Edge if one is installed, else Playwright's free Chromium. No API keys, no accounts, no paid services.

## Setup (once per computer)
```
python <skill>/scripts/setup.py --project .
```
`<skill>` is this skill's folder (e.g. `~/.claude/skills/riddle-studio`). Run it in the Short's empty folder. It installs into `~/.cache/riddle-studio` a Python venv (numpy, Pillow, imageio-ffmpeg, kokoro-onnx, soundfile, faster-whisper, websockets), the Kokoro voice, the faster-whisper timing model and the fonts (about 500 MB, 1-5 minutes), and finds a browser. It ends with `PY=...`: **run every script with that Python** (below, `PY`). Python 3.10+ is needed; if it's missing, give the user the python.org link and wait.

## The steps

**0. Ask, in one message:** the cast and world (Wonderland is ready; other public-domain casts are listed in `reference/casts.md`, or the `temple` guardians) and how hard (easy / medium / hard). If they say "you pick", choose and say which in one line, and don't wait at the checkpoints below. Start the folder:
```
PY <skill>/scripts/new_short.py <folder> --slug tea_party --title "Can you solve the|tea party riddle?" --world wonderland
```
`--world` picks the starter scenes (`wonderland` or `temple`). For another cast, start from `wonderland` and redraw the place and the three characters (casts.md says how).

**1. Invent the riddle (checkpoint 1).** In `riddle/notes.md` write three candidate riddles in one line each (style.md section 6 lists the families that work), pick the best, and write its insight (the one step that cracks it) and its trap (the wrong answer people will give). Then write it as code in `riddle/model.py`: every unknown goes into `worlds()` (where the exit is AND who lies), every sentence of the riddle becomes a check in `rules()`. Then:
```
PY <skill>/scripts/prove.py --show
```
It must say PASS: exactly one answer. A riddle with no answer or two answers gets a changed clue, then prove again. Show the user the riddle in plain words, the answer and the trap; on "you pick" or "go", carry on.

**2. The script → `script.json`.** `new_short.py` wrote the skeleton in the format's shape (style.md section 2): the stakes, the choice, the rule, one line per clue, the question, "Pause now and solve it yourself." with `"pause": 3.6`, the solution in 3-5 steps, the payoff and a wry punchline. 100-170 words. Cut every line into caption chunks by hand with `|` (2-4 words). Write numbers as words in `say`. Then:
```
PY <skill>/scripts/check_script.py
```
Fix every FAIL.

**3. The voice:**
```
PY <skill>/scripts/narrate.py
```
It reads every line with Kokoro `am_liam+am_puck`, keeps the 3.6 s pause beat, times every word with faster-whisper and keeps your `|` chunks. Your own recording works too: `PY <skill>/scripts/import_voice.py --audio take.m4a` (read the lines as written, leave the pause after "Pause now").

**4. The shot plan → `shots.json`, then:**
```
PY <skill>/scripts/plan.py
```
Copy the shape of `examples/sinking_temple/shots.json`: one shot per clue, a board shot on the question, the pause shot with the countdown beats (`"c3": ["25.95s", "blip", 0.7]` ... set them to 0.3 s after the pause line ends, then +1 s, +2 s), one shot per solution step. Each shot starts on a caption chunk number or a spoken word (`"lying#3"` for its third time), with `beats` for what pops in on which word, a `transition` (cut, dip, zoom with a `focus` for a punch-in, slide_left between speakers, iris) and `amb` for the place's sound. The format of everything is at the top of `scripts/plan.py`. Fix every WARN.

**5. The style board (checkpoint 2).** `scenes/scenes.js` starts as the chosen world's scenes. Change `CLAIM`, `LABEL`, `RULE` and `QUESTION` at the top (the clue and board lettering), redraw `room()` for your place and characters, and rename or rewrite the shot functions to match `shots.json` (keep the helpers `room`, `finish`, `speaker`, `board`). Render one frame per shot:
```
PY <skill>/renderer/render.py stills --at 0.85
```
Open `build/stills/sheet.jpg`. Show the user the hook frame, a clue close-up and the board; on "you pick" or "go", carry on.

**6. Every scene, then the render.** Look at both sizes and fix what's wrong before the full render:
```
PY <skill>/renderer/render.py stills --at 0.85
PY <skill>/renderer/render.py stills --size 1008x1152 --at 0.85
PY <skill>/renderer/render.py frames --workers 6
PY <skill>/renderer/render.py frames --size 1008x1152 --out frames_x --workers 6
PY <skill>/scripts/sound.py
PY <skill>/scripts/encode.py
```
- **The board must hold the whole riddle** on both sizes: every clue, the rule and the question readable on a phone. It's the frame people pause on.
- **The 7:8 cut** is drawn again, not cropped. Where a shot needs its own framing, set `window.FIT78 = { S_board: { zoom: 0.66, lift: -64 } }` in scenes.js (a negative lift moves the picture down to make room for lettering at the top).
- **Keep faces, marks and lettering above the caption line** (78 % down) on both sizes.
- **Frames are kept** while scenes.js, the plan and the renderer are unchanged; any change renders again. `encode.py --x-only` re-encodes just the X cut.

**7. Check:**
```
PY <skill>/scripts/check.py
```
It writes `qa/report.md` and `qa/sheet_*.jpg` (a frame every 0.5 s, labelled with its time and caption). Judge every tile, one line each in `qa/tiles.md`. Look for: a clue appearing before its word, lettering under the caption, a countdown that doesn't match the silence, a solution step that contradicts `riddle/proof.md`, anything cut off at the edge, a shot where nothing moves. Fix every FAIL and BAD tile, render again, check again.

**8. Deliver** the two videos, the covers, the riddle with its answer and trap, `riddle/proof.md`, `qa/report.md` and how long the run took. Tell the user to listen once with sound on: you can't hear the mix. A good caption for posting: the question ("can you solve it before the timer hits 0?"); the answer goes in the video, never in the caption.

## Gotchas
- **The proof decides, not your intuition.** Put who-is-honest into `worlds()` as unknowns and let `rules()` check each claim against its speaker; deciding "so Bronze must be lying" by hand is how riddles end up with two answers.
- **The voice reads digits wrong**: write "twenty-four", never "24", in `say`; put digits in `show`.
- **One caption word per spoken word**: `show` must have exactly as many words as `say`.
- **Cue words** are matched without case or punctuation; when a word is said more than once, add `#2`, `#3`. `plan.py` lists the times a word is spoken when a cue is out of order.
- **Lettering after the light:** `finish()` darkens the frame; draw clues after it.
- **The water mirrors the canvas above the waterline:** draw the room, then `P.water()`, then the foreground and the lettering.
- **Never blend busy pictures**: cut on the word, dip through black, punch-in zoom (into a close-up only) or slide. Fades and whips leave double exposures; going from a close-up back to a wide shot is a cut.
- **Windows long paths**: keep `RIDDLE_STUDIO_HOME` short (the default is fine); pip fails past 260 characters.
- **Loudness**: the master is -12 LUFS; the X cut stays at -14 because X normalises.

## How long it takes
**A new riddle Short, end to end: about 3-4 hours, almost all of it Claude's work.** Measured on the example (55.3 s, 18 shots, a 6-core desktop CPU, no GPU):
- **Setup:** 1-5 minutes the first time.
- **The riddle and its proof:** 20-40 minutes.
- **Script, voice and plan:** 20-30 minutes, under 2 minutes of it machine time.
- **Style board and the other scenes:** 1.5-2 hours of Claude's work, with still rounds at about 10 s a sheet.
- **Full render:** about 11 minutes for the 9:16 and 7 for the 7:8 cut (6 Chrome workers).
- **Sound, encode and check:** about 3 minutes.
- **The tile review and fixes:** 20-30 minutes.

## Credits
The format (the stakes from the first frame, clues lettered on their word, a pause beat with a countdown, a step-by-step reveal and a wry last line, in dark painted scenes with light pools) follows the big animated riddle lessons, studied frame by frame from two of their most-watched episodes. Nothing of theirs is copied: every riddle, character, drawing, sound and line here is new. Kokoro-82M (Apache-2.0), faster-whisper (MIT), Nunito and Amatic SC (SIL OFL).
