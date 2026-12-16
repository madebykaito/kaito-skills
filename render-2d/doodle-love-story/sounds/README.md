# Sounds: what the format uses and where to get them

The kit makes no sound itself. It mixes files you bring, on the times `plan.py` writes to `build/cues.json`.
Put them in your story folder: `<story>/music.mp3` and `<story>/sounds/<name>.mp3` (or .wav, .ogg, .m4a, .flac).
Variants `pop_1.mp3`, `pop_2.mp3` ... are used in turn.

| name | when it plays | what it should sound like |
|---|---|---|
| `pop` | every bubble | a single soft bubble pop, short and bright (played 3 dB quieter) |
| `whoosh` | `fly`, `throw` | a fast airy swish |
| `thud` | `fall` (when the body lands) | a soft padded body thud with a small bounce |
| `bonk` | `burst` | a springy comedy hit |
| `paper` | `papers` | a burst of paper sheets fluttering |
| `sparkle` | `sparkle`, `hearts` | a tiny magical twinkle |
| `boing` | `hop` | a small spring |
| anything else | a shot's `"sfx": [{"at": 0.9, "name": "gasp"}]` | small wordless voice noises work well: a gasp, a giggle, a nervous "um" hum |

**Music:** light and cute, plucked strings or ukulele, glockenspiel, a soft bouncy bass, no vocals, steady from start
to end, a little longer than the video. `sound.py` puts it about 17 dB under the effects and masters to -16 LUFS.

Where to get them free:
- sound effects under CC0 (no credit needed): freesound.org (filter by licence: Creative Commons 0), Kenney's audio
  packs (kenney.nl, CC0), Sonniss' free GDC bundles (royalty free)
- music: the YouTube Audio Library (free for videos; check whether a track needs credit), Pixabay Music
- or make your own, or use any sound tool you already pay for. Check each licence before you post.

Never put a song you don't have the rights to under a video you post.
