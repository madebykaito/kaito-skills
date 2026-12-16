# Sounds

Put sound effect files here (shared by every story) or in a story's own `sounds/` folder. The kit makes no sound
in code, so these are files you bring: your own recordings, free sound libraries (check the licence), or
ElevenLabs (`python scripts/sound.py <story> --make-sfx`, needs your own key).

The names the example stories use (any of .wav, .mp3, .ogg, .flac):

| name | used for | what it should sound like |
|---|---|---|
| `paper_drop` | ransom letters | small paper cut-outs dropped on a desk, quick soft taps |
| `marker` | handwritten notes | a felt-tip marker writing a short word |
| `paper_slide` | newspaper clippings | a sheet of paper sliding over a table |
| `pen_circle` | circles | a pencil drawing a quick circle |
| `sticker` | icons and tags | one soft paper tap |
| `typewriter` | each new caption card | a few typewriter key strikes |
| `crowd` | crowds | a crowd murmuring outdoors |
| `gate` | gates and barriers | a metal barrier creaking open |

A missing file is skipped (sound.py lists it). Music goes in the story folder as `music.mp3` (or .wav): any calm
instrumental you have the rights to.
