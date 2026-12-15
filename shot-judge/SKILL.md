---
name: shot-judge
description: "Judge what the local Reel chain generated before anyone posts it: mechanical checks with ffmpeg and OCR, a local vision model (mlx-vlm with a Qwen3-VL build) asking a fixed rubric, a face check against the character sheet, then a person decides. Judges still takes, clip takes and the final cut, picks the best take, writes judge files, the contact sheet and receipt.json, plans retries and records the human verdict. Use after keyframes, after local-video and after reel-assemble in a Reel project, or when asked whether a generated image or video looks like AI slop. Not for prose (stop-slop) or script lint (video-script)."
pillars: [entities]
---

# shot-judge

The quality gate of the Reel project. Machine checks run first, then a local vision model with a fixed rubric, then a person. The judge screens. It does not replace the person.

One script, `scripts/shot_judge.py`, Python 3 standard library only. Run it as `python3 <store>/shot-judge/scripts/shot_judge.py <command>`. `<store>` is `~/.kaito/store`. It follows the project contract in `video-script/references/contract.md`.

| Command | When to run it |
|---|---|
| `still --project DIR --shot s01 --all` | After `keyframes` made still takes for a shot. |
| `clip --project DIR --shot s01 --all` | After `local-video` made clip takes for a shot. |
| `final --project DIR [--against OLD_DIR ...]` | After `reel-assemble` wrote `out/final.mp4`. |
| `gate --project DIR --shot s01 --verdict ship\|hold\|block --note "..."` | After the person has looked at one shot's chosen take. `ship` approves the shot for assembly. |
| `gate --project DIR --verdict ship\|hold\|block --note "..."` | After the person has looked at the final. |
| `retry-plan --project DIR --shot s01` | When no take of a shot passes. |
| `doctor [--json]` | Before the first run, and when a check says skipped. |
| `calibrate --labels FILE --project DIR` | On the owner's Mac, after labelling 30 or more takes. |

`--take N` judges one take instead of all. A take already judged is read from its judge file; pass `--rejudge` to run it again (the old file moves to `judge/<shot>/history/`).

## What it writes

- `judge/<shot>/still-<n>.json` and `judge/<shot>/clip-<n>.json`: every check with pass, severity, value and a note, then the score and verdict.
- `judge/<shot>/clip-<n>.contact.png`: the frames the vision model saw.
- With `--all`: `status.still` or `status.clip` set to the best passing take, plus `status.score`, `status.verdict` and `status.stage` (`judged`) in `shots.json`. Every other key stays as it was. When the shot already points at a file made from that same best take (a finished `final-<k>.png`, a trimmed `kept-<n>.mp4` or an upscaled `up-<n>.mp4`, traced through `from_take` or `source` in its sidecar), that file stays chosen, and an approved shot stays approved.
- `final`: `judge/final.json`, `out/contact.png` (one frame per shot) and `receipt.json` (what was asked, models, seeds, takes made and kept, scores, stage seconds, loudness, AI label, generated share of runtime).
- `gate`: the person's decision in `receipt.json` (`gates`). With `--shot` or a take `--target`, `ship` sets that file as `status.still` or `status.clip`, `status.verdict` to `ship` and `status.stage` to `approved`. The judge file compared is the one of the take the file was made from. When the person disagrees with the judge, a line in `judge/feedback.jsonl`.

Sizes: a draft take is made at the model's own generation size (864x1536 for most still models). IMG-6 and VID-9 pass a take whose aspect matches `shots.json` `size`; finishing, upscaling or the edit scales it. A finished `final-<k>.png` and the final cut must be the exact size.

## Reading a verdict

- Score: the weighted share of checks that passed, 0 to 100. Skipped and not-applicable checks do not count.
- `ship`: 75 or more and no failed critical check.
- `hold`: 50 to 74, or a critical check was skipped (no OCR, no vision model, no face engine). A person must look.
- `block`: under 50, or any failed critical check.
- A take passes when it is not `block`. `still` and `clip` exit 5 when no take passes. `final` exits 5 on block.

The rules, their weights and what each one means are in [references/rules.md](references/rules.md). The machine-readable rubric is `references/rubric.json`.

## Retry rule

When a shot has no passing take, run `retry-plan`. It reads the failed checks of the latest take and prints a new seed, prompt hints and negatives mapped from the rule ids, a saturation target when IMG-3 failed, and a different model on the third round. Make one new take with that plan, then judge again.

Three rounds per shot at most. After the third, `retry-plan` prints `action=ask_user` and exits 5. Stop and show the person the contact sheet and the failed checks. If the judge itself gave no usable answer, `retry-plan` prints `action=rejudge` and does not count a round.

## The order of a Reel

1. `keyframes takes`, then `still --all` for each shot. `keyframes finish --all` finishes each chosen still.
2. `local-video takes` for each moving shot, then `clip --all`, then `local-video trim` (it takes the chosen take) and `local-video upscale` for clips judged `ship`.
3. The person looks at each shot's contact sheet and chosen take, and you record each answer with `gate --shot s01 --verdict ...`. Only approved shots go into the edit; `reel-assemble --project` refuses the others.
4. `voiceover`, `captions` and `music` (any time after the script), then `reel-assemble --project`.
5. `final`, then the person watches the cut and you record it with `gate --verdict ...`.
6. Publish with the AI label when `ai_label` is true (`instagram-publish` or `social-publish` with `--project`).

## Human gate

The person decides. Before `gate`:

1. Show `out/contact.png` (or the take, or the clip contact sheet).
2. List the failed and skipped checks from the judge file in plain words.
3. Point at the human-only rules: the voice has breaths and varied cadence, no model-invented music, the b-roll fits the line, the captions are not a stock preset.
4. Ask for ship, hold or block and a short note. Record it with `gate`. Do not record a verdict the person did not give.

Never ship a generated customer, reviewer or testimonial person. Check `ai_label` is true before publishing realistic generated material; Instagram, YouTube and TikTok limit unlabelled realistic AI content. EDT-7 counts every generated shot except those with `visual.stylised: true` (clearly non-photoreal). VID-12 (lip sync) runs when `visual.speaks` is true; without the key it is guessed from the shot's words.

## Limits of the vision judge

- Vision models are weak at spotting artifacts and agree poorly with people on the best takes. A `ship` from the model means nothing obvious was found, not that the take is good.
- The model only sees sampled frames. Clips are sampled where motion is highest, then evenly, about two frames per second, at most 16.
- An unreadable answer is retried once, then counted as a failure. It is never a pass.
- Aesthetic and reward scorers (HPS, ImageReward, LAION aesthetic) prefer over-saturated, conventionally pretty images. They are not used and must not become a gate.
- Thresholds are starting values. Calibrate them on labelled takes, see [references/calibration.md](references/calibration.md).

## Engines

All engines are external programs found through env vars, so they can be swapped and tested. `doctor` reports each one.

| Env var | Default | Used for |
|---|---|---|
| `FFMPEG_BIN`, `FFPROBE_BIN` | `ffmpeg`, `ffprobe` on PATH | All mechanical checks (signalstats, cropdetect, blackdetect, freezedetect, tblend, ebur128, scene select, tile). |
| `OCR_BIN` | `xcrun swift scripts/ocr.swift` (macOS Vision), then `tesseract` | IMG-1, generated text. Missing OCR is a skipped check, not a pass. |
| `JUDGE_PYTHON` | `python3` | A python with `mlx-vlm` installed. Runs `python -m mlx_vlm.generate --model M --max-tokens N --temperature 0.0 --prompt P --image IMG...`. |
| `JUDGE_MODEL` | `mlx-community/Qwen3-VL-8B-Instruct-4bit` | The MLX vision model id or local path. Pick the build after benchmarking. |
| `JUDGE_MAX_TOKENS`, `JUDGE_TIMEOUT` | 800, 900 s | Vision call limits. |
| `IDENTITY_PYTHON` | none | A python with `insightface`, `onnxruntime`, `opencv-python`, `numpy`. Runs `scripts/identity.py` with the `buffalo_l` pack. |
| `LIKENESS_PYTHON` | none | Fallback face check through `keyframes score` (dlib). |
| `JUDGE_THRESHOLDS` | none | A thresholds file from `calibrate --out`. `~/.kaito/shot-judge/thresholds.json` is read too. |
| `KAITO_HEAVY_LOCK`, `JUDGE_LOCK_TIMEOUT` | `/tmp/kaito-heavy.lock`, 900 s | The vision and face runs hold the shared heavy lock (a folder made with `mkdir`, with the holder's `pid` inside). A lock still busy after the timeout exits 3. |

Setting up the judge (this skill never installs anything):

```
uv venv ~/.venvs/judge && uv pip install --python ~/.venvs/judge/bin/python mlx-vlm
export JUDGE_PYTHON=~/.venvs/judge/bin/python
uv venv ~/.venvs/identity && uv pip install --python ~/.venvs/identity/bin/python insightface onnxruntime opencv-python-headless numpy
export IDENTITY_PYTHON=~/.venvs/identity/bin/python
```

The first vision run downloads the model to the Hugging Face cache, and the first face check downloads `buffalo_l` to `~/.insightface`. Say so before a first run. One heavy model at a time.
