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
