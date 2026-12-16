---
name: dark-story-reels
description: Make a 60-80 second vertical "dark story" reel - a narrator tells a short, strange, fictional story about one man and one obsession or experiment that gets worse and worse, over fast-cut greyscale sketch drawings (a new picture every second, one accent colour), word-by-word captions in the middle and a quiet dark sound bed - rendered to a 1080x1920 master and a 7:8 X cut under 10 MB. Claude writes the story, draws every frame itself as SVG sketches (or writes image prompts for any image tool), voices it with a free local voice and builds the video on the CPU. Use when the user asks for a dark story reel, a creepy story video, a "He did X" story short, a horror animatic, or types /dark-story-reels.
---

# Dark Story Reels

You make a 60-80 s vertical video in one format: a calm narrator tells a dark, strange, made-up story about one person whose obsession, experiment or plan gets worse and worse, over greyscale sketch drawings that change almost every second, with 1-3 word captions in the middle of the screen. No intro, no outro: the first word starts at 0.0 s and the video ends half a second after the punchline.

Everything runs on this computer with free tools. The person needs a Claude subscription and nothing else.

The worked example is `examples/smile/`: "He Practiced Smiling In The Mirror Every Morning 🪞" (213 words, 34 drawings, 62.7 s). Read its `story.json` and `scenes.js` before you write a new one.

## What comes out

In the story folder (`<story>/out/`):
- `<slug>_9x16.mp4`: 1080x1920, 30 fps, -14 LUFS, for Reels, Shorts and TikTok;
- `<slug>_x_7x8.mp4`: 1008x1152 for X, under 10 MB, the captions inside the frame;
- contact sheets of both cuts and of the drawings, and the focus check;
- the post caption is the title only (with its emoji).

## First time on a computer

```bash
python <skill>/scripts/setup.py
```
It installs the free tools into `~/.cache/dark-story-reels` (about 900 MB, a few minutes) and prints the line `PY=...`. Use that Python for every command below. Run `setup.py --check` if something looks missing. Python 3.10+ must be installed (python.org).

## The steps

Work in a new folder for each video. `S` below is that folder, `PY` the Python from setup, `DS` = `PY <skill>/scripts/dark_story.py`.

1. **The story.** `DS new S --title "He ..."` makes `story.json` and `scenes.js`. Write the story by the rules below into `story.json` (`lines`, one sentence each). Run `DS check_script S` and fix every FAIL. Show the person the title, the script, the word count and the length, and wait for "go" or notes.
2. **Characters and shots.** Write the character sheet (`characters`) and the shot list: the `|` marks in each line and one shot per part, each with a `draw` sentence (shot size, who, what they do, the face). Decide the accent colour and which shots get it.
3. **The drawings.** Route (a) by default: you draw every shot in `scenes.js`, then `DS draw S`. Route (b) if the person asks for AI images: `DS prompts S`, they make the pictures and save them in `S/drawings/`. Look at `out/sheet_<slug>_drawings.jpg` tile by tile and fix what's wrong.
4. **Focus.** Set `"focus": [[x, y], [x2, y2]]` on every shot (0-1 from the top left; the first point is where the close-ups go, the second where the mid shots go). For route (a) you know where you drew the faces: the head's eye line is at `y`, its mouth at `y + 150 * s`. Run `DS prep S` + `DS focus S` and look at `out/focus_check.jpg`.
5. **Build.** `DS build S` (voice, cut plan, music, render, encode, sheets, check: 5-7 minutes for 60 s on a normal laptop). Every step also runs on its own.
6. **Check** with the QA list at the end. Look at `out/sheet_<slug>_9x16.jpg` and `out/sheet_<slug>_x_7x8.jpg` tile by tile. Fix and rebuild only the steps after the fix.
7. **Deliver** both videos, the contact sheet and the title.

## Story rules

- **Original and fictional.** No real people, no real names, never presented as news or a true crime case. Don't retell another creator's story; take the shape, never the content.
- **Subject:** one man (sometimes a woman) and one strange obsession, experiment or plan with an everyday object at its centre: a mirror, soap, an egg, a phone, a doll, a plant, a voicemail.
- **Sentence 1 is the shocking act itself.** No setup and no "this is the story of". The shape: "He [did something strange or disturbing] to [goal]." Example: "He practiced smiling in the bathroom mirror every morning to look friendlier at work."
- **Structure:**
  - 0-3 s: the act (sentence 1).
  - 3-15 s: what happened right after, and why it got worse.
  - 15-55 s: 4-6 escalation steps, each stranger than the last. Threes work ("one second... two full seconds... five").
  - The last 5-10 s: the twist, and a last sentence that lands like a punchline.
- **Sentences:** plain past tense, mostly 6-15 words. "He would..." for habits. Specific numbers (sixty seconds, three weeks, forty days, six days later). Write numbers as words: the voice reads digits badly.
- **Dialogue:** 1-3 very short quoted lines in the character's voice ("I'm done playing," he whispered. / "Switch places."). The voice step reads them in a second voice. Keep each quote 2-6 words: one word alone is easy to mishear.
- **Ending:** a grim or ironic twist in the last sentence. No moral, no lesson, no question to the viewer, no "follow for part 2".
- **Length:** 210-260 words. The narration runs at about 200 words a minute, so 63-78 s.
- **Platform-safe:** violence and gore are implied, never described. No sexual content, no harm to children, no self-harm methods.
- **Never use** "Little did he know", "But that's not all", "What happened next will shock you", rhetorical questions or long dashes.

## Title rules

- "He [past-tense verb] [strange thing]" in Title Case, 4-8 words, then ONE emoji that shows the key object: "He Practiced Smiling In The Mirror Every Morning 🪞".
- It hints at the strange act, never the ending.
- The post caption is the title only.

## The look

- **Greyscale** sketches: loose black ink lines with visible construction strokes, flat greys in 3-4 tones, simple cel shading, no gradients, no texture.
- **Faces** carry the story: slightly ugly and exaggerated, bulging eyes with small pupils, heavy eye bags, sweat drops, clenched teeth, hatch-line blush marks.
- **One accent colour** at most, for one story element, used sparingly (the example: the reflection's pupils glow red in 5 of 34 shots). Name it in `accent` and write it into the `draw` sentence of each shot that has it; `prep` keeps that hue (`accent_hue`, 0 = red, 120 = green) and turns everything else grey.
- **Grey goo drips** hang from the top edge on about 60 % of the cuts. They're added in the edit, never drawn.
- **Avoid** colour, realistic or 3D rendering, glossy anime, text inside the pictures, gore.

### Characters

Write a character sheet first, in `characters`: age, face shape, hair, beard, clothes and one distinctive feature (the example's man has a mole on his left cheek and hair parted on the left, so his mirror double has both on the right). Every shot's prompt gets the full description of every character its `draw` sentence names. In route (a) a character is a fixed set of `K.head` options reused in every scene (`man()` in the example).

### Shot list

- One drawing for every 3-6 spoken words, always showing what the narrator is saying at that moment. 25-45 drawings for one video.
- Each drawing becomes 2-3 cuts in the edit (a wide push-in, a tighter reframe on a face or object, or a short pan), so there's a cut every 0.7-1 s: about 70-90 cuts a minute.
- The mix: about 40 % face close-ups (pure emotion), 25 % hands and objects in macro, 20 % medium shots of an action, 15 % wide or establishing shots. Use tilted angles, top-down shots and extreme close-ups of one eye.
- Every story beat gets an emotion close-up: shock, fear, rage, a creepy smile.

## Route (a): Claude draws the frames (default, free)

`scenes.js` defines one function per shot, `SCENES = { d01: () => K.scene(...), ... }`. Each returns the SVG of one 1024 x 1536 drawing (2:3 portrait; the edit crops 9:16 and 7:8 frames out of it, so keep faces away from the very edges). `DS draw S` renders them at 2x in a headless browser (about 0.6 s a drawing) into `S/drawings/<id>.png` and makes the sheet. Drawings whose code didn't change are kept; `DS draw S --only d07,d12` redraws some.

The kit (`kit/sketch.js`, the object `K`):

| Call | Draws |
|---|---|
| `K.scene(a, b, ...)` | one drawing: joins the parts and adds the ink filters. Always the outer call. |
| `K.wall({fill, tiles, line})` | a flat background, optionally tiled (`tiles: 150` = tile size). |
| `K.person({x, y, s, ...head options, shirt, jacket, tie, cardigan, bodyRot})` | shoulders + head, placed by the eye line (x, y). `s: 1` is a head about 300 px wide. |
| `K.head({x, y, s, expr, look, flip, rot, hair, shape, mole, stache, sweat, tears, glow, wrinkles, blush, pupScale, skin})` | a head alone. `expr`: neutral, tired, scared, terror, angry, grin, creepy, whisper, happy, sad_smile. `look: [dx, dy]` moves the pupils (-1..1). `flip: 1` mirrors it (reflections, doubles): the hair part and mole swap sides. `hair`: part, bald, bob. `shape`: long, round, soft. `glow: true` = accent-coloured glowing pupils. `sweat: 0-4` drops. |
| `K.backHead({x, y, s})` | the back of a head and shoulders, for over-the-shoulder shots. |
| `K.hand({x, y, s, rot, flip})` | an open hand, palm to the viewer. |
| `K.mirror({x, y, w, h, frame, glass, inner})` | a framed mirror; `inner` is drawn clipped to the glass (put the reflection there). |
| `K.towel({x, y, w, h, bumps})`, `K.tape(x1, y1, x2, y2, {w})`, `K.watch({x, y, r, hour, min, sec, strap})`, `K.sink`, `K.desk`, `K.monitor`, `K.bed`, `K.blanket`, `K.pile` | props. |
| `K.motion(x, y, len, angle, n, gap, colour)` | speed lines. |
| `K.night(inner, k)` | darkens everything inside (night scenes). |
| `K.shape(d, {fill, w})`, `K.curve(points, {fill, w}, closed)`, `K.ell`, `K.rect`, `K.poly`, `K.line`, `K.hatch`, `K.drop`, `K.shaded(d, fill, dx, dy)` | the primitives, for anything the kit doesn't have: every shape gets the wobbly ink line and a construction stroke. `K.shaded` adds flat cel shading. |
| `K.C` | the palette: ink, dark, bg, mid, cloth, light, shade, skin, pale, white, accent. |

How to draw well with it:
- Faces first: most shots are a `K.person` or `K.head` close-up with the right `expr`, `look` and sweat. Change the expression every shot; a face that doesn't change reads as a still.
- Extreme close-ups are just a big `s`: one eye fills the frame at `s: 5.4` with the head shifted so the eye sits in the middle (`x: 512 - 74 * s`).
- Doubles and reflections: the same head with `flip: 1` inside `K.mirror({inner})`; put the real person as `K.backHead` in the foreground.
- Build the props the story needs out of the primitives, as small helpers at the top of `scenes.js`.
- Render, look at the sheet, fix, render again. Three rounds are normal.

## Route (b): the person's own image tool

`DS prompts S` writes `out/prompts.md`: the style block, the character sheet, and one full prompt per drawing (the style block word for word + every character's description + the shot), with the words spoken over it. The person makes each picture in any image tool they already have (portrait 9:16 or 2:3), giving the tool their first good picture of each character as a reference image when it takes one, and saves them as `S/drawings/d01.png` (jpg and webp work too). Running `prompts` again lists what's still missing.

Then check every picture for garbled text, broken hands, colour where there shouldn't be any, and a face that changed. Ask the person to redo those. Set `focus` by looking at `out/focus_check.jpg` (the automatic points follow dense lines, so they often land on hair or hands).

## The voice

- `voice.narrator`: a Kokoro voice or a blend. Default `am_liam+am_puck`, a relaxed male storyteller. For a lower, older narrator try `bm_george` or `am_onyx+am_liam`.
- `voice.quote`: the second voice for quoted lines, slightly different (default `am_puck:0.7+am_liam:0.3`), and `quote_speed`.
- `target_wpm` (200): the voice step reads the script, measures the pace and reads it again faster or slower until it's within 3 %. `gap` is the pause between lines (0.14 s), `max_pause` the longest pause kept inside a line (0.3 s).
- After `voice`, the step prints how many words faster-whisper heard back. If a word is missing, read `build/timing.json` around it: a mumbled word usually means a quote that's too short or an odd spelling. Change the wording and run `voice` again.
- The take is reused until the lines or voice settings change (`DS voice S --redo` forces a new one).

## Music and sound

`music` writes a quiet dark bed in code: a drone, a slow minor pad, a heartbeat pulse that starts at the middle line and speeds up. It sits about 19 dB under the voice (`under_db`).
- `hits`: 1-based line numbers that get a low boom on their first word. Use 3-4 of them: the first turn, the scare, the twist and the final sentence.
- `sfx`: sounds on words, `[{"word": "taps,", "type": "taps"}]`, written exactly as the word appears in the script, punctuation included. Types: `taps` (three knocks on glass), `scrape`, `whoosh`, `thud`.
- The mix is mastered to -14 LUFS with the true peak under -1 dBTP.

## Edit specs (what `plan`, `render` and `encode` do)

- 1080x1920 at 30 fps, plus a 1008x1152 X cut drawn from the same drawings (not a crop of the 9:16 video).
- The first word starts at 0.05 s. The last picture holds 0.5 s after the last word (`tail`). No title card, no end card.
- Each drawing gets 1-4 cuts of about 0.75 s (`cut_seconds`), cut where a caption changes. Mid and wide crops always keep the main face in frame. Override a shot with `"pattern": ["close", "wide"]` (one of wide / mid / close per cut).
- **Captions:** 1-3 words at a time, timed to every word, white with a soft black drop shadow and no outline, centred at 58 % of the height, about 92 px at 1080 wide. `caption_font`: `"sans"` (Open Sans Bold) or `"serif"` (EB Garamond SemiBold); pick one per video. Quoted lines keep their quote marks.

## QA checklist

`DS check S` prints the numbers. Then look:
- [ ] 60-80 s; words per minute 190-215; whisper matched all but 1-2 words.
- [ ] 63-93 cuts a minute; no cut under 0.4 s; at most one hold over 1.6 s (the ending).
- [ ] -14 LUFS ±1 and true peak under -1 dBTP on both files; the X cut is under 10 MB.
- [ ] Contact sheets: every tile shows what its caption says; faces are in frame on both cuts; no caption covers the key detail of the final shot.
- [ ] The accent colour appears only in the planned shots; everything else is grey.
- [ ] No text, letters or watermarks inside the drawings; hands and faces aren't broken (route b).
- [ ] The first sentence is the act; the last is the twist; nothing after it.
- [ ] Characters look the same in every shot (hair, the distinctive feature, clothes).
- [ ] Listen once at the end: the quotes are understandable, the effects land on their words, the music never covers the voice.

## Troubleshooting

- **No browser:** setup installs Playwright's free Chromium when there's no Chrome or Edge; run `setup.py` again.
- **A scene throws an error:** `draw` prints the scene id and the JavaScript error; fix that function.
- **A straight line vanished in a drawing:** keep shapes inside `K.scene(...)`, which adds the ink filters with a fixed region.
- **The voice is too slow or fast:** change `target_wpm` or `voice.speed`; `voice` re-reads it for free.
- **Windows paths:** if `DARK_STORY_HOME` is long, setup asks for a short one (the voice package has deep folders).
- **Setup fails with CERTIFICATE_VERIFY_FAILED** (python.org Python on a Mac): run `Install Certificates.command` from the Python folder in Applications, or set `SSL_CERT_FILE=/etc/ssl/cert.pem`, then run `setup.py` again.
