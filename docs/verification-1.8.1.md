# v1.8.1 verification

The local Reel pipeline on branch `feat/kai-77-media-pipeline`. Everything below ran with fakes: stub engines in `tests/stubs/`, fixture projects in `tests/fixtures/reel/`, a temporary `KAITO_HOME` and the fictional owner fixtures. No model ran and no real service was reached. ffmpeg and ffprobe were real.

## Verified with fakes

| Suite | What it covers |
|---|---|
| `tests/video-script.test.sh` | `init`, `validate` per field, the lint checks (word budget, first line, measured audio, text, claims and CTA, Indic integrity, shots), hook pairs and `hooks --record`, a Bengali round trip, `lines`, `retime` from `voice/parts.json`, `similar`. |
| `tests/art-direction.test.sh` | `look.json` validation and warnings (low contrast, perfection words), per-shot prompt blocks, sheet registration, the look board with a fake Chrome and with Chrome missing or failing. |
| `tests/keyframes.test.sh` | Model routing and the override file, `visual.job`, argument lists per model, the prompt builder and its lint, `takes` writing only their status fields and never overwriting, references with roles, `finish` with seed reuse, `--upscale` and `--grade`, `doctor`, the heavy lock timeout, `train-lora` and using its adapter. The older single-still tests still pass. |
| `tests/localvideo.test.sh` | Argument lists and selection per backend (`ltx-mlx`, `h3`, `h3-mlx`, `h3-metal`, `parallax`, `kenburns`) with stub engines, the parallax fallback to Ken Burns, `takes` refusing a shot with no approved still and never overwriting, the motion prompt lint, `trim` window maths, `lipsync`, `sound`, `upscale` on judged clips only, `doctor`, `bench`, memory, attention, step-floor and fp8 refusals, the heavy lock. The older ComfyUI tests still pass. |
| `tests/shot-judge.test.sh` | `still`, `clip` and `final` with a fake vision judge, fake OCR and a fake face engine: mechanical failures, missing OCR or judge giving skipped checks and `hold`, score maths, best take and cache, identity, packshot and lip sync questions, a blocked testimonial person, series originality, `receipt.json`, `gate --shot` before the final, `gate` and feedback, `retry-plan` round limit, `calibrate`, `doctor`, the rubric file. |
| `tests/voiceover.test.sh` | Project mode from `lines.json` with `provider_text`, never overwriting, the mlx-audio engines (maya2, rumik, chatterbox) and the aligner with fakes, the engine table override, whisper.cpp alignment on Hindi with a fake, the auto cross-check, the heavy lock, Sarvam text prep. |
| `tests/captions.test.sh` | Phrase captions from word times in the brand look, the active-word highlight, project mode. |
| `tests/music.test.sh` | Finish with fit and loudness, project takes and the `--take` choice. |
| `tests/reel-assemble.test.sh` | Project mode on real ffmpeg: refusal of unapproved shots, cuts conformed to one timeline, -14 LUFS, never overwriting a numbered render, transitions, the word guard and the colour match. |
| `tests/ledger.test.sh` | `kaito-ledger.mjs propose --project` reads `ai_label` from `receipt.json`, else `shots.json`, and sets the disclosure for X and YouTube; LinkedIn prints the reminder. |
| `tests/instagram.test.sh` | `kaito-instagram-publish.mjs propose --project` sets `--disclosure ai` when `ai_label` is true and refuses `--disclosure none`. |
| `tests/reel-pipeline.test.sh` | One project end to end on each module's own fakes, real ffmpeg: `video-script` validate, lint and lines, `voiceover`, `retime`, `art-direction` validate and sheets, `keyframes takes`, `shot-judge still`, `keyframes finish`, `local-video takes` (ltx-mlx and parallax), `shot-judge clip`, `local-video trim`, `reel-assemble` refusing unapproved shots, `shot-judge gate --shot` per shot, `captions`, `music`, `reel-assemble`, `shot-judge final` and the human gate. Checks the contract's files, `shots.json` validity after every writer, verdict and score kept through finishing and trimming, unchanged Bengali text and the receipt's shots, then reruns `retime` and `shot-judge still` alone and finds no file changed. Upscale and publishing are covered by their own suites, not here. |

## Still needs a real run on the 48 GB M5 Max

- `keyframes doctor`, then a takes batch per model: Z-Image Turbo, FLUX 3 Image Klein, Qwen-Image-2.1 and Krea 2. Record seconds and peak memory, and check the Qwen-Image-2.1 sizes.
- `local-video bench`, then a real take on each backend: `h3`, `h3-mlx`, `h3-metal`, `ltx-mlx`, `parallax` and `kenburns`. Replace the memory estimates with the measured numbers.
- The DepthFlow driver `scripts/depthflow_move.py` on a real still, for each move.
- SeedVR2 7B upscale of a 3 s shot, and the 3B fallback.
- The real mlx-vlm judge with the default Qwen3-VL build, then `shot-judge calibrate` on 30 or more labelled takes.
- InsightFace identity against a character sheet, with the `buffalo_l` pack.
- The new voices maya2, rumik and chatterbox, and a listening test against svara.
- whisper.cpp word timing on Bengali and Hindi lines.
- Three reference Reels through the whole chain:
  - a 25 s English product ad with a composited packshot,
  - a 30 s Bengali explainer,
  - a 20 s piece with the same character over five shots.

Final check results are recorded below by the lead.

## Results

Run on 2026-12-12 on the branch, after the integration fixes:

- `tests/run.sh`: 51 suites, every line `PASS`, exit 0. The new or changed suites: `video-script (15)`, `art-direction (7)`, `keyframes (28)`, `localvideo (40)`, `shot-judge (27)`, `ledger (36)`, `instagram (9)`, `engines (16)`, `reel-pipeline (1)`.
- `tests/smoke.sh`: `smoke ok (168 skills)`.
- `helpmekaito/scripts/check-routes.sh`: `routes ok`.
- `node tools/check-layout.mjs`: `layout ok`.
- `node tools/validate-skills.mjs`: `skills ok (249)`.
- `node tools/privacy-scan.mjs`: `privacy ok`.

## Real runs on the 48 GB M5 Max

First pass on 2026-12-12, on the fixture project `tests/fixtures/reel` with real engines.

### Bugs the real runs found, now fixed

- `keyframes takes` wrote no stills. With more than one seed, mflux 0.24 appends `_seed_<n>` to the output name (`cli/parser/parsers.py`), so it saves `still-11_seed_11.png` while the script looked for `still-11.png`. The script now expects the mflux name, and the test fake names files the same way.
- `h3-metal` stopped at once: `h3` compiles `h3_shaders.metal` from the current folder and has no flag for its path. The skill now runs it inside the folder that holds the binary, with absolute paths.
- `h3-mlx` cannot make a first-frame clip on 48 GB. Argus `3fcc9f8` refuses `--low-memory` with `--image`, and the resident path keeps the 62 GB BF16 text encoder loaded. The skill now calls the resident path (`--no-low-memory`), its need is 80 GB (estimate) so it is refused before loading, and `--backend auto` skips any engine whose need is above the Mac's total memory.
- `lipsync` with LTX cut the voice slice to the shot length, but LTX rounds frames up to 8k+1 and refuses audio shorter than the clip (a real a2v run failed on 4.9 s for 121 frames). The slice is now padded with silence to cover every frame.
- A failing engine's error showed only the `/usr/bin/time -l` report. It now shows the engine's own last lines.
- `voiceover --project --engine maya2` (and `rumik`) passed the brief's svara voice `Bengali (Female)`, which both engines refuse. A voice from the brief or `lines.json` now applies only to the engine it was planned for. Another engine uses its own table voice unless `--voice` is given. New test: `test_voiceover_planned_voice_stays_with_its_engine`.

### Measured

| Run | Result |
|---|---|
| `keyframes doctor` | mflux 0.24.0 matches the pin. Every engine is found. `mflux-generate-flux3` reports `--vae-tiling` as ignored. |
| `keyframes takes`, Z-Image Turbo | 864x1536, -q 8: 33.2 s per take, 30.2 GB peak MLX memory. |
| `keyframes takes`, Qwen-Image-2.1 | 928x1664 (the table size works), -q 8: 158.5 s per take, 30.1 GB peak. |
| `keyframes takes`, FLUX.2 klein 4B | 864x1536, -q 8: 11.6 s per take, 13.0 GB peak. |
| `keyframes still`, Qwen-Image-2.1 | The single-still path does not apply the table's `quantize` or sizes: it ran unquantized at 864x1536, 98 s, 34.7 GB peak. Pass `--quantize 8` there. |
| `shot-judge still --all`, Qwen3-VL 8B 4-bit | 6 takes in 80 s. Scores 86 to 100, best take picked. Apple Vision OCR ran. |
| `voiceover --project --align whisper`, Bengali | svara 6.7 s of audio at 2.7 words/s, Maya2 6.9 s at 2.61, rumik 11.4 s at 1.46. whisper.cpp (`ggml-large-v3-turbo`) aligned all 15 words for each. |
| `local-video bench`, kenburns | 0.8 s, 1.05 GB for 5 s at 1080x1920. |
| `local-video bench`, parallax (DepthFlow 1.0.1) | 320.6 s and 2.1 GB on the first run (depth model download), then 1.5 s and 0.5 GB. |
| `local-video bench`, h3-metal (h3.c, SSD streaming) | 817 s and 10.5 GB peak for 5 s at 480x864, 20 steps, with audio. Need lowered from 20 to 14 GB. |
| `local-video bench`, ltx-mlx (LTX-2.3 q8, distilled) | 386 s and 28.2 GB peak for 121 frames at 512x896, with audio. The 30 GB need stays. |
| `local-video bench`, h3 (ComfyUI, GGUF Q5 + Turbo LoRA) | 551 s for 5 s at 480x864, with audio. ComfyUI RSS 11.5 GB (ps misses Metal memory), so the 26 GB need stays. |
| `local-video bench`, h3-mlx | Refused: see the bug above. |
| `local-video upscale`, SeedVR2 | A 3 s 480x864 clip to 960x1728: 7B 393 s, 3B 373 s, both clean. |
| LTX a2v lip sync | 121 frames at 512x896 from a still and 5 s of Bengali speech: 74 s, 30.3 GB peak, mouth moves with the words. |
| MMAudio (MPS) | 5 s of sound for the LTX clip: 815 s on the first run (weights downloaded), 18.7 GB peak. Need raised from 10 to 20 GB. |
| MuseTalk | Not working upstream: the MLX weight download returns 401, converted weights fail to load, and the PyTorch path crashes in `offline_infer.py`. `ltx-mlx` lip sync is the working route. |
| `scripts/depthflow_move.py` | push_in, pull_out, pan_left, pan_right, tilt_up, tilt_down and drift each render 72 frames at 540x960. |

The table now holds these numbers: `memory_gb` for Z-Image Turbo, Qwen-Image-2.1 and FLUX.2 klein 4B in `keyframes.py`, and the parallax (3 GB), h3-metal (14 GB) and h3-mlx (80 GB) needs in `lv_backends.py` and `references/backends.md`.

### Owner's decision: the kept engine set

On 12 Dec 2026 the owner chose the models already on the Mac over the new ones and asked for the space back. Deleted, 314 GB in all (disk use went from 714 GB to 400 GB):

- The MiniMax-H3 FL2VA snapshot and Turbo LoRA (`h3-metal`, `h3-mlx`), LTX-2.3 q8 (`ltx-mlx`, LTX lip sync), Qwen-Image-2.1, SeedVR2 7B, the maya2, rumik and Chatterbox voices, MMAudio, MuseTalk, and the engine checkouts.
- Rebuildable caches (npm, Brave, SwiftPM, Gradle, Homebrew, Puppeteer, Playwright and others), Wan 2.2 and its encoders, moshiko, orpheus and snac, and unused Docker images. `uv cache prune` was skipped: running MCP servers hold the uv lock.

Kept: Z-Image Turbo, FLUX.2 klein 4B, svara, H3 in ComfyUI (GGUF Q5 and Turbo LoRA), SeedVR2 3B (ComfyUI and mflux), ACE-Step, DepthFlow, the Qwen3-VL judge, whisper.cpp and InsightFace.

Script changes for the kept set:

- `keyframes`: every job routes to Z-Image Turbo (people, editorial) or FLUX.2 klein 4B (hero, layout, same-face, product, edit). FLUX.2 klein 4B now also makes plain stills. The FLUX 3, Qwen-Image-2.1 and Krea 2 rows stay for `--model` or the override file. A real run on the new routes made same-face takes that hold the reference face, and product takes from a packshot sheet.
- `local-video`: `upscale` defaults to SeedVR2 3B, and doctor checks the 3B template. `--backend auto` finds only `h3` among the video engines now. The removed engines' code stays and works again if they are reinstalled.
- Lip sync came back with a minimal LTX pack (about 30 GB of the 87.5 GB repo; see `references/backends.md`). `local-video lipsync` on a real shot made a 2.4 s take with speech in 46 s, 29.9 GB peak.

### End to end on 13 Dec 2026

One Reel through the whole chain with real engines and the kept set, on the Bengali fixture project (`tests/fixtures/reel`, 3 shots). Reference images for the sheets were made first: a portrait with Z-Image Turbo (21 s, 13.3 GB) and a packshot with FLUX.2 klein 4B (6 s, 9.5 GB).

| Stage | Result |
|---|---|
| `video-script` validate, lint, lines | ok, script score 100. |
| `voiceover`, svara, whisper.cpp alignment | 6.9 s of Bengali at 2.58 words/s, all words aligned. `retime` set the shots to 2.17, 2.45 and 2.32 s. |
| `art-direction` sheets | `c1` (character) and `packshot` (product). |
| `keyframes takes --n 2` | 6 stills in 71 s on FLUX.2 klein 4B (same-face, hero, product). The face holds across takes, and the pack keeps its label. |
| `shot-judge still --all` | s01 84, s02 87, s03 88, all ship (after the IMG-1 fix below). 15 to 34 s per shot. |
| `keyframes finish --all` | Scaled to 1080x1920 in 1 s. |
| `local-video takes`, s01 on `h3` | First take, 5.2 s, 9 min 41 s: H3 cut to a new shot halfway, and the judge held it (VID-3 drift, VID-14 scene change). Retake from the retry plan (seed 8091, 3 s): 6 min 16 s, judge 100. |
| `local-video takes`, s02 on `parallax` | Judge 100. |
| `local-video trim --auto` | s01 kept 0.67 to 2.83 s, s02 0 to 2.45 s. |
| `reel-assemble` before the gates | Refused: shots not approved. |
| `shot-judge gate` per shot | Approved by the test runner, noted as such. |
| `captions render` | 3 Bengali captions in 3 s (after the Chrome fix below). |
| `music`, ACE-Step in ComfyUI | One 15.8 s bed in 16 s. |
| `reel-assemble` | 1080x1920, 24 fps, 6.96 s, 3 shots, 2 text overlays, 3 captions. -13.9 LUFS, -2.2 dBTP, voice at -16.2 LUFS. 4 s. |
| `shot-judge final` | Score 94, ship. Only EDT-1 failed (shot lengths vary by 0.05, want 0.15): the three lines are close in length. |
| InsightFace identity | Distance 0.23 between the finished s01 still and the `c1` sheet. |

The person's final gate is left for the owner to watch `out/final.mp4`.

Bugs this run found, now fixed:

- `shot-judge` IMG-1 blocked every product shot: OCR read the pack's own label (`LUMEN | FIRST FLUSH | 100 g`) as generated text. On a shot with `visual.product`, words that OCR also reads on the product sheet now pass, and the note names them. New test: `test_product_label_is_not_generated_text`.
- `shot-judge` VID-9 blocked every H3 take: H3 works at 480x864, which is 1.2% off 9:16, and clips allowed only 1%. Clip takes now pass within 2%. Stills keep 1%.
- MuseTalk is removed from `local-video` (backend, `lipsync --engine musetalk`, engine registry, docs and tests): it could not run, see the table above. `ltx-mlx` is the lip sync route.
- `captions render` timed out when Brave was the only full browser: Brave hangs in headless screenshot mode on macOS. The lookup now takes a puppeteer or Playwright headless shell first, then Chrome, Chromium or Edge, and no longer uses Brave.

### Still open

- FLUX 3 Image Klein and Krea 2 Turbo: gated on Hugging Face, so the owner must accept their terms before the takes can run.
- `shot-judge calibrate` on 30 or more labelled takes, the listening test, and the three reference Reels (the Bengali fixture Reel above is a shorter stand-in for the explainer).
