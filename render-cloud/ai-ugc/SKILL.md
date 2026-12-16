---
name: ai-ugc
description: Make AI UGC videos that look and sound like real creators filming themselves on a phone. Talking-head AI creators (a VidLab 1.5 clip from a persona start frame + a word-by-word direction prompt, then the clip's own audio voice-swapped with ElevenLabs speech-to-speech, pause cuts, a dry phone-mic sound and the iPhone filter), silent reaction clips (a real clip's first frame face-swapped with gpt-image-2, then Kling 2.6 Motion Control driven by the real clip), realistic AI personas (the paragraph method and the JSON method), real vs AI side by sides, and reaction hook videos for an app. Use when asked for "AI UGC", "an AI influencer", "an AI creator", "a talking head", "make her talk", "a reaction clip", "a new persona", "a profile picture for the account", "the iPhone filter", "make it look like an iPhone", "real vs AI side by side", or "a hook video for my app".
argument-hint: [talking video | reaction | persona | iphone filter | side by side | hook video]
---

# AI UGC

## Accounts (set up before the first run)

- `VIDLAB_API_KEY`: a VidLab account (vidlab.ai) for talking clips, images and Kling motion control.
- `ELEVENLABS_API_KEY`: an ElevenLabs account for speech-to-speech, audio isolation and Scribe, plus a voice ID for your persona (pass `--voice ID` or set `VOICE_ID`).
- Export both keys as environment variables. Never put them in a file you share.
- Free parts need no account: the iPhone filter, the side by side and the hook video.
- Install the Python packages with `pip install -r scripts/requirements.txt` first.

This kit is not part of the engine-only render flow: `render-flow` never runs it, and it cannot make a video without the accounts above. Nothing here has been rendered on this repo's test machine.

You make videos of AI people who look and sound like real creators filming themselves on a phone.
Every number here was measured against real creators (13 real TikToks filmed on an iPhone front camera), and every rule came from a test that failed first.
Follow the proven paths. Measure. Never claim something "sounds good" or "looks real": you cannot hear or watch. Say what you measured.

## Pick the job, then read its file first

| Job | Read | Scripts | Cost (prices seen Dec 2026) |
|---|---|---|---|
| A persona talks a script (the main one) | `references/talking-video.md` | `scripts/talking/` | about $4 to $5.60 per 35 to 50 s video |
| A silent reaction clip (shock, laugh, confused...) | `references/reactions.md` | `scripts/reactions/reaction.py`, `sheet.py` | about $0.24 per 3 s clip |
| Copy a real creator's motion and voice | `references/reactions.md` (motion transfer) | `reaction.py --seconds 10 --voice ID` | about $0.70 per 10 s |
| A new persona, profile pictures | `references/personas.md` | `scripts/personas/` | $0.04 to $0.09 per image |
| A character sheet so her face stays the same | `references/personas.md` (character sheet) | `scripts/personas/sheet.py` | about $0.03 |
| Make any clip look filmed on an iPhone | `references/iphone-filter.md` | `scripts/iphone/iphone_pass.py` | free (runs on your computer) |
| Real vs AI side by side, hook video for an app | `references/posts.md` | `scripts/side_by_side.py`, `scripts/hook_video.py` | free |
| What real creators measure like | `references/real-creator-numbers.md` | `scripts/talking/endpitch.py`, `check_takes.py` | |

Use the argument to pick the section. If none is given, work it out from the request.

## Setup (once)
1. Keys as environment variables, never in files you share and never printed:
   `export VIDLAB_API_KEY=...` (vidlab.ai: VidLab 1.5, gpt-image-2, nano-banana-pro, ugc-image-1, Kling Motion Control)
   `export ELEVENLABS_API_KEY=...` (speech-to-speech, Audio Isolation, Scribe transcripts)
2. ffmpeg and Python 3.10+. Then `pip install -r scripts/requirements.txt`.
3. For the head-tilt check, download the free MediaPipe face model once, into this skill's folder:
   `curl -L -o face_landmarker.task https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task`
4. A voice: an ElevenLabs voice ID for your persona (a voice you made or one from their library). Test it first (talking-video.md, section 6).
5. Check the balance and quote before any paid run: `python3 scripts/vidlab.py balance`, every generating script has `--quote`.

## The rules that matter most (each one measured)
1. **Measure against real creators.** Cadence, pauses, lip sync, pitch range with the music removed, head tilt, picture sharpness and noise. The targets are in `references/real-creator-numbers.md`.
2. **Lip sync comes from the clip's own audio.** Voice-swap the clip's own speech (speech-to-speech keeps the timing). Never lay a separately made voice over a video that was not driven by it.
3. **No reverb, no room tone.** "It sounds like it's in a room" was the top complaint. Dry phone-mic chain. The iPhone filter adds only a faint steady noise floor.
4. **Direct the voice to be emphatic, the face to stay calm.** "Calm", "soft", "under-acted" for the voice made it flat and mumbly. The face of real creators mostly holds still: the voice carries the emphasis.
5. **Never write "tilt" or "lean"** except in "no tilting or leaning" (it comes out 3x too big). **Never ask for a smile on a word** (the head tilts on that word, 4 of 4 times). Never ask for brow lifts (over-acting).
6. **Real full stops in the script.** Commas used as sentence breaks make every break rise: it sounds like a question the whole time. Cut call-to-action lines ("hit like and share", "the algorithm"): they set off the AI head tilt.
7. **Not glam, not plastic.** Model-shoot words (glowing skin, glam makeup, glossy parted lips, cropped tops, posed tilts, golden light) read as AI. Real skin, ordinary rooms, plain clothes. Men read plainly masculine.
8. **Men are driven only by real male clips** in reactions. A female driver on a man looks wrong.
9. **The app or product in the video is always the real one.** Record the released build, never a mock. Make no claims about it that are not true.
10. **Test 1 to 5 before running 100.** Check the frames and the spend after the first few. Never post anything for the user.

## Quick paths
- **Talking video:** script (22 to 38 words per 10 s clip, real full stops) -> `clips.json` -> `prompts.py` -> `gen.py --quote`, then `gen.py` (2 takes per clip) -> `scribe.py` -> `check_takes.py --write-picks` + look at the sheets -> `voice.py --voice ID` -> `endpitch.py` on each new voice -> `build.py` -> `finish.py --hook "..."`.
- **Reaction clip:** `reaction.py --driver real.mp4 --start 1.2 --persona me.jpg --out shock.mp4 --frame-only` -> look at the start frame -> run again without `--frame-only` -> `sheet.py` -> keep or retry once.
- **Persona:** `paragraph.py prompt.txt out.png --n 2` (talking start frames) or `json_method.py A look.json a.png` then `B` with `--ref` (the same face in many places).
- **iPhone look:** `python3 scripts/iphone/iphone_pass.py in.mp4 out.mp4` once over the finished frame.
- **Side by side:** `side_by_side.py real.mp4 ai.mp4 out.mp4 --left "REAL · 922K views" --right "AI · $0.24"`.

## Prices seen Dec 2026 (VidLab, quote before you run, they change)
VidLab 1.5 (`vidlab-video-flash`) $0.40 per 10 s take. `ugc-image-1` $0.09 per 4K image. `nano-banana-pro` $0.04 per 2k image. `gpt-image-2` $0.03 per 2k image. Kling 2.6 Motion Control 720p $0.07 per second ($0.21 for 3 s). Kling 3.0 Motion Control $1.30 per 10 s. Wan 3.0 Prime $0.13 per second at 720p. ElevenLabs speech-to-speech, isolation and Scribe use your plan's credits.
