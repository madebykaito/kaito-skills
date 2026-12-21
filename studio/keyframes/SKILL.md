---
name: keyframes
description: "Make stills on this Mac with local mflux models. For a Reel project it drafts several takes per shot from shots.json and look.json, writes a contact sheet, and finishes the take the judge picked at the project size. It routes each shot to one of two kept models (Z-Image Turbo for people and editorial looks, FLUX.2 klein 4B for hero, layout and multi-reference same-face, product or edit stills), writes the prompt in that model's style, strips words that give the AI look, trains a character LoRA, upscales with SeedVR2 and checks the install with doctor. Single stills, same-face stills and a likeness score still work on their own. Not for Higgsfield or Gemini images."
pillars: [entities]
---

# keyframes

Local stills for Reel shots and posts. One script, `scripts/keyframes.py`, Python 3 standard library only. The models run as external mflux programs. Run it as `python3 <store>/keyframes/scripts/keyframes.py <command>`. `<store>` is `~/.kaito/store`.

Install: `uv tool install mflux==0.25.0`, and ffmpeg (`brew install ffmpeg`). Then run `doctor`.

## The project flow: takes, judge, finish

A project folder follows `video-script/references/contract.md`. keyframes reads `shots.json`, `look.json`, `brief.json` and `sheets/`, and writes only `visual.prompt`, `visual.model`, `visual.seed`, `status.takes.still`, `status.still` and `status.stage`.

1. Preview the prompt of a shot. Fix the shot record or the look until the warnings are gone.

   ```
   keyframes.py prompt --project ./reel --shot s01
   ```

2. Draft takes. Every shot whose `visual.type` is `generated_image`, `generated_video`, `parallax` or `kenburns` gets N takes (default `brief.take_budget.still`, else 4) in one engine run.

   ```
   keyframes.py takes --project ./reel                 # every shot that needs a still
   keyframes.py takes --project ./reel --shot s01 --n 6
   ```

   Takes land in `takes/<shot>/still-<n>.png` with a sidecar `still-<n>.json` (model, prompt, seed, size, steps, quantize, references with roles, seconds, peak memory, `ai_generated: true`). A new batch takes the next numbers and never overwrites. `takes/<shot>/contact-<n>.png` tiles every take of the shot, left to right in take order, for the judge and the user.

3. Judge. `shot-judge still --all` looks at the takes and sets `status.still`, `status.verdict` and `status.score` from the best one. Keep 5 to 25% of takes; that is normal.

4. Finish the chosen take at the project size.

   ```
   keyframes.py finish --project ./reel --all                       # each shot's status.still
   keyframes.py finish --project ./reel --shot s01 --take 3 --upscale
   ```

   The default scales and crops the judged pixels to `shots.json` `size`. `--rerender` renders the take again with its seed, prompt and size at the final quantization. The composition stays; fine detail can change. `--upscale` runs SeedVR2 to the project's short edge first. `--grade` adds the look's tone curve, grain and LUT after the resize; leave it off for stills that become video, because the edit grades the whole timeline. The result is `takes/<shot>/final-<k>.png` with `final-<k>.json` (`from_take` names the judged take), and `status.still` and `visual.seed` point to it. `status.verdict` and `status.score` stay as the judge set them, and a later `shot-judge still --all` keeps the finished still while the same take is still the best.

Takes are drafted at the model's own generation size, not smaller. The seed noise depends on the size, so a smaller draft re-rendered larger is a different picture.

Shots route by job. `--job` or `--model` forces one. Without them, a shot's `visual.job` (`people`, `hero`, `layout`, `editorial` or `product`) picks the job, except that a shot with character sheets always goes to `same-face` and a shot with a product sheet to `product`.

| Job | When it is picked | Model | Engine |
|---|---|---|---|
| `people` | A person and no reference sheet | Z-Image Turbo | `mflux-generate-z-image-turbo` |
| `hero` | No person, no reference | FLUX.2 klein 4B | `mflux-generate-flux2` |
| `same-face` | `characters` with sheets | FLUX.2 klein 4B, multi-reference | `mflux-generate-flux2-edit` |
| `product` | `product` with a sheet | FLUX.2 klein 4B, multi-reference | `mflux-generate-flux2-edit` |
| `edit` | Other references | FLUX.2 klein 4B, multi-reference | `mflux-generate-flux2-edit` |
| `layout` | `visual.job` or forced: text and layout heavy | FLUX.2 klein 4B | `mflux-generate-flux2` |
| `editorial` | `visual.job` or forced: editorial ad looks | Z-Image Turbo | `mflux-generate-z-image-turbo` |

The owner keeps only Z-Image Turbo and FLUX.2 klein 4B on the Mac (12 Dec 2026). The FLUX 3 Image Klein, Qwen-Image-2.1 and Krea 2 Turbo rows stay in the table, and `--model` or the override file can pick them, but their first run downloads 16 to 33 GB and FLUX 3 and Krea are gated on Hugging Face.

A missing sheet stops the shot. `--allow-missing-refs` goes on without it and warns that the face or product will not match.

## The model table

`models` prints it; `models --json` prints all fields. Each entry has the binary, the edit binary, the weights repo, steps, guidance, take quantization, final quantization, sizes per aspect, prompt style, whether negative prompts work, and the reference limit.

| Model | Steps | Takes `-q` | Final `-q` | 9:16 size | Negative prompt | References |
|---|---|---|---|---|---|---|
| `z-image-turbo` | 9 | 8 | none | 864x1536 | no | 0 |
| `flux3-image-klein` | 16 | 8 | none | 864x1536 | no (the CLI refuses it) | 10 |
| `qwen-image-2.1` | 40 | 8 | 8 | 928x1664 | no at guidance 1.0 | 0 |
| `krea-2` | 8 | 8 | 8 | 864x1536 | no at guidance 1.0 | 0 |
| `flux2-klein-4b` | 4 | 8 | none | 864x1536 | no (the CLI refuses it) | 10 |

The 48 GB M5 Max gets 8-bit for takes, and full precision for the final where the model fits (Qwen-Image-2.1 peaks near 46 GB unquantized, so it stays at 8). These are starting points. A benchmark changes them in `$KAITO_HOME/keyframes/models.json` without a code change:

```json
{"models": {"z-image-turbo": {"quantize": 4, "steps": 10}}, "jobs": {"hero": "krea-2"}}
```

A new model needs at least `bin`, `repo`, `mflux_model`, `sizes` and `prompt_style`.

## Prompts

`prompt` builds and lints a prompt without generating. With `--project` and `--shot` it shows exactly what `takes` will send.

```
keyframes.py prompt --job people --subject "a woman pours tea into a steel cup" \
  --place "at a cluttered office desk" --light "hard side light from the left with a cast shadow" \
  --camera "35mm lens, Kodak Portra 400" --shot-size medium --position left_third --text-zone top
```

From a shot it takes `first_frame`, `shot_size`, `subject_position`, `text_zone` and the sheets, and from `look.json` the camera line, light, `style_text`, `local_truth` clutter and `banned`. Each model gets its own order and length:

- FLUX 3 Image Klein: framing, subject and action, skin, background, light, one style line, then one sentence per reference image saying what it is for.
- FLUX.2: subject and action first, then style and camera, then context. 30 to 80 words.
- Z-Image Turbo and Qwen-Image-2.1: long and descriptive. Qwen gets the text zone spelled out.
- Krea 2 Turbo: short, with style and composition notes.

Banned words are stripped with a warning: a built-in list (flawless, perfect, stunning, magazine quality, creamy bokeh, masterpiece, 8k and the like) plus the look's `banned`. `--strict` refuses instead (exit 3). Warnings: no place, no light, no action, a staged pose, references the model cannot take, a negative prompt the model ignores, and a length outside the model's range. Never reuse one model's prompt on another. Full rules: [references/prompting.md](references/prompting.md).

## Realism

The AI look comes from perfection words, big catchlights, tidy scenes and staged poses. Ask for skin texture (the builder adds pores, freckles and peach fuzz for people), hard side light with a cast shadow, a reason for the expression, an action instead of a pose, everyday clutter and one specific camera line. Do not gate takes on an aesthetic score; those scorers reward the AI look.

## Characters: sheet, multi-reference, LoRA

1. Make the character sheet `sheets/<id>.png` (art-direction, or a `still`). Only use photos of people who agreed to it.
2. Shots that name the character use the sheet as reference image 1 with the role "the same person: keep the face, hair, skin tone and build". The product sheet gets its own role.
3. When the face drifts across shots, train a LoRA on 10 to 25 varied photos in `sheets/<id>/` (captions as `<photo>.txt` beside each photo are kept):

   ```
   keyframes.py train-lora --project ./reel --character c1 --dry-run   # writes and checks the config
   keyframes.py train-lora --project ./reel --character c1 --rank 16 --epochs 50 --save-every 15
   keyframes.py takes --project ./reel --shot s04 --job people --lora lora/c1/c1-1.safetensors 0.9
   ```

   It writes `lora/<id>/run-<n>/` (data, `train.json`, checkpoints) and copies the last adapter to `lora/<id>/<id>-<n>.safetensors`. Built-in layer targets exist for Z-Image Turbo, from the mflux example config. FLUX.2 klein trains with `--targets FILE`. FLUX 3, Qwen-Image-2.1 and Krea 2 are not trained here. Training takes hours and holds the heavy lock.

## Single stills

These work without a project.

```
keyframes.py still --prompt "a cup of Darjeeling tea on a wooden table at dawn" \
  --style-file brand.md --size reel --seed 1126 --out-dir ./frames --name tea
keyframes.py still --use-job editorial --prompt "..." --size square --out-dir ./frames
keyframes.py same-face --ref ref1.png ref2.png --prompt "She reads at a cafe window" --size portrait --out-dir ./frames
keyframes.py same-face --model flux3-image-klein --ref face.png --ref-role "her face and hair" --prompt "..." --out-dir ./frames
keyframes.py edit --ref face.png "the woman's face and hair" --ref scarf.png "the green scarf she wears" \
  --prompt "She ties the scarf at a bus stop in the rain" --out-dir ./frames
```

- `still` defaults to Z-Image Turbo. `same-face` defaults to FLUX.2 klein 4B (4 steps) and adds "The same person as in the reference image." (`--no-prefix` removes it). `edit` defaults to FLUX.2 klein 4B and labels each reference with its role.
- `--size`: `reel` (1080x1920), `square`, `portrait` (1080x1350), `landscape` (1920x1080) or `WIDTHxHEIGHT`. The model draws at its own size and ffmpeg scales and crops; the model-size copy stays as `<name>.native.png`. `--native` skips ffmpeg.
- `--style-file` appends the first section whose heading names image, visual, photo or style, capped at 900 characters.
- Optional engine flags on every generating command: `--quantize`, `--compute-precision`, `--low-ram`, `--vae-tiling`, `--lora PATH [SCALE]`, `--lock-timeout`.
- Output goes to `--out-dir`, or `$KAITO_HOME/owners/<owner>/studio/<job>/` with `--owner`. `--overwrite` replaces a named output.

`score` prints a dlib likeness distance between references and a candidate (`LIKENESS_PYTHON` must point at a python with dlib; this skill never installs it). Lower is closer: under 0.60 is the same-person line. Look at the image too.

## Doctor

```
keyframes.py doctor          # key=value lines
keyframes.py doctor --json
```

It prints which engines are found, the installed mflux version against the pinned 0.25.0 (with a warning when they differ), whether each engine still accepts the flags this script passes (read from `mflux-capabilities`), which weights are in the Hugging Face cache, ffmpeg, free and total memory, the heavy lock and the job routes. Exit 4 when an engine a job needs is missing.

## Before you run

- One heavy model at a time. Every engine run holds `/tmp/kaito-heavy.lock` (`KAITO_HEAVY_LOCK` overrides it) and waits at most `--lock-timeout` seconds (default `KAITO_LOCK_TIMEOUT`, else 3600), then exits 3 and leaves the other run's lock alone. The lock is a folder made with `mkdir`; the holder writes its pid to `pid` inside and removes both when done, the same protocol as `local-video`, `voiceover`, `music` and `shot-judge`.
- The first run of each model downloads its weights (12 to 33 GB). Say so before a first run.
- A take batch takes minutes. Run it in the background and wait.
- Weight licences: Z-Image Turbo and FLUX.2 klein 4B are Apache-2.0; FLUX.2 klein 9B is non-commercial and refused (exit 3) without `--noncommercial-ok`. The other models are recorded as unchecked. `licenses` lists them.

## Verified against upstream

Read from `mflux-community/mflux` at tag `v.0.25.0` (released 2026-12-18) on 2026-12-21:

- Command names from `pyproject.toml` `[project.scripts]`: every engine above, plus `mflux-train`, `mflux-capabilities`.
- Shared flags from `src/mflux/cli/parser/parsers.py`: `--model`, `--prompt`, `--seed` (several values; `--output` takes `{seed}`), `--width`, `--height`, `--steps`, `--guidance`, `--quantize` (3, 4, 5, 6, 8, 16, bf16, none), `--low-ram`, `--vae-tiling`, `--compute-precision`, `--lora PATH [SCALE]`, `--image-paths`, `--negative-prompt`, `--output`.
- Per command, from each `build_parser`: Krea 2 has no `--compute-precision`; FLUX 3 and FLUX.2 refuse `--negative-prompt`; Z-Image Turbo ignores guidance and negative prompts; FLUX 3 edit takes 1 to 10 references; SeedVR2 takes `--image-path`, `--resolution` (short edge or `2x`), `--softness`, `--seed`.
- Default steps from `src/mflux/cli/defaults/defaults.py`. Repos from `src/mflux/models/common/config/model_config.py`.
- `mflux-train --config FILE [--dry-run]` and the config format from `src/mflux/models/common/training/_example/train.json`.
- Changed in 0.25: without `--quantize` an engine loads the mflux-community pre-quantized repo that fits the Mac's memory (q3 below 16 GB, bf16 from 64 GB), unless the upstream weights are cached. Routes with no quantize level (`final_quantize: null`) can so run quantized on a smaller Mac. Set an explicit level in the override file to pin it.
- Not exposed: Z-Image Turbo has no shift flag. The mflux help says `--compute-precision float16` gains little or nothing on M4 and M5, so it is off by default.
- Not verified: the Qwen-Image-2.1 aspect sizes (taken from the Qwen-Image 1 card), the FLUX.2 reference limit, and the memory estimates. All are in the override file's reach. `doctor` checks the flags on the installed version.

## Exit codes

0 ok, 1 error, 2 usage, 3 refused (a heavy lock that stays busy, licence, or banned words with `--strict`), 4 engine or tool not found.
