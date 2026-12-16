---
name: mindset-race
description: Make a 30 to 40 second vertical Short where four labelled stick figures (MOTIVATION, DISCIPLINE, OBSESSION, MADNESS or ANGER) take on the same challenge in four stacked lanes and drop out one by one until one is left, ending on "WHICH ONE ARE YOU?". Dark scenes, glowing white figures, typed one-line thoughts, a grey-out for the one who quits, a red glow or an evolve card for the one who goes extreme, a light burst for the winner. Use when the user says "make a mindset race", "mindsets vs <challenge>", "motivation vs discipline video", "stickman mindsets Short", or asks for challenge ideas for one. Everything is drawn in code and rendered in headless Chrome; music and sound effects are optional files the user brings.
---

# Mindset race

You make one finished MP4 (1080x1920, 30 fps, H.264) from one challenge: a question title on top, four stacked
lanes, one stick figure per lane, each a mindset, all facing the same challenge at the same time.

In the commands below, `scripts/...` means the `scripts` folder next to this file: run them by their full path
(for example `python ~/.claude/skills/mindset-race/scripts/plan.py thin_ice`) from the user's own folder.
`<story>` is the story's folder in the user's folder, for example `thin_ice`. Everything the video needs ends up in
that folder; the skill folder itself is never changed.

Read `reference/look.md` before you plan, and `reference/story_format.md` when you write `story.json`.
`examples/thin_ice/` is a finished example (story.json + the beat map): copy its patterns.

## 0. Setup (first time only)

```
python scripts/setup.py
```

It changes nothing; it says what works and saves the settings in `~/.cache/mindset-race/env.json` (set the
`MINDSET_RACE_HOME` environment variable to a folder to keep them somewhere else).
If it says NOT READY, run `python scripts/setup.py --install` (it pip-installs numpy, Pillow, websockets and
imageio-ffmpeg, which brings ffmpeg) and install Google Chrome or Microsoft Edge if neither is there. Use the same
Python for every script afterwards. No account, no key, no window opens: Chrome runs headless.

## 1. Pick the challenge

If the user named one, use it. If they asked you to pick, pitch 3, one line each, and take the one they choose (or
the first). A good challenge:

- is one physical goal you can ask in four or five words: "WHO CROSSES THE ICE?", "WHO OPENS THE DOOR?",
  "WHO REACHES THE TOP?", "WHO ESCAPES THE FLOOD?";
- gives every mindset a visible way to fail on the way (a crack, a slip, a wall that won't move, rising water) and
  a visible prize at the end (a flag, a door of light, a chest);
- stays cartoon: falls, splashes, puffs of smoke, dizzy stars, an ice block. No blood, no injuries, no real people,
  no brands or logos, nothing aimed at kids.

## 2. Cast and arcs

Four lanes is the norm (3 to 5 work). The usual cast, top to bottom, and the arc each one plays:

| Lane | Plays | Usual arc |
|---|---|---|
| ANGER or MADNESS (red label) | the reckless one | charges in, laughs at the danger, fails big (cartoon), turns extreme between 15 and 27 s (an evolve card to a new name like INSANITY, or a red glow), finishes wild or last |
| OBSESSION (red label) | the one who won't stop | fastest start, falls hard, crawls, gets up glowing red, finishes 2nd or wins |
| DISCIPLINE | the steady one | slow, careful, one short rule out loud ("TEST. THEN STEP."), wins with a light burst |
| MOTIVATION | the one who quits | big start ("EASY. I GOT THIS!"), first sign of trouble, an excuse ("I'LL TRY TOMORROW."), sits down and goes grey between 7 and 11 s |

Swap names when the challenge asks for it (FEAR, EGO, PATIENCE, TALENT) but keep the shapes: one quits early,
one is steady, one won't stop, one goes extreme.

## 3. Write the beat map first

Before any JSON, write a table: time, lane, what happens, the line (if any). The rhythm the format runs on:

- 32 to 36 seconds in all (the hits run 32 to 50). Title on screen from the first frame.
- Put the quitter where the irony shows: it gives up with the goal already in view in its own lane.
- Something new happens in some lane every 1 to 2 seconds. Never more than one line typing at a time.
- Lines are 2 to 6 words in capitals, the thought of that mindset ("FASTER. FASTER.", "NOT YET.", "BE PATIENT.").
  One stressed word can be red (`*WORD*`) or the accent colour (`^WORD^`).
- The quitter is out (grey) between 7 and 11 s. Somebody turns extreme between 15 and 27 s.
- The payoff in the last 6 s: the winner crosses, a light burst, rank tags (1ST, 2ND, 3RD), the others dim.
- The end title "WHICH ONE ARE YOU?" takes over for the last 2.5 to 3 s over the final state. No outro.

## 4. Write story.json

```
python scripts/new_story.py <story> --title "WHO CROSSES THE ^ICE?^" --set ice
```

That writes a starter `story.json` that already renders. Rewrite the set and every lane's events from your beat map
(`reference/story_format.md` has every action, effect, prop, backdrop and ground). Positions are course fractions:
0 is the start line, 1 is the goal; the camera in each lane follows its own figure.

## 5. Plan

```
python scripts/plan.py <story>
```

It checks the file, prints the beat map in time order and a WARN for anything off the format's rhythm (two lines
typing at once, a quiet stretch, no quitter, no extreme turn, no payoff, a line too long). Fix every WARN and ERROR,
then run it again. It writes `build/story.js` (what the renderer reads).

## 6. Check every beat as a still

```
python scripts/render.py <story> beats
```

One still per beat in `build/beats/` and all of them on `build/beats_sheet.jpg`. Open the sheet and look at every
still (open single stills in `build/beats/` for detail). Check:

- the title is one line (or two short ones) and readable; each lane's label is there;
- every figure is fully inside its lane and doing what the beat says; nothing is cut off by the lane edge;
- each line reads, sits above its speaker, and doesn't cover the label;
- the quitter's lane is grey; the extreme turn is visible; the winner's light burst shows; the end title is there.

For a moment between beats: `python scripts/render.py <story> stills --times 12.4,18.1`.
Fix story.json, run plan.py again, render the beats again, until every still passes.

## 7. Render every frame

```
python scripts/render.py <story> frames
```

About 1,000 frames; takes under a minute with 4 workers on a normal laptop (`--workers 2` on a slow one).
`--only 300-360` redraws just those frames after a small fix.

## 8. Sound (optional)

The format has no voice: music all the way through, with hits under it. The kit places and mixes files the user
brings (`sounds/README.md` says what to name them and where free ones come from):

- music: `<story>/music.mp3`, one loud instrumental track at least as long as the video;
- effects: `<story>/sounds/<cue>.mp3` (crack, splash, shatter, thud, whoosh, zap, ding, win), placed on the
  story's own events.

```
python scripts/sound.py <story> --list    which effect plays when, and which files are missing
python scripts/sound.py <story>           -> build/mix.wav (music + effects, about -14 LUFS)
```

No files at all? Skip this step: the next one makes a silent video, and you tell the user to add music.

## 9. Encode and check

```
python scripts/encode.py <story>
python scripts/check.py <story>
```

`out/<slug>.mp4` is the video. check.py writes `out/<slug>_sheet.jpg` (a frame every 2 s): look at all of it.
Fix anything it prints (STILL, LANE STILL: a lane still in the race that doesn't move for 3 s) by adding an action,
a line or an effect in that lane, then render the frames again (`--only` for just that stretch) and encode again.

## 10. Hand over

Tell the user the path of `out/<slug>.mp4`, its length, the title, and the one-line arc of each lane. If it has
no music, say so and point at `sounds/README.md`.
