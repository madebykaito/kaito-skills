---
name: rule-world-studio
description: Make one 80 to 90 second vertical Short in Blender about a town with one absurd money rule ("every time someone makes your sound, you get a dollar"), told with blocky toy people in packed toy-town sets, one-word captions and gold coin pops. Writes the script, voices it, times the cuts to the words and renders. Use when the user wants a rule-world story, a "what if every X paid you" Short or a blocky 3D comedy story. Free tools only.
---

# Rule World Studio

One finished Short per run: `1080x1920`, `30 fps`, about `86 s` (about `2,580` frames), Blender EEVEE, H.264, voice only. Nothing is made in code for music or sound effects.

The look: original blocky toy people with flat face textures, nine bright toy-town sets (aerial town, villa terrace, mall, gym, porch, night party, moonlit park, quiz stage, bank and library), a cut every 1.4 to 3.4 s snapped to the words, one lime-yellow caption word at a time at 60% height, and gold `$` coin pops, starbursts and `$0` fail pops.

Read `guide.md` once before you build. It has the 15 beat story structure and the framing rules. `PROOF.md` has measured timings.

## When to use

- Use it for one town rule, one unfair catch, a broke hero, two failed plans, an overlooked outsider, a payoff event, a town-wide flip and a `$1,000,000` win.
- The nine sets and the cast builders are in `kit/sets.py` and `kit/cast.py`. A story that needs other places means new set code.

## Setup (once)

1. Copy this folder to a work folder. The kit writes `kit/env.json` and your story next to itself.
2. `python3 -m pip install pillow numpy imageio-ffmpeg faster-whisper`. For the free narrator also `pip install kokoro soundfile`. Without a narrator, record the script yourself and save it as `voice.wav`.
3. `python3 kit/setup.py` finds Blender (a Blender 5.x works; tested on 5.2.3 on Windows and 5.3.1 on a Mac), ffmpeg and the voice packages, and writes `kit/env.json`. Set `BLENDER` to a path if it finds none.

## Make one video

Ask once: the town rule (or "you pick" and pitch 3 original rules), the voice (Kokoro, default, or your own recording) and stills first or the full render. Then:

1. Copy `examples/sound_town/` to `examples/<slug>/`. The scene looks for the kit at `../../kit`, so keep the story folder inside `examples/`. Write `script.md` (the spoken text in a ```` ```text ```` block, 260 to 290 words, about 46 short lines), then `plan.json` (about 36 shots with `start_s`, `end_s`, `set`, `lighting`, `lens`, `cam`, `target`, `cast`, and the `pops` list) and `scene.py`.
2. Voice and word times: `python3 kit/voice.py examples/<slug>` writes `voice.wav` and `words.json`. With your own recording, save it as `examples/<slug>/voice.wav` first and delete any `words.json`, and the same command aligns the words with faster-whisper. Snap every shot window in `plan.json` to `words.json`.
3. Stills gate (look before the long render):
   `python3 kit/render.py examples/<slug> --stills 1.0,9.5,12.0,15.5,29.5,46.5,54.5,76.5`
   Open `examples/<slug>/stills_hud/stills_grid.jpg`. Check body height (25 to 45% of the frame), full backgrounds, legible signs, coins clear of faces, captions.
4. Render. One Blender at a time. `--preview` is half size and 8 samples. `--start` and `--end` limit the frames.
   `python3 kit/render.py examples/<slug>` (about 13 min on an RTX 3070)
5. Captions, coin pops, voice and encode: `python3 kit/finish.py examples/<slug> --out examples/<slug>/final.mp4`
6. Check: `python3 kit/check.py examples/<slug>` writes `check/contact_sheet_1fps.jpg` and `check/report.md`. It checks size, fps, black frames and the audio stream. Open the sheet and look at every tile.
7. Sound effects (optional, clips you supply): put `coin_pop`, `coin_shower`, `sparkle_burst`, `big_coin_clang`, `cash_register`, `fail_buzzer` and `success_ding` (`.mp3`, `.wav`, `.ogg` or `.m4a`) in `examples/<slug>/sounds/`, run `python3 kit/place_sfx.py examples/<slug>`, then mix `sfx.wav` into the video with `ffmpeg -i final.mp4 -i sfx.wav -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]" -map 0:v -map "[a]" -c:v copy -c:a aac final_sfx.mp4`.

## Draft proof

`KIT_OUT=/some/folder sh kit/proof.sh` renders the first second of the example at half size with its captions and writes `$KIT_OUT/proof.mp4`. The example ships `words.json`, so it needs no voice and the proof has no audio.

## Rules that matter

1. Original people and world. No game names, logos, avatars, UI bars, sounds or look-alike faces.
2. A new rule, cast, gags and payoff for every Short.
3. No empty single-color backgrounds. Daytime shots show sky, clouds, hills, buildings, ground detail, props and 5 to 24 townsfolk. Night shots use the deep purple sky and a moon.
4. Wide and medium shots first. At most 1 close-up in 6. Open on the aerial town and end on a low angle at the bank.
5. Simple motion only: idle bob, arm raise, head turn, expression swap, prop reveal, slow camera creep. No running or contact.
6. Captions are one word at a time, straight from `words.json`. Keep coins and starbursts off signs and faces.
7. Free tools only. No keys, no accounts, no code-made music or sound effects.

## Pitfalls

- Use `srgb_to_linear` for every hex or RGB material, and the `LightPath (Is Camera Ray)` world shader so daylight stays neutral and warm, not blue.
- `finish.py` writes a silent video when `voice.wav` is missing. Check `check/report.md` for the audio line.
