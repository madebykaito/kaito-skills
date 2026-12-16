# Proof runs

Two Shorts made with this kit, each from a clean copy of the zip contents (no `env.json`, no downloaded assets, no frames), on 2026-12-09. Machine: Windows 11, RTX 3070 8 GB, Blender 5.2.3 LTS, Python 3.13.

| | Proof 1: the propeller gun | Proof 2: the Mark I tank |
|---|---|---|
| Story | `examples/propeller_gun/` "The Gun That Waited For Its Propeller" (1915) | `examples/mark1_tank/` "The Machine That Carried Its Own Bridge" (1916) |
| Who made it | the kit's author | a fresh Claude Code session that had only this folder and `SKILL.md`; it chose the subject, did the research, wrote `script.md`, `sources.md` and a 987-line `scene.py` |
| Script | 209 words, 15 beats | 211 words, 15 beats |
| Voice | ElevenLabs (optional, our own account), read from `script.md`, then `kit/voice.py --align-only` | same |
| Pauses cut | 14 pauses shortened to 0.3 s, 4.7 s shorter | pauses shortened to 0.3 s |
| Length | 66.3 s (1,990 frames) | 66.4 s (1,991 frames) |
| Full render | 653 s (about 11 minutes), about 0.33 s a frame | 552 s, about 0.28 s a frame |
| Music | an Eleven Music bed (optional), mixed 19 dB under the voice | same bed |
| `kit/check.py` | PASS: 66.3 s, 1080x1920, 30 fps, -16.0 LUFS, peak -2.0 dB, no black frames, no freezes (voice-only version: PASS, -16.3 LUFS) | PASS: 66.4 s, 1080x1920, 30 fps, -16.1 LUFS, peak -2.0 dB, no black frames, no freezes |

The default route needs no account: the free Kokoro voice runs on your computer and the video works with voice alone. The ElevenLabs voice and music above were our own choice for the proof videos.

## What proof 2 changed in the kit

The fresh session found four gaps; all are fixed in this version:
- `kit/voice.py`: Whisper sometimes gives a word zero length, and the pause cutter clipped it. It now cuts only where the audio is truly quiet.
- `SKILL.md`: key-word marks are per word; `--stills` takes exact times; long machines may be cropped in close shots; how to show a trench (ground built around the hole); tracers slowed and aimed near the lens.
- The tank story is now the second worked example.

## Side by side with the format it follows

We compared proof 1 beat by beat with the 61-second Short that made this format popular (frames at matching story beats, and a stacked video). Honest verdict:
- **The same:** the structure (a "you" hook in the cockpit, the year and the problem, the first fix with a name-and-date pill, the setback, the clever fix slowed down in a workshop, the number, the kicker back in the cockpit), the pace (about 190 words a minute, a cut every 3-5 s with a whip), the captions (heavy white words at 62% height, key words in orange or green), the pills and the sky-and-fields look.
- **Ours is plainer:** every model is made from simple shapes in code, so the planes, the engine and the pilot have less detail than the original's. The mechanism shots are as clear (the cam, the rod and the ring read at a glance), but a viewer will see the simpler models.
- **Fixed after the first compare:** the first render was darker and greyer than the original, so the kit now uses a brighter sky, lighter fields, a lighter workshop and a punchier colour look; proof 1 was rendered again with it (the numbers above). Proof 2 was rendered before that change; its stills were checked again with the final kit.
- **Still behind:** the original's workshop is lighter and roomier, and its opening shot has a brighter sky. Both are camera and light choices in `scene.py` that you can push further.
