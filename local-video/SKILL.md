---
name: local-video
description: "Make the clips of a local Reel on this Mac with no cloud: clip takes from approved stills with MiniMax H3 (the hero model, through ComfyUI or a native MLX or Metal build) or LTX-2 on MLX (drafts, first and last frame, lip sync), depth parallax or Ken Burns for stills that only need a camera move, then trim to the shot, clip sound, and SeedVR2 upscale of judged clips. Builds and lints motion-only prompts, checks every backend and benchmarks them. Use in a Reel project after keyframes approved the stills, or when the user wants a local clip from a still, a 2x upscale, or a camera move on a photo without a video API."
license: MIT
---

# local-video

Clips for a Reel project, made on this Mac. Nothing leaves the machine.

Script: `scripts/local_video.py` (Python 3, standard library only). Every engine runs as an external program found through an environment variable. The project folder and its JSON fields follow `video-script/references/contract.md`.

## The project flow

1. `keyframes` approves a still per shot (`status.still`).
2. `takes` makes 2 to 3 clip takes per shot from that still.
3. `shot-judge clip` judges the takes and picks the best (`status.clip`).
4. `trim` cuts the kept window to the shot's length.
5. `sound` keeps or strips the clip's own audio.
6. `upscale` sharpens only clips the judge marked `ship`.

```bash
S=<skill folder>/scripts/local_video.py
python3 $S doctor                                   # what is installed, memory need, free memory
python3 $S prompt --project reel                    # the motion prompt per generated_video shot, linted
python3 $S takes --project reel                     # every clip shot; --shot s01 for one
python3 $S trim --project reel --shot s01 --take 2 --auto
python3 $S lipsync --project reel --shot s04        # a lip-synced take from the shot's slice of voice/voice.wav
python3 $S sound --project reel
python3 $S upscale --project reel
```

`takes` refuses (exit 3) a shot with no approved still, and a shot with `visual.last_frame` until its approved last-frame still is set: `status.last_still` in `shots.json`, or `--last-still takes/s01/still-3.png` (the flag wins). It writes `takes/<shot>/clip-<n>.mp4` with a sidecar `clip-<n>.json` (model, backend, prompt, seed, size, fps, frames, seconds, peak memory when known, the engine call), never replaces a file, and in `shots.json` changes only `status.takes.clip` and `status.stage`. `trim` writes `takes/<shot>/kept-<n>.mp4` (with `kept-<n>.json`, whose `source` names the take), records `trim` in the take's sidecar and sets `status.clip`. Without `--take` it trims the take `shot-judge clip --all` chose (`status.clip` = `clip-<n>.mp4`). `upscale` writes `takes/<shot>/up-<n>.mp4` (its sidecar's `source` names the kept clip) for shots judged `ship` and sets `status.clip`. Takes are made at the backend's working size; upscale or the edit brings them to the project size.

Useful flags: `--n` (default `brief.take_budget.clip`, 1 for parallax and Ken Burns), `--backend`, `--draft` (LTX), `--seconds`, `--size 480x864`, `--steps`, `--lora`, `--lora-strength`, `--speed slow|normal|brisk|fast`, `--energy calm|steady|lively|intense`, `--prompt` (your own, still linted), `--seed`, `--need-gb`, `--lock-timeout`, `--dry-run` (prints each engine call and runs nothing).

## Pick the backend

| Backend | Use it for | Found through |
|---|---|---|
| `h3-metal`, `h3-mlx`, `h3` | The hero clip. MiniMax H3 FL2VA with the approved still as the first frame. | `H3_METAL_BIN` and `H3_METAL_MODEL`; `H3_MLX_DIR` or `H3_MLX_BIN`; `COMFY_URL` |
| `ltx-mlx` | Drafts, first and last frame shots, and lip sync from the voice. | `LTX_MLX_BIN` (default `ltx-2-mlx`), `LTX_MLX_MODEL` |
| `parallax` | A still that only needs depth and one camera move. Better than flat Ken Burns. | `DEPTHFLOW_PYTHON` or `depthflow` on PATH |
| `kenburns` | The fallback move on a still. Seconds, no model. | `FFMPEG_BIN` or `ffmpeg` |

`--backend auto` (the default, or `KAITO_VIDEO_BACKEND`) takes the first installed of `h3-metal`, `h3-mlx`, `h3`, `ltx-mlx`; a shot with a last frame prefers `ltx-mlx`. Auto skips an engine whose memory need is above the Mac's total, so on a 48 GB Mac it passes over `h3-mlx` (a first frame needs its 62 GB text encoder resident). `KAITO_VIDEO_ORDER` changes the order once `bench` shows which is fastest. A `parallax` shot falls back to Ken Burns when DepthFlow is missing and says so in the sidecar. Details, install notes and what was verified upstream: `references/backends.md`.

## Motion prompts

The still already fixes subject, scene and style. The prompt holds only the subject's motion, one camera move, and the speed and energy in words. `prompt` builds it from `visual.motion` and `visual.camera`; `takes` uses the same builder. The lint refuses a prompt that re-describes the scene at more length than the motion, names more than one camera move, or asks for on-screen text. Text is added in the edit, never generated. Rules and the camera wording: `references/motion.md`.

## Shot policy

- Generate about 5 s (`--seconds`, at least the shot plus 0.5 s), keep the best 1.5 to 3 s window, skip the unsettled first frames. `trim --auto` does this: it skips 0.5 s and picks the window with the steadiest frame-to-frame motion, avoiding windows that hardly move (a mean difference under 1.2 on 0 to 255 means the model made a still).
- Vary shot lengths. Make 2 to 3 takes and let the judge keep the best.
- Do not chain clips by last frame in a short Reel. Cut between independent shots that start from stills of the same character sheet. For a first and last frame shot, make the last still slightly different from the first, or colour drifts.
- H3 clips come out at 24 fps, LTX at 24 fps. Do not add frame interpolation.

## Clip sound and lip sync

H3 and LTX can output audio with the clip. When the shot says `audio.keep_clip_audio`, `trim` keeps it and `sound` writes `audio/<shot>.wav`; otherwise `trim` strips it. `sound --mmaudio` makes sound for a silent clip with MMAudio when it is installed. `lipsync` makes a new take: LTX audio-to-video from the still and the shot's slice of `voice/voice.wav`, or `--engine musetalk` to dub an existing clip.

## Upscale

`upscale --project` runs SeedVR2 3B through ComfyUI on clips whose `status.verdict` is `ship`, scaled to the project size, in uniform chunks of 4n+1 frames (at least 5), with LAB colour correction (`--color wavelet` is the other good choice). `--model 7b` uses the larger model when it is installed (the owner removed it on 12 Dec 2026: on a 3 s clip it took 393 s against 373 s for 3B, with little visible gain). The older `upscale --video clip.mp4` still works.

## Doctor and bench

`doctor` prints `key=value` lines (or `--json`) per backend: found, how it is found, memory need, free memory, the refusal threshold, and a note. `bench` is for the owner's 48 GB M5 Max: it times each installed backend on one still at the default settings and writes a JSON table with seconds and peak memory (from `/usr/bin/time -l`, or `ps` for ComfyUI). Set defaults from those numbers.

| Job | Time on the 48 GB M5 Max |
|---|---|
| H3 clip in ComfyUI, 480x864, 5 s, 8 steps | 551 s. |
| LTX-2.3 q8 distilled, 512x896, 5 s | 386 s, 28.2 GB peak (LTX removed from this Mac on 12 Dec 2026). |
| Parallax, 1080x1920, 5 s | 1.5 s warm, 0.5 GB. |
| SeedVR2 upscale of a 3 s shot, 2x | 373 s (3B), 393 s (7B). |
| Ken Burns | Seconds. |

## Rules for this Mac

1. One heavy model at a time, across every agent. Every heavy run takes `/tmp/kaito-heavy.lock` (`KAITO_HEAVY_LOCK` overrides it; `mkdir`, with the holder's `pid` inside, the same protocol as `keyframes`, `voiceover`, `music` and `shot-judge`), waits up to `--lock-timeout` seconds (default 3600, then exit 3), and removes it at the end, also on failure. A lock whose owner process died is taken over, unless it holds a `check-comfy` marker; then check ComfyUI and remove the lock by hand.
2. Memory is checked before a model loads: ComfyUI's `/system_stats` for ComfyUI jobs, `vm_stat` for the others. Below the backend's need the run is refused (exit 3) with the numbers, so the Mac never swaps. Needs are estimates until `bench` runs; `--need-gb` or `<BACKEND>_NEED_GB` overrides them.
3. ComfyUI is told to `/free` before and after its jobs, and before an MLX or Metal engine starts.
4. ComfyUI on Apple GPUs: no fp8 model files (refused); attention matrices above 2^31 elements corrupt silently, so a job whose frames and size pass that limit is refused; start ComfyUI with `PYTORCH_ENABLE_MPS_FALLBACK=1`. Engines this skill starts get that variable and run under `caffeinate`.
5. H3 with a Turbo LoRA: 8 steps, never fewer than 6. Fewer is refused.

Exit codes: 0 ok, 1 error, 2 usage, 3 refused (no approved still, lint, low memory, lock timeout, licence not accepted, attention limit, fp8), 4 engine or tool not found.

## Single clips

The older commands still work: `i2v`, `t2v`, `upscale --video`, `kenburns` (see `references/single-clips.md`). `i2v` and `t2v` run H3 through ComfyUI and need `--license-ok`.

## Licences

MiniMax H3 is under the MiniMax H3 Community License: it excludes some countries, asks for a separate authorisation above US$20M in revenue, and treats commercial use of the outputs as needing a MiniMax licence. `i2v` and `t2v` print this and need `--license-ok`. The project commands record the licence in the take sidecar. LTX-2, SeedVR2, DepthFlow (AGPL-3.0), MuseTalk and MMAudio carry their own licences; none of their code is copied here.

## Not here

Stills, voice, captions, judging and the final edit come from `keyframes`, `voiceover`, `captions`, `shot-judge` and `reel-assemble`. This skill makes and moves clips.
