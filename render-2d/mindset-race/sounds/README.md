# Sounds (optional)

The kit draws the video; the sound comes from files you bring. With none, `encode.py` makes a silent video.

## Music

Put one instrumental track in the story's folder as `music.mp3` (or .wav, .m4a, .ogg, .flac), or pass
`sound.py --music path`. The format uses one loud, driving track all the way through: a hard beat, heavy bass, no
singing over the lines. It is looped or cut to the video's length and faded out over the last 0.8 s.

## Effects

Name each file after its cue and put it in `<story>/sounds/` (or in this folder, to use it in every video):

| Cue | Plays on | A good sound |
|---|---|---|
| `crack.mp3` | `fx: crack` | ice or stone cracking, under 1 s |
| `splash.mp3` | `fx: splash` | something falling into water |
| `shatter.mp3` | `fx: shatter`, `fx: poof` | ice or glass breaking, or a soft puff |
| `thud.mp3` | `fall`, `fall_through`, `knocked`, `fx: impact`, `fx: dust` | a body hitting the ground, cartoon soft |
| `whoosh.mp3` | `evolve` | a deep whoosh into a hit |
| `zap.mp3` | `glow: true` | a short electric buzz |
| `ding.mp3` | `rank` | a small bright chime |
| `win.mp3` | `fx: flash` | a bright rising shimmer |

Run `python scripts/sound.py <story> --list` to see when each one plays and which are missing. A missing file is
skipped. Extra cues: `"sounds": [{"t": 12.4, "cue": "bell", "gain": -6}]` in story.json plays `sounds/bell.mp3`.

## Where to get them

Use files you have the right to use in a public video: your own recordings, a library you subscribe to, or free
libraries that state their licence on each file (keep a note of the licence next to the file). The kit never makes
sound in code and never downloads anything by itself.
