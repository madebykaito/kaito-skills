# Guide: make ONE stick-figure story Short (flat cartoon people in 3D sets, free tools only)

This folder is a one-video studio. Follow this file top to bottom. You'll make **one** finished vertical Short, 55 to 66 seconds, in a format that pulls tens of millions of views per video on YouTube Shorts right now:
- one true history story (or one "what if"), told fast by a lively male narrator;
- flat 2D cartoon people (big white round heads, small black faces, bean bodies, thin black limbs, hats) standing inside saturated 3D sets;
- a camera that never stops moving, a cut every 1.5 to 2.5 seconds, and 1 to 3 words of white caption at a time.

**Hard rules**
1. **One video.** No series, no "part 2", no channel plan. One video that's as good as the best ones in the format.
2. **Free only.** Blender, Python packages, the Kokoro voice model and a free font. Nothing that needs an account, an API key, a card or a login. If something asks for one, stop and use the free path here.
3. **Original.** The style is free to use; other channels' characters, scripts, names and logos are not. Draw your own cast with `kit/chars.py` and write your own story.
4. **True facts only.** Every fact in the script is checked on the web, with the page written into `story/sources.md`. If a fact can't be backed, cut it.
5. **Never paint over problems.** If a frame looks broken, fix the scene and re-render it. Captions don't hide anything.
6. **Headless only.** Blender always runs with `-b` (no window). Nothing in this kit opens a window or plays a sound.

Times below are from a PC with an RTX 3070 (8 GB). Slower GPUs take longer; any GPU or Apple Silicon works.

---

## 1. Setup (5 to 15 min, once)

1. The kit (`kit/`) and the examples (`examples/`) are already in this folder. Copy the whole folder to a work folder and work there, because the kit writes `kit/env.json` and your `story/` next to itself.
2. Run `python kit/setup.py` (Mac / Linux: `python3`). It finds or installs everything and writes `kit/env.json`:
   - a Python with `kokoro-onnx soundfile numpy pillow faster-whisper imageio-ffmpeg` (it makes its own venv if needed);
   - Blender 4.2 or newer (it downloads the free portable Blender if none is found; on a Mac, install Blender from blender.org first);
   - the Kokoro-82M voice model (Apache-2.0, about 350 MB), the faster-whisper `base.en` model for word times, and the Nunito caption font (OFL).

   Every download has a fallback: no font means a bold system font, no timing model means estimated word times, and no Kokoro means the computer's own voice (which `check.py` then fails, so fix it).
3. Below, `PY` means the `python` path in `kit/env.json` and `BLENDER` means its `blender` path.
4. Smoke test (2 to 4 min): copy `examples/smoke` to `smoke/`, then run
   ```
   PY kit/chars.py smoke
   PY kit/voice.py smoke
   BLENDER -b --factory-startup --python kit/render.py -- smoke --stills auto
   ```
   Open `smoke/cast/lineup.jpg` and the two JPGs in `smoke/stills/`. You should see a baker and a mayor standing on a cobbled street in sunshine, with houses, trees and mountains behind. If you do, the kit works.

## 2. Pick the story (15 min)

Pitch **8** true stories (or what-ifs), then score each 1 to 5 on these five points:
- **A strange act with a reason.** Someone did something that looks crazy ("sawed gaps into a railroad", "put a ball in a dragon's mouth"), or a rule exists that sounds silly ("soldiers break step on bridges"). The reason is the payoff.
- **A turn.** People doubted, laughed, or ignored it, and then something happened that proved the point.
- **It can be shown with flat people and simple 3D sets:** streets, rivers, bridges, rooms, fields, ships, walls, towers. Big physical moments (a crack, a fall, a splash, a crowd) beat abstract ones (money, laws, feelings).
- **The facts are checkable** on Wikipedia or a museum, university or newspaper page.
- **It ends on a punch line** you can say in one sentence.

Pick the top one. Then check every fact you plan to use on the web and write `story/sources.md`: a table of each claim, the page, and what the page says. Anything you can't back goes. Don't make up dialogue that changes the facts; one short invented mocking line ("You're wrecking my railroad!") is fine if it's clearly the gist of what happened.

## 3. Write the script (15 min): `story/script.json`

The shape that works, in this order:
1. **Hook, 0 to 3 s, one sentence.** The strange act or the strange rule, said as plain fact. No "did you know", no question, no "in this video".
2. **"You see,"** and the setup: who, where, what's at stake.
3. **The turn starts:** people doubt or mock it, with one short quoted line (give it its own `"voice"` so a second Kokoro voice reads it).
4. **The middle:** short, time-marked steps that build ("Then...", "Weeks later...", "On the hottest day...").
5. **The payoff, the last 15 to 20 s:** what happened, then the mechanism in one plain sentence.
6. **The ending:** the last line is the punch, and the video stops on it. No call to action, no "follow for more".

Rules:
- **198 to 238 words** in total (55 to 66 s at the format's pace). Count them.
- Short, concrete, visual sentences. Lots of "And", "But", "Then", "So". Spell numbers as they're said ("seventy-four", "1831" is fine as a year).
- Every line should give the scene something to show. If a line can't be drawn, rewrite it.
- No dashes, no semicolons, no brackets. Commas and full stops only (Kokoro reads them as pauses).

```json
{"title": "Why Soldiers Break Step on Bridges", "voice": "am_liam+am_puck", "speed": 1.22, "pause": 0.08,
 "lines": [{"text": "Soldiers are ordered to stop marching in step whenever they cross a bridge, because of one day in 1831."},
           {"text": "Left! Right! Left! Right!", "voice": "bm_george", "speed": 1.15, "who": "sergeant"}]}
```
- `voice` `am_liam+am_puck` (a 50/50 mix) is the narrator: a young, lively male storyteller. Don't change it without a reason.
- Quoted lines get their own voice (`bm_george`, `am_michael`, `am_fenrir`, `bm_lewis`; women: `af_heart`, `bf_emma`) and a `who` naming the character who says it.

## 4. Cast (5 min): `story/cast.json` then `PY kit/chars.py story`

Every person is drawn by the kit as flat PNG parts (head, faces, body, arms, legs). Describe them in `story/cast.json`:
```json
{"chars": {"sergeant": {"outfit": "#2c4a30", "trim": "#d8d8d0", "hat": "shako", "hat_color": "#18181c", "plume": "#2c4a30",
                        "hair": "short", "hair_color": "#4a2f1b", "extras": ["cross_straps", "belt", "epaulettes"], "facial": "mustache"}},
 "groups": {"rifleman": {"count": 12, "seed": 4, "base": {"outfit": "#2c4a30", "hat": "shako", "extras": ["cross_straps", "belt"]},
                         "vary": {"hair_color": ["#3b2a1e", "#a8743c"], "facial": ["none", "mustache", "stubble"]}}},
 "crowd": {"count": 18, "seed": 9}}
```
- **Hats:** none flat_cap bowler top_hat shako crown hard_hat police_cap chef beret helmet tricorn straw_hat headscarf.
- **Hair:** none short side_part spiky curly bun long ponytail. **facial:** none mustache beard stubble. **glasses:** true.
- **extras:** buttons belt cross_straps vest tie bowtie apron lab_coat sash collar badge epaulettes dress stripes.
- **height:** 1.0 is an adult (1.6 m); 0.72 is a child.
- **groups** make `name_01` to `name_NN` with small differences (soldiers, workers). **crowd** makes `crowd_01` to `crowd_NN` in mixed bright clothes.
- Main characters must be told apart by hat and outfit colour at phone size. Give the hero the strongest colour.

Open `story/cast/lineup.jpg` and check everyone reads clearly.

## 5. Voice (2 min): `PY kit/voice.py story`

It writes `story/voice.wav` and `story/timing.json` (the start and end of every word). It speeds the narrator up or down once by itself so the whole thing lands at 200 to 225 words a minute. Read its last line: it must say `engine kokoro` and a length of 55 to 66 s. If it's longer, cut words; never push the speed past 1.35.

## 6. Build the scene (the main work, 45 to 90 min): `story/scene.py`

`story/scene.py` starts with `from studio import *` and builds the whole Short in code with `kit/studio.py`. Read the worked example (section 10) before you write a line: copy its structure.

### 6.1 Sets

- **One set per story beat, far apart** (1000 m), so each shot sees only its own set and no set's mountains reach another: `A, B, C = V(0, 0, 0), V(1000, 0, 0), V(0, 1000, 0)`. The example uses 5 sets for 64 s. Sets come back 2 to 3 times.
- **Every outdoor set is a full place:** ground (`terrain`, or raised banks with `box`), something behind (`house_row`, trees, a wall), props in the foreground (`bench`, `barrel`, `crate`, `cart`, `fence`, `lamp_post`, `sign`), ground detail (`scatter` for grass tufts and flowers), and `mountains` plus `clouds` for the sky. An empty green plane is the fastest way to look cheap.
- **Indoor sets** get a floor, two or three walls, a window, furniture (`table`, `chair`, `shelf`, `candle`) and their own lights (`light("AREA", ...)`), with `look="indoor"` on their shots.
- **The hero object is the most detailed thing in the video.** In the example it's the chain bridge: plinths, columns with gold finials, catenary chains with hangers, link chains to the anchors, and the bolt that breaks. Build it from `box`, `cyl`, `ball`, `tube`, `chain` and friends, and group its moving parts (`group([...], at=pivot)`) so you can animate them.
- Colours: saturated and warm. Materials have a `kind` that adds texture: `M("#8a6440", "planks")`, `"wood"`, `"brick"`, `"stone"`, `"cobble"`, `"grass"`, `"metal"`, `"gold"`, `"water"`, `"glow"` (with `emit=`).

### 6.2 People

- `p = char("name", at, face=1)` puts a cast member on the ground at `at` (feet), always turned to the camera. `face=1` looks right on screen, `-1` left.
- Verbs (times in seconds): `p.walk(t0, t1, to, hz=1.3, phase=None)`, `p.march(t0, t1)` (steps on the spot), `p.move(t0, t1, to, kind="in")` (slides or falls), `p.bounce(t0, t1, amp, hz, axis)`, `p.turn(t, face)`, `p.expr(t, "shocked")`, `p.say(t0, t1)` (mouth flaps on the words), `p.gesture(t0, t1, "point")`, `p.tilt(t0, t1, deg)`, `p.gag(t0, t1, "steam")`, `p.hide(t)`, `p.show(t)`.
- **Expressions:** neutral happy grin smug angry shocked worried sad laugh sleep determined whistle dizzy. **Gestures:** point raise wave shrug hips hold scratch fist facepalm reach salute cover. **Gags:** steam sweat question exclaim zzz stars sparkle heart notes cross.
- A walk covers about 1.2 m a second. People marching together get `phase=0.0` so they step as one; a crowd gets random `hz` and `phase`.
- **Every face changes on its key word.** Shock on the crack, a grin on the joke, anger on the mocking line. Static faces read as cheap.
- The same cast member can appear in two sets: call `char()` twice.

### 6.3 Timing: tie everything to the words

- `T.at("word")` is when a word starts, `T.end("word")` when it ends, `T.line(i)` the start and end of line i, `T.dur` the video length.
- **A word said more than once needs `after=`** (the first time it's said after that many seconds): `T.at("Every", after=37)`. The kit stops with an error rather than guess, because a wrong guess silently puts a shot 10 seconds early.
- Every line gets at least one event that lands on its key word: a face change, a gesture, a prop moving, a splash.
- Prop helpers: `key_move(ob, t0, t1, to=..., rot=(x, y, z), kind="in")`, `pop_in(ob, t)`, `show_at(ob, t_on, t_off)`, `wobble(...)`, `prop_bounce(ob, t0, t1, amp, hz, axis)` (give people standing on it the same numbers in `p.bounce`), `splash(at, t, size)`.

### 6.4 Camera: a cut every 1.5 to 2.5 s, always moving

- `shot(t0, t1, target, yaw=(a, b), pitch=(a, b), dist=(a, b), lens=(a, b), target_b=None, look="day", fstop=4, shake=0)`. Every value is a start and end pair, so every shot moves. `yaw` 0 puts the camera south of the target looking north, 90 east, 180 north. `target_b` makes the camera track something that walks.
- Cut on the words: `shot(T.at("crack"), T.at("An"), ...)`. Shots must cover 0 to `T.dur` with no gaps (the render warns about gaps).
- Mix the moves the format uses: a fast push-in on the hook, low tracking shots beside walking people, slow orbits round the hero object, high wides for crowds, close-ups at `fstop=2.0` for faces and small objects.
- `lens` 22 to 26 for wides and walking shots, 28 to 38 for close-ups. `pitch` 2 to 8 is the low, dramatic angle the format loves.
- `look`: day, golden, dusk, night, overcast, indoor. Night shots need practical lights (`lamp_post(..., lit=True)`, glow bulbs, a `light("POINT", ...)`).

### 6.5 Look rules (each one cost a fix in our test runs)

- **Check where the camera is.** A camera inside a wall, a booth or a hill shows one flat colour. Look at the stills; if one is a single colour, move the camera or the prop.
- **Keep people out of props.** Feet go on the floor: on a deck, a road or a bank, give `at` the floor's height.
- **People 1 to 4 m from the camera for faces, 5 to 15 m for groups, 20 to 40 m for wides.** A face smaller than a caption letter doesn't read.
- **Never leave the sky empty:** `mountains()` and `clouds()` in every outdoor set.
- **The first frame already moves:** the hook shot starts mid-action (people already walking, the camera already pushing in).

## 7. Look at stills before rendering anything long (loop until right)

```
BLENDER -b --factory-startup --python kit/render.py -- story --stills auto
```
It renders one half-size still from the middle of every shot into `story/stills/` (about 5 to 10 min for 30 shots, most of it building the scene). Open every one and ask:
- Is the subject the line is about clearly in frame and in focus?
- Is anything inside anything else (a camera in a wall, a person in a prop)?
- Does each set look like a full place, with something behind and something in front?
- Do the faces show the right expression for the line?

Fix the scene and run it again. Use `--stills 12.5,30.2` for exact moments, and check a still just after each cut and in the middle of any fast move: the auto stills only show the middle of each shot. Don't render the full video until every still is right.

## 8. Render, finish, check (40 to 70 min, mostly unattended)

1. `BLENDER -b --factory-startup --python kit/render.py -- story` renders every frame to `story/frames/` (about 1 to 1.5 s a frame on an RTX 3070, so 30 to 50 min for 64 s). It's resume-safe: run it again after a crash and it skips the frames already done. Use `--frames 1-300` to render a part. Because done frames are skipped, **delete the old JPGs in `story/frames/` for a range before you re-render it**, or nothing changes. Look at a few rendered frames around the cuts while it runs: mid-shot stills miss fast pans and people walking through the frame.
2. `PY kit/finish.py story` adds the captions (1 to 3 words, on the spoken word, 70% down the frame) and the voice, and writes `story/final.mp4` (H.264, 1080x1920, 30 fps, -14 LUFS).
   - **Music (optional):** put your own free music file in `story/` as `music.mp3` (for example from the YouTube Audio Library or Pixabay Music) and run finish again. It sits about 18 dB under the voice and fades at the end. Nothing is generated in code.
3. `PY kit/check.py story` checks size, length, voice engine, pace, loudness, cuts, frozen frames, black frames, flashes and captions. Every FAIL line names its fix. Open `story/check/sheet.jpg`, `hook.jpg` and `ending.jpg`.

## 9. Before you call it done: the rater

1. `PY rater/rate_prep.py story/final.mp4` writes a folder of frames, sheets and numbers.
2. Ask a fresh Claude (a new chat, or a subagent that hasn't seen your work) to rate that folder with `rater/RATER_PROMPT.md`. Don't tell it who made the video.
3. **GOOD** means every row is 7 or more and the total is 60 or more out of 80. If it says WEAK, do its top fix (in `scene.py`, never by painting over), delete those frames from `story/frames/`, re-render them (`--frames a-b`), finish, check and rate again. Up to 3 rounds.

## 10. The worked example: "Why Soldiers Break Step on Bridges"

The files in `examples/bridge/` make the example video: copy the folder to `story/` and run sections 4 to 8 on it. Read `scene.py` before you write your own: it shows sets far apart, a hero object with moving parts, people tied to words, a deck and the people on it bouncing together, a collapse with splashes, a night set with lights, and 33 shots that cut on the words.
