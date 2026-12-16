---
name: map-story-explainer
description: Make a short (35 to 45 second) animated paper-map explainer video about a true story, the kind with an engraved map on old paper, a yellow highlighted country, a torn caption card that types along with the voice, ransom-note numbers, yellow tags, marker notes and paper sticker icons. Use when the user says "make a map story about <topic>", "map explainer", "paper map video", or asks for 3 story ideas with a map, a number and a twist. Everything is drawn in code and rendered in headless Chrome; the voice is free (Kokoro) or ElevenLabs if the user has a key.
---

# Map story explainer

You make one finished MP4 (1920x1080, 30 fps, with sound) from a true story. Optional: a 1080x1920 cut for phones.

In the commands below, `scripts/...` means the `scripts` folder next to this file: run them by their full path
(for example `python ~/.claude/skills/map-story-explainer/scripts/plan.py louisiana`) from the user's own folder.
`<story>` is the story's folder in the user's folder, for example `louisiana`. Everything the video needs ends up
in that folder; the skill folder itself is never changed.

Read `reference/look.md` before you plan the beats, and `reference/story_format.md` when you write `story.json`.
`examples/berlin_wall/` is a finished example: copy its patterns.

## 0. Setup (first time only)

```
python scripts/setup.py
```

It changes nothing; it says what works and saves the settings in `~/.cache/map-story/env.json`
(set the `MAP_STORY_HOME` folder to keep them somewhere else). If it says NOT READY:

- `python scripts/setup.py --install` installs the Python packages (numpy, Pillow, websockets, imageio-ffmpeg,
  soundfile, faster-whisper, kokoro-onnx) into the Python you ran it with.
- `python scripts/setup.py --get-kokoro` downloads the free Kokoro voice once (about 340 MB). No account or key.
- Already have the files? `--kokoro-dir DIR` (a folder with `kokoro-v1.0.onnx` and `voices-v1.0.bin`) and
  `--whisper DIR` (a faster-whisper model folder, or a name like `base.en`) point setup at them instead.
- Use the same Python for every script afterwards (the one setup reported as READY).

If the user can't download anything, use `--engine silent` in step 4 (a video with no voice, timed at speaking pace)
and tell them so.

## 1. Pick the story

If the user gave a topic, use it. If they asked for ideas, pitch 3, each in two lines:
a true story with a place to show on a map, one big number or price, and a twist at the end.
Good shapes: "X bought Y for Z", "a border drawn by mistake", "the smallest war", "the island that changed hands".
Skip stories you can't check in two good sources.

## 2. Check the facts first

```
python scripts/new_story.py <story> --title "The Louisiana Purchase"
```

Fill `<story>/sources.md` before you write the script: every number, date and name, each with at least two good
sources (encyclopedia, government, museum, university, major newspaper) and their links.
If a claim can't be checked twice, drop it or soften it ("about", "nearly", no number). Never round a fact up.

## 3. Write the script

- 35 to 45 seconds when read: about 80 to 95 words, 9 to 12 lines. (The free Kokoro voice with 0.75 s pauses
  reads 93 words in about 45 s.) voice.py prints the length: if it's over 45 s, cut words, then run it again.
- One line = one beat = one sentence a person would say out loud. Short words. No lists, no "not X but Y".
- Numbers written plainly: "155 kilometres", "1989", "about 20,000 people". Use the number your sources agree on;
  if they disagree, use the safer wording ("under", "about") and note the dispute in sources.md.
- Line 1 sets place, year and action. The last line is the twist, under 8 words.
- Put the lines in `story.json` as `"lines": [{"id": "L1", "text": "..."}]`.

## 4. Voice and word timings

Pick one (the choice is the user's; free comes first):

```
python scripts/voice.py <story> --engine kokoro --voice bm_george --line-gap 0.75     free, local
python scripts/voice.py <story> --engine elevenlabs --voice <voice id> --line-gap 0.75  needs ELEVENLABS_API_KEY set
python scripts/voice.py <story> --engine file --file take.wav --line-gap 0.75         a recording you already have
python scripts/voice.py <story> --engine silent                                        no voice, timing only
```

It writes `build/voice.wav` and `build/words.json` and prints each line's start and end. Check that every line has
sensible times (a line at 0.00 to 0.05 means it wasn't heard: fix the text or the take). `words.json` holds the
times everything is cued to. (`build/heard.txt` is only what the timing model heard in the raw take, before the
pauses were evened out, so its times run earlier: don't cue from it.)

## 5. Plan the beats

Write `"beats"` in `story.json` (see `reference/story_format.md`). Each beat: the line it belongs to, a caption,
maybe a new camera, and usually 3 to 6 items (fill, line, ransom, tag, note, callout, icon, clipping, circle, route,
marker, compass, measure, bar, pulse, flow, strike, landmark, night); an opening beat with fills and labels may have more.
Cue items to spoken words: `"t": "L3:155"` starts when "155" is said.

Two rules make the video feel alive (story_format.md, "Movement"):
- every beat has 3 or more things to look at, and at least one of them DRAWS ON or GROWS while its words are said
  (a line, route, measure, bar, pulse, flow, strike, circle or callout). Nothing sits still for more than 1.5 s.
- a flat colour block never covers more than about a third of the frame. When a fill gets big on a close shot,
  give it `"hatch": 2`, or leave the place as engraved land and spend the yellow on the beat's subject (a border
  strip, a route, a bar).

```
python scripts/plan.py <story>
```

Fix every WARN line. Run it again after every edit to story.json.

The base map has countries, coasts, borders, seas and a grid, but no rivers, lakes or old borders: draw those as
your own `line` or `poly` shapes (story_format.md, "shapes") and note where the points come from in sources.md.

Close shots of a city or a small place have little coast to draw, so give them their own line work (see
`examples/berlin_wall/story.json`, beats L3 to L8): a `wall` or `border` line on the real edge, `crossing` or `pin`
markers on real places, district names as `"kind": "district"` labels, and a `callout` with a pen line pointing at
the thing being named. Only draw what a source places; never invent a river or a road to fill space.

## 6. Look at stills before rendering the video

```
python scripts/render.py <story> views      where each shot is; set label "km" near these numbers
python scripts/render.py <story> beats      one still per beat, 1.3 s in -> build/beats_sheet.jpg
python scripts/render.py <story> beats --at 2.5    the same, later in each beat (after the ransom has built)
python scripts/render.py <story> stills --times 3.5,7.9,12.2    any moments you want
```

Each run replaces the last sheet of the same kind, so look at it before the next run. A beat's ransom may not be
built 1.3 s in: check its last moment too (`--at` or `stills`). Open the sheets and check every beat against this list:
- the yellow subject is clear, one yellow thing at a time
- no text cut off at the frame edge; nothing on top of a caption card or another item
- caption lines are 14 characters or fewer and the card shows 2 lines at most
- the ransom number is the number being said; tags point at the right place
- labels belong to this zoom (no labels from another shot showing through)
- at most 3 stickers and 1 ransom on screen at once; use `"clear": true` on a beat that gets crowded
- when the camera flies to a new shot, the map is never bare for more than half a second: keep the last beat's
  tag, bar or sticker on through the move (an `end` cue on a word of the next line) and start the new shot with a
  tag, sticker, bar or a line that draws on (a fill alone does not count). Check a still 0.6 s after each new shot
  starts.

Then run the bland test on the same stills (it reads build/beats and build/stills):

```
python scripts/check.py <story> --stills
```

It marks a still FLAT when one flat colour covers more than 35% of it, and BARE when under 12% of it has lines.
A still taken in the middle of a camera move may read BARE; that is fine when the move is under a second (the video
test allows it). For BARE on a wide shot of mostly land, frame it with more sea or lay a grey `pending` fill over a
big land area; the style switches for land and sea lines do not help on wide shots.
plan.py also warns `EMPTY` for any half second with nothing on screen but the map and the caption card (most often
while the camera moves): keep the last beat's items on through the move with an `end` cue, and start the new
shot with something that draws on.
Fix and repeat until every still passes. The look rules are in `reference/look.md`.

## 7. Render, sound, encode, check

```
python scripts/render.py <story> frames
python scripts/sound.py <story>              voice + effects + music, mastered to about -14 LUFS
python scripts/encode.py <story>             -> <story>/out/<slug>_16x9.mp4 (slug from story.json)
python scripts/check.py <story>              -> contact sheet (one frame every 2 s), loudness and the bland test
```

The bland test on the video prints FLAT (a flat colour over 35% of the frame for a second or more), BARE (under
12% lines for a second or more), STILL (nothing moves for over 1.5 s) and EMPTY (half a second or more of map and
caption card only), each with its times. Fix every one. Map hatch counts as lines and a camera move counts as
motion, so look at the stills of every camera move yourself too.

Sound: effects are sound files in `<story>/sounds/` (names listed in `sounds/README.md`), and music is
`<story>/music.mp3`. Nothing is made in code. With a key, `sound.py --make-sfx --make-music` makes them with
ElevenLabs. Without them, the video still has the voice: run `sound.py <story> --no-music --no-sfx`.

Open the contact sheet and look at every frame. Tell the user honestly what you could not check (you can't hear
the mix: say so). The video is about 80 MB for 45 s at 1920x1080; `build/frames` (about 1 GB) can be deleted after
encoding.

## 8. Optional: the phone version (1080x1920)

Add `"camera_v"` to beats that need a different framing and `"screen_v"` to items placed on the screen, then:

```
python scripts/plan.py <story> --vertical
python scripts/render.py <story> beats --vertical
python scripts/render.py <story> frames --vertical
python scripts/encode.py <story> --vertical
```

## Rules

- Everything on screen is drawn by the code in `renderer/`. No AI images, no photos, no copyrighted pictures.
- Never put a real person's face on screen; the `bust` icon is a generic figure and the `spokesman` print shows a
  man from behind.
- Facts first: no line goes in the script before it is in sources.md. That goes for every number on screen too:
  a bar's labels, a counter's end, a measure's tag. A number you measured yourself on the map is said with "about"
  or "over", and sources.md says how you measured it.
- Headless only: rendering never opens a window and never plays sound.
