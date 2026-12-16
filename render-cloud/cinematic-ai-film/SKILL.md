---
name: cinematic-ai-film
description: Make the viral photoreal AI short film for TikTok/Reels (35mm look, real faces, a tiny life story with a twist, small serif subtitles, a sad piano score) for about $1.40 for a 50 second film (measured), or about $0.80 quoted for a lean 40 second one. Claude writes the micro-story and shot list, makes one cast sheet with every character (the same people at two ages), photoreal stills that keep the faces (gpt-image-2), slow cinematic clips (Seedance 1.0 Pro Fast at 480p), the dialogue in real voices (ElevenLabs), a score (Suno, $0.08, or one made in code for $0), and edits it all in code with the film look (soft blacks, warm halation, grain, vignette). 1080x1920 MP4 + cover, a cost quote before anything is spent and a receipt after. Use when asked for "a cinematic AI film", "AI short film", "a sad AI story video", "make a short film for my app", "photoreal AI story reel", or "/cinematic-ai-film".
---

# Cinematic AI short film

## Accounts (set up before the first run)

- `VIDLAB_API_KEY`: a VidLab account (vidlab.ai) for stills, clips and music. You can also point `VIDLAB_KEY_FILE` at a file that holds the key.
- `ELEVENLABS_API_KEY`: an ElevenLabs account for the dialogue voices. The free plan is enough. Without it, run `voice.py --silent` for a subtitles-only film.
- Export the keys as environment variables. Never write them into the run folder.

This kit is not part of the engine-only render flow: `render-flow` never runs it, and it cannot make a video without the accounts above. Nothing here has been rendered on this repo's test machine.

The format: a 35-65 second photoreal film with no intro. One place, 2-4 people, one small kindness or conflict, and a
last line that flips it ("First one's free.", "Dad?"). Small white serif subtitles. A sad piano score. Hard cuts every
2-4 seconds. `prompts/format.md` has the numbers: one account posted 38 of these in 58 days for 19.4M views (510K a
video on average, top 5 average 2.47M).

You give this skill:
- **a story idea** ("an old barber gives a kid a free haircut, 20 years later the kid comes back"), or pick one from
  `prompts/ideas.md`, or **"make one for my app"**: Claude builds the film around the app's best moment and the app goes
  in the caption, not in the film.

You get back `video.mp4` (1080x1920, 24 fps, sound), `cover.jpg`, `cost.json`, and if you want it a side by side with an
original.

## What it costs
Measured Dec 11 2026 on VidLab, the worked example in `examples/first-ones-free` (52.3 s, 16 shots, 6 lines):

| step | model | price | example |
|---|---|---|---|
| cast sheet: 4 faces in one image, incl. the same person at 8 and 30 | gpt-image-2 | $0.03 | $0.03 |
| 16 stills that keep the faces + 2 redone (white borders) | gpt-image-2, 2k | $0.03 each | $0.54 |
| 14 clips, 50 s | seedance-1.0-pro-fast, **480p**, first frame | $0.015 a second | $0.75 |
| the score (3 min track, the film takes its last 52 s) | suno-v6, instrumental | $0.08 | $0.08 |
| dialogue, 6 lines | ElevenLabs eleven_v3, your key | 130 characters | (your plan, free plan is fine) |
| subtitles, title, grade, grain, camera moves on stills, rain, mix, cover, side by side | in code | $0 | $0 |
| **one 52 s film** | | | **$1.40** |

That is about **$0.027 a second of film**. To land **under $1**, make it 35-40 s and lean: `"image_model": "flux-3-klein"`
($0.01, it kept the faces just as well on close-ups and hands; keep gpt-image-2 on shots with 2+ people via the shot's own
`"model": "gpt-image-2"`) and turn 3-4 object/photo/empty-room shots into stills (`"still": true`, free camera move).
A 40 s, 13 shot plan like that quotes about $0.80. Always print the quote first and say it to the user before spending:
```
python3 S/scripts/shots.py quote runs/x/plan.json
```
(`S` = this skill's folder.) Tested: 480p looked the same as 720p after the 1080p upscale and grain (720p = 2x the price),
nano-banana-2-lite ($0.02) changed the old man's face, so it's not used.

## What you need
- ffmpeg, Python 3 with Pillow and numpy
- A VidLab key (vidlab.ai) in `VIDLAB_API_KEY` (or the path of a file holding it in `VIDLAB_KEY_FILE`). One key runs the
  images, the clips and the music.
- An ElevenLabs key in `ELEVENLABS_API_KEY` (elevenlabs.io, Profile, API keys) for the voices. The free plan covers it
  (a film is 100-300 characters). No key: `voice.py --silent` makes a subtitles-only film, music and rain only.

Never write a key into the run folder or print it.

## The steps
One folder per film: `runs/<name>/`. Copy `S/plan.example.json` to `runs/<name>/plan.json`. Every paid call adds a line to
`runs/<name>/ledger.jsonl` with its generation id.

### 1. Write the film (Claude, $0)
Read `prompts/format.md` and `prompts/story.md`. Fill `plan.json`:
- `title`, `logline`
- `style`: the photoreal film words, the same on every still. Keep "fills the whole vertical frame edge to edge (no white
  or black borders...)" and "No text, no letters...": gpt-image-2 otherwise letterboxes some shots.
- `cast` + `people` + `cast_sheet`: up to 4 people. To show a life, make two of them the same person at two ages and
  give both the same marks (freckles, a scar, a mustache). `SHOP`-style places go in `cast` too but not in `people`.
- `voices`: an ElevenLabs voice id per speaking character + acting `tags` ("[tired, quiet]"). Same voice for the
  same person young and old works. The worked example: Bill (old, American) and Will (young, relaxed).
- `music.prompt`: instrumental, slow, piano + strings. `align: "end"` ends the film on the track's real ending.
- `shots` (12-16): `image` (who, where, light, framing), `motion` (one small thing), `cast`, `secs`, and on a few shots
  `line: {who, text}`. **The line goes on a shot where the speaker's mouth is not on screen**: the listener's face, hands,
  an object, a wide shot. `"still": true` + `"move": "push"` for objects/photos/the last image. `"card"` for a time jump
  ("twenty-two years later"), `"title": true` on the last shot, `"amb": "rain" | "rain-in" | "room"` for sound.

### 2. Voices (your ElevenLabs plan)
```
python3 S/scripts/voice.py runs/x/plan.json
```
One take per line, silence trimmed, `vo/lines.json` with every length. A shot grows to fit its line. Listen once: a
line can come out with the wrong stress; run it again with `--only s06`.

### 3. Quote ($0), then the cast sheet ($0.03)
```
python3 S/scripts/shots.py quote runs/x/plan.json
python3 S/scripts/shots.py cast runs/x/plan.json        # refs/cast.png, cut into refs/<person>.png
```
Look at the sheet: the two ages must read as the same face. If not, run it again (it's $0.03).

### 4. Stills
```
python3 S/scripts/shots.py images runs/x/plan.json --parallel 10        # ~1.5 min for 16
python3 S/scripts/sheet.py runs/x/shots/s*.png --height 480 --cols 8 --out runs/x/stills_sheet.jpg
```
Every still gets only the refs of the people in it. Redo (`--only s01,s08`) when: it prints BORDER (letterboxed), a person
shows up twice, someone is in it who shouldn't be, there is writing anywhere, or the face drifted. A "content_policy"
refusal is not charged: reword (ours: a photo-of-a-photo shot passed once it named who is in the photo).

### 5. Clips
```
python3 S/scripts/shots.py clips runs/x/plan.json --parallel 14         # ~3 min, 480p
python3 S/scripts/sheet.py runs/x/clips/s*.mp4 --fps 1 --height 300 --cols 16 --out runs/x/clips_sheet.jpg
```
Clip length = the shot's length rounded up (2 s minimum); the edit eases a clip up to 15% slower to fill its shot. A
"timeout" is not charged: run that shot again. Redo a clip if a face melts, someone talks, or text appears.

### 6. Music ($0.08 or $0)
```
python3 S/scripts/shots.py music runs/x/plan.json                       # Suno instrumental -> music/suno.mp3
python3 S/scripts/sound.py --code-music 60 --out runs/x/music/code.wav  # or a piano + strings piece made in code, $0
```
For the code piece set `"music": {"file": "music/code.wav"}`. Or drop your own track in and point `file` at it.

### 7. Edit
```
python3 S/scripts/build.py runs/x/plan.json --preview   # half size, ~15 s
python3 S/scripts/build.py runs/x/plan.json             # video.mp4 + cover.jpg + mix.wav, ~1.5 min
```
In code: every shot cut to length, a slow push/pull/drift (stronger on stills), the film look (soft blacks, warm
highlights, a little less color, warm halation on highlights, vignette, moving grain, more grain in shadows), small white
EB Garamond subtitles at 78% height, the italic time card, the spaced end title, an optional `"mark"` (your studio or
app name, small and spaced at the bottom like the originals), fade from and to black. Sound: the score ducked 6 dB under
each line, a small room echo on the voices, rain/room made in code, -15 LUFS.

### 8. Receipt and side by side
```
python3 S/scripts/shots.py receipt runs/x/plan.json
python3 S/scripts/side_by_side.py original.mp4 runs/x/video.mp4 --out runs/x/side_by_side.mp4 \
  --left "Viral original" --left-note "3.5M views" --right "Made with Claude" --right-note '$1.40' --blur 430,1640,720,1710
```
No gap, one black header, 1080x1070. `--blur` softens a watermark on the original (its own 1080x1920 pixels). Use real
numbers rounded down and the real spend from the receipt.

## Gotchas
- gpt-image-2 letterboxed 2 of 16 shots (a picture with white bands). The style line now forbids it and `images` flags it.
- Clips are silent and have no lip sync. Lines on talking mouths look dubbed: always place them on a listener/hands/wide.
  Seedance sometimes opens a mouth anyway (a gasp is fine, talking is a re-roll).
- No child voices: kids act, adults talk.
- A whole cast sheet as one reference leaks its layout: the skill cuts it into one ref per person and attaches only
  the people in that shot.
- Keep the people's marks in every description (scar, freckles, glasses on a cord). It is what makes 8 and 30 the same boy.
- Short shots still cost 2 s of video. Merge tiny moments into the shot before.
- The shared VidLab key: measure spend from `ledger.jsonl` (generation ids), not from the balance.

## Worked example
`examples/first-ones-free/`: FIRST ONE'S FREE. A soaked kid with three coins outside a barbershop at night. "You'll catch
a cold out there. Come in." The barber closes the kid's hand over the coins: "First one's free." Photos in the mirror frame
get older. Twenty-two years later the shop is closing, the old barber sits alone in his own chair, the kid walks in as a
man, cuts the old man's hair, and when the shaking hand holds out three coins: "First one's free." 52.3 s, 16 shots,
$1.40. `plan.json` has every setting, `prompts/` every prompt sent, `refs/` the cast,
`ledger.jsonl` and `cost.json` the receipt.

## Files
| file | what it does |
|---|---|
| `scripts/shots.py` | quote, cast sheet + face crops, stills (border check), clips, music, receipt, all in parallel |
| `scripts/voice.py` | one ElevenLabs take per line, trimmed, with lengths (or `--silent`) |
| `scripts/vl.py` | VidLab: balance, free quotes, images with refs, clips, music, the ledger |
| `scripts/build.py` | the edit and the film look, subtitles, cards, title, cover |
| `scripts/sound.py` | the mix (ducking, room echo, rain/room in code) and a $0 code-made score |
| `scripts/sheet.py` | images or video frames in one sheet, to check by eye |
| `scripts/side_by_side.py` | the original and yours, no gap, black header |
| `prompts/format.md` | what the viral account does, measured |
| `prompts/story.md` | the shape of the film and the rules |
| `prompts/ideas.md` | 20 film ideas, each with its object and its turn |
| `plan.example.json` | the plan format, filled in for the example |

Fonts: EB Garamond and Inter (SIL Open Font License), in `assets/fonts`.
