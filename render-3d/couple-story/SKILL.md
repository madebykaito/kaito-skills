---
name: couple-story
description: Render a vertical low-poly 3D cartoon about a guy and his girlfriend. A second-person narrator tells a short, unhinged relationship story ("Your girlfriend is a lunatic. You buy her a robot vacuum..."), with deadpan close-ups, push-ins, an isometric room cutaway and two-line captions with the current word on a red box. Everything is made in code for $0 (Three.js in headless Chrome, FFmpeg, the computer's built-in voice). Use for a new episode, a new story, or changing the cast, rooms or camera moves.
---

# Couple story

You write one JSON file (the story and its shots). The renderer makes a 1080x1920 MP4 with voice, music and captions. No AI image or video models, no paid APIs, no accounts.

Works with any coding agent (Claude Code, Codex, Cursor, others) or by hand: it is only Node scripts and a JSON file.

## Setup (once)

Needs Node 20+, Google Chrome or Chromium, FFmpeg. Voice: `say` on macOS (built in) or `espeak-ng` on Linux.

```sh
npm ci --ignore-scripts --no-audit --no-fund
```

Set `CHROME_PATH` if Chrome is not in the usual place.

## Render

Run from this folder. Always write to a new output path.

```sh
node scripts/make.mjs --plan examples/vacuum.json --sheet --timeline --out shots.jpg    # one frame per shot, fast
node scripts/make.mjs --plan examples/vacuum.json --still 3.4 --out cover.jpg           # one frame
node scripts/make.mjs --plan examples/vacuum.json --out kevin.mp4                       # the full video
```

Quick check: `--width 540 --fps 15 --silent`. Widths must be multiples of 18. `--voice "Daniel"` picks another installed voice (`say -v '?'` lists them).

Always look at the `--sheet` image before the full render. Fix faces cut off by the frame, a camera inside furniture, or captions over a face.

## Write a new episode

Copy `examples/vacuum.json` to a new file and edit only the JSON.

The story shape that works:
1. Line 1 is the hook, in second person: "Your girlfriend is a [strong word]."
2. You did something normal for her. She does something unhinged with it.
3. Escalate 3 or 4 times. Each step is worse and more specific (numbers help).
4. He stays deadpan. She stays smug and calm.
5. A twist ending that flips it back onto "you" in one short line.

Keep lines short (4 to 10 words). 25 to 60 seconds total. Write numbers as words ("forty thousand"). Swearing is fine, slurs are not.

### Plan fields

- `beats`: the story in order. Each beat is `{ "say": "one line of narration", "shot": {...} }` or `"shots": [ {...}, {...} ]`. Timing comes from the voice, so you never write seconds.
- In a beat with several shots, the first starts with the line. Give later shots `"word": n` to cut on word n of the line (0-based), or they split the line evenly.
- A shot keeps the previous shot's `set`, `him`, `her` and `props` when it stays in the same set. Write `"her": { "pose": "off" }` to remove her.
- `voice`, `rate` (words per minute, default 190), `gap` (seconds between lines), `music` (false to mute), `musicVolume`.
- `cast.him` / `cast.her`: `shirt`, `pants`, `skin`, `shoes` (hex colors), `hair` (`bald`, `short`, `bob`, `long`, `bun`), `hairColor`, `size`.
- `captions` (false to hide), `highlight` (box color), `captionY` (0.7 = 70% down), `captionSize`, `captionChars` (max letters per caption line).

### Shot fields

| Field | Values |
| --- | --- |
| `set` | `living` (couch, coffee table, window), `bedroom` (bed, nightstands). |
| `cam` | `close` (face close-up with a slow push-in, needs `on`), `two` (fits both people, or the names in `frame`), `wide`, `prop` (close on a named prop, needs `on`), `iso` (dollhouse cutaway from above), or a custom object `{ "pos": [x,y,z], "to": [x,y,z], "look": [x,y,z], "lookTo": [x,y,z], "fov": 40 }`. |
| `on` | `him`, `her`, or a prop `name`. |
| `angle` | Degrees around the subject. For `close`, 0 is straight at the face. |
| `dist`, `push`, `height`, `fov` | Distance (close default 2.5), push-in amount over the shot (0.12), camera lift, lens. `iso` also takes `center` [x,y,z] and `orbit`. `two` takes `frame` (list of names) and `drop`. |
| `him`, `her` | `spot` (a named place in the set) or `pos` [x, z] + `yaw` (degrees, 0 faces the camera side). `pose`: `stand`, `sit`, `lounge`, `lie` (on back), `side` (lying on a couch), `off`. `face`: `deadpan`, `annoyed`, `smirk`, `smile`, `shock`, `sad`, `dreamy`, `neutral`. `arms`: `down`, `cross`, `hips`, `hold`, `shrug`, `type`, `present`, `give`, `wave`. `hold`: a prop type in her or his hands. `look` (head turn in degrees), `tilt`. |
| `props` | List of `{ "type": "vacuum|handheld|dock|gift|receipt", "name": "kevin", "pos": [x, z], "y": 0, "yaw": 0, "size": 1, "bow": true, "tie": true }`. |
| `blanket` | Bedroom only. false hides the blanket. |

Spots: living `couchL`, `couchR`, `couchLie`, `standL`, `standR`. Bedroom `bedL`, `bedR`, `sitL`, `sitR`, `door`, `foot`.

The room is 10 m wide (x -5 to 5) and 8 m deep (z -4 to 4). The back wall is at z = -4. People stand around z -1.5 facing +z.

### Framing rules (from the format)

- Close-ups put the face in the upper third. Captions sit at 70% down, over the chest. Do not move captions up onto faces.
- Cut every 2 to 4 seconds. Alternate her smug close-up, his deadpan close-up, and a two-shot or prop shot that shows the thing she did.
- Use `iso` once or twice for the "you come home and..." beats.

## New rooms, props or poses

Edit `scripts/couple.js`. Add a set to `sets` (a `build()` that draws furniture with the `B` box, `R` rounded box, `D` cylinder, `O` low-poly ball helpers, plus `spots`). Add a prop function and register it in `prop()`. Add a face to `faces` or an arm pose to `armPoses`. Animate only from the shot time (`s` seconds, `p` 0 to 1) so stills match the video.

## Your own voice (optional, off by default)

Put one audio file per beat in a folder (`1.wav`, `2.wav`, ... or mp3/m4a) and add `"voiceDir": "my-voice"` (relative to the plan). Timing and captions follow those files. You can record them yourself or make them with any text-to-speech service (for example ElevenLabs, which needs your own API key and costs money). The default is the free built-in voice.

To use one finished soundtrack instead, pass `--audio track.wav` and give every beat an `"at"` time in seconds.

## Files

- `scripts/make.mjs`: renderer (stills, shot sheets, MP4).
- `scripts/couple.js`: characters, faces, rooms, props, cameras, captions.
- `scripts/sound.mjs`: voice, timing, music bed.
- `scripts/stage.html`: the page Chrome loads.
- `examples/vacuum.json`: the sample episode ("Kevin", 29 s).
