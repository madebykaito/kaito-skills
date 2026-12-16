---
name: doodle-love-story
description: Make one 24 to 30 second vertical episode (1080x1920, 30 fps) of a doodle office-romance series, the kind with a black frame around a wide picture strip, a numbered two-colour series card top left, a handle bottom right, thick-outline doodle characters, round speech bubbles and hard cuts. A shy coworker, a deadpan crush, a pushy rival who gets a slapstick turn-down, one small sweet exchange, and a faint or a blush at the end. Use when the user says "make a doodle love story", "doodle office romance episode", "make episode N of my doodle series", or asks for episode ideas. Everything is drawn in code in headless Chrome or Edge; no AI images, no footage, no account needed.
---

# Doodle love story

You make one finished MP4: `<story>/out/<slug>.mp4`, 1080x1920, 30 fps, H.264, about 24 to 30 seconds.

In the commands below, `scripts/...` means the `scripts` folder next to this file. Run them by their full path
(for example `python ~/.claude/skills/doodle-love-story/scripts/plan.py ep12`) from the user's own folder.
`<story>` is the episode's folder in the user's folder, for example `ep12`. Everything the video needs ends up in
that folder; the skill folder itself is never changed.

Read `reference/look.md` before you plan the shots and `reference/story_format.md` when you write `story.json`.
`examples/wrens-copier/story.json` is a finished 27.8 s episode: copy its patterns (it is the best starting point).

## 0. Setup (first time only)

```
python scripts/setup.py
```

It installs nothing by itself; it says what works and writes one settings file, `~/.cache/doodle-love-story/env.json`
(set `DOODLE_STORY_HOME` to a folder to keep it there instead). If it says
NOT READY, run `python scripts/setup.py --install` (numpy, Pillow, websockets, imageio-ffmpeg, which brings ffmpeg)
and make sure Google Chrome or Microsoft Edge is installed. Use the same Python for every script afterwards.

## 1. Pick the episode

If the user gave a premise, use it. If they asked for ideas, pitch 3, two lines each: the place (copy room, break
room, lobby, elevator, the street after work), the crush's task there, the rival's pushy line and how he gets turned
down (a cartoon hit, never blood), the shy one's small ask, her soft reply and the payoff.

Keep it in the format's tone: adults at work, light and sweet. A blush, a smile, a drawn heart, a "see you" is the
most romantic it gets: no kiss, nothing physical beyond a hand on a shoulder. No money angle, no brands or logos,
no real people, no drinking, no kids. Bubbles are 1 to 4 lowercase words.

## 2. Plan the shots

Write the beat list first (10 to 20 lines in chat), on the spine from `reference/look.md`:

1. wide: the room, the crush at work, coworkers with heart eyes (0 to 3 s)
2. the rival's pushy line in a close-up, then her stare, then the slapstick turn-down (by about 8 s)
3. the shy one arrives, his small ask in a medium shot, her close stare, he gives up and turns to go
4. she stops him: a two-shot with two bubbles, she hands something over, an insert of the small sweet detail
5. "hey" as he leaves, she softens (blush, tiny smile), his heart eyes
6. the payoff in the last 3 to 5 s: he faints flat on his back, she giggles; hold the end 2 to 3 s

16 to 20 shots, most 1 to 2 s long, one longer two-shot (about 3 s). Hard cuts only.
Show the beat list to the user. Say "go" or give notes.

## 3. Write story.json

```
python scripts/new_story.py <story> --title "12 - wren's copier" --number 12
```

Then write the shots into `<story>/story.json` (`reference/story_format.md` has every key). Start from
`examples/wrens-copier/story.json`. Set `series` (number, two words, colour of the second word). Ask the user
which handle to show bottom right (their own @name) and put it in `handle`; never ship the example's `@yourhandle`.

```
python scripts/plan.py <story>
```

It prints every shot with its start time and bubbles, then `ERROR` (the renderer can't draw it: fix it) and `WARN`
(it breaks the format: fix it unless you have a reason). Run it again after every edit.

## 4. Stills before the full render

```
python scripts/render.py <story> shots
python scripts/render.py <story> stills --times 6.0,6.2,24.4
```

`shots` draws one still per shot (at 60% of the shot) into `build/shots_sheet.jpg`; `stills` draws exact moments
(use it on every action: the hit, the throw, the faint). Open the sheets and check each frame:

- every face reads; nobody is cut in half by the frame edge in a wide; the hit shows who does what to whom
- bubbles: not over a face, not over the series card, tail toward the speaker, the second bubble may overlap the
  first one's edge but never its words (if it does: a `two` shot with `dy`, a hand camera, or `pos` on a bubble)
- medium and close shots sit on a plain wall (the set's props drop out by themselves; `keep_props` keeps them)
- the wide shots: people about half the strip tall, a sign or a counter that says where we are

Show the shots sheet to the user. Fix `story.json` until it is right, then go on.

## 5. Render

```
python scripts/render.py <story> frames
```

About 20 to 60 seconds for a 28 s episode on a normal computer (4 to 6 headless browser tabs; `--workers N` to
change). A few frames can be redrawn with `--only 300-360`.

## 6. Sound (optional; the kit makes no sound itself)

The format has a light, cute music bed, a cartoon effect on every action and a few small wordless voice noises
(a gasp, a giggle); no narration. Put files the user brings into the story folder:

- `<story>/music.mp3`: the music bed (trimmed and faded to length, looped if short)
- `<story>/sounds/pop.mp3, whoosh.mp3, thud.mp3, bonk.mp3, paper.mp3, sparkle.mp3, boing.mp3`: the automatic cues
  (every bubble pops, fly/throw whoosh, fall thuds, a burst bonks); any other name can be cued in a shot's `sfx`

`sounds/README.md` (in this skill) says what each should sound like and where to find free ones. Then:

```
python scripts/sound.py <story> --list     # which cue uses which file, what is missing
python scripts/sound.py <story>            # -> build/mix.wav at about -16 LUFS
```

With no files the video is silent, which is fine for a test. Never play sound on the user's computer.

## 7. Encode and check

```
python scripts/encode.py <story>
python scripts/check.py <story>
```

`check.py` prints length, size, loudness and any long still stretch, and writes `out/<slug>_sheet.jpg`. Open the
sheet and look at every frame before you hand it over. Fix in `story.json`, then plan, render, sound and encode again.

## 8. Hand over

Give the user the path to `out/<slug>.mp4`, the length, and what's in the sound (or that it's silent). The
`build/frames` folder can be deleted.

## Rules

- Never open a window or play a sound: everything renders headless.
- Our own characters only (the four built-in types, recoloured if you like). Never copy a known cartoon, game or
  brand character, logo or mascot, and never draw a real person.
- No blood or injury: hits are a starburst, stars round the head and a flat lie on the floor.
- English, lowercase bubbles, 1 to 4 words.
