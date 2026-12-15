---
name: music
description: "Make instrumental music beds on this Mac with ACE-Step through ComfyUI, with no cloud and no vocals. Several takes per request, each with its own style tags and seed, written as 48 kHz WAV with a sidecar JSON, then levelled to a bed loudness, faded and fitted to the piece length. Works on a Reel project folder. Use when the user wants background music, a bed under a voiceover or a reel, or a few options to choose from."
license: MIT
pillars: [entities]
---

# music

Instrumental beds from ACE-Step 1.5 turbo, run locally through ComfyUI. A 30 s take takes about 20 seconds once the model is loaded.

Script: `scripts/music.py` (Python 3, standard library only). It needs the `local-video` skill too, because it uses that skill's ComfyUI client (`local-video/scripts/comfy.py`).

## Use

```bash
python3 scripts/music.py --style "warm lo-fi, soft keys" --seconds 30 --takes 3 --out-dir out --name bed
```

This writes `out/bed-take1.wav`, `bed-take2.wav`, `bed-take3.wav`, each with a `.json` sidecar, and prints `take1=<path>` and so on.

- `--takes N` (1 to 12): each take adds a different style modifier to your base style and uses its own seed (`--seed` for take 1, then +7919 per take). `--variants "sitar|marimba|pads"` replaces the list with your own, one per take.
- `--seconds` 5 to 240, `--bpm` (66), `--key` ("D minor"), `--steps` (8).
- Output is WAV, 48 kHz, stereo, 16 bit. A file ComfyUI returns in another format or rate is converted with ffmpeg; ffmpeg is needed for that.
- The sidecar holds the final tags, seed, bpm, key, length and elapsed time, so a take can be rebuilt.
- `--dry-run` prints the planned takes as JSON and runs nothing. `--start` opens Comfy Desktop when no ComfyUI answers. `--url` or `COMFY_URL` points at a local server you started.

## Finish: loudness, fades, length

```bash
python3 scripts/music.py --style "soft pads" --takes 3 --out-dir out --name bed --fit 25          # generate and finish
python3 scripts/music.py --finish take.wav --out bed.wav --fit 25 [--lufs -20] [--fade-in 1] [--fade-out 2]
```

Finishing runs on each take when `--lufs`, `--fit` or `--project` is given, and on any file with `--finish`:
- `--fit SECONDS` trims a long take, or loops a short one, to that length. The fade-out ends at the new end.
- `--fade-in` (1 s) and `--fade-out` (2 s), each at most a third of the length.
- Two-pass loudness with ffmpeg `loudnorm`: measure, then a linear correction to `--lufs` (default -20 LUFS, a bed under a -16 LUFS voice) with a `--tp` ceiling (-2 dBTP). A silent take cannot be measured and gets one pass.
- The sidecar gains a `finish` block with the targets, the measured loudness and whether the take was looped.

Loops are plain repeats with no crossfade at the seam; pick a take at least as long as the piece when you can.

## Project mode

```bash
python3 scripts/music.py --project <dir> [--takes 3]     # takes in audio/music/, fitted to the piece
python3 scripts/music.py --project <dir> --take 2 [--redo]   # copy take 2 to audio/bed.wav
```

The length is the end of the last shot in `shots.json` (else its `duration_ms`); the model makes one second more and the finish fits it exactly. Without `--style` the tags are a plain bed plus `brief.json` `feel` and the look's market tier. Takes go to `audio/music/bed-take<n>.wav`; a later run adds new numbers and never overwrites. One take made in an empty folder becomes `audio/bed.wav` at once; with several, listen and choose with `--take`. An existing `audio/bed.wav` is refused (exit 3); `--redo` moves it to `audio/bed.prev-<n>.wav`.

Beds are instrumental by design: the lyrics field is fixed to `[Instrumental]`. For a bed under speech keep the style plain (soft pads, light percussion) and mix it well below the voice; listen to the takes before choosing, as they differ a lot.

## Rules for this Mac

Same as `local-video`: one heavy model at a time through the lock `/tmp/kaito-heavy.lock`, `/free` before and after, and a refusal with exit 3 and the numbers when free memory is below the need (14 GB for ACE-Step; `--need-gb` overrides it). The model stays loaded between the takes of one run.

Exit codes: 0 ok, 1 error, 2 usage, 3 needs a decision (low memory, lock timeout, output exists), 4 not found (checkpoint, ComfyUI, ffmpeg, the `local-video` skill).

## Setup

ComfyUI (Comfy Desktop) with the checkpoint `checkpoints/ace_step_1.5_turbo_aio.safetensors` (about 10 GB). ACE-Step is released by ACE Studio and StepFun under an open licence; read the model card of the checkpoint you download before commercial use.
