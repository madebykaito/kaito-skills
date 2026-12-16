# Reel project contract

Every local Reel skill reads and writes one project folder. This file is the contract between them. `video-script`, `art-direction`, `keyframes`, `local-video`, `voiceover`, `captions`, `music`, `shot-judge` and `reel-assemble` all follow it. Change a field name here first, then in every skill.

## Project folder

Every script takes `--project <dir>`.

| Path | Written by | Holds |
|---|---|---|
| `brief.json` | `video-script` | Goal, platform, length, language, audience, offer, call to action, real anchors |
| `research.json` | `video-script` | Verbatim audience phrases, facts with sources, hook patterns in the niche |
| `script.json` | `video-script` | Hook candidates, the chosen hook, spoken lines |
| `lines.json` | `video-script lines` | The lines `voiceover` reads: id, shown text, `provider_text` when it differs, tone, pause |
| `render/kit.json` | `render-flow pick` | Current local kit name and project story path |
| `storyboard.json` | the agent, checked by `render-flow` | Ordered `scenes` with unique `id`, `line_ids`, `duration_ms`, `visual` and `on_screen_text` |
| `scene/` | the agent | Kit story file and its local assets |
| `render/take-<n>.mp4` and `.json` | `render-flow render` | Whole picture and sidecar with kit, command, render seconds, size, fps, duration and draft flag |
| `render/shots.json`, `render/takes/s01/clip-<n>.mp4`, `render/judge/s01/` | `render-flow`, `shot-judge` | One-shot view for judging the whole take. The original shot list keeps its line timings |
| `look.json` | `art-direction` | Market, audience, palette, type, camera, light, grade, caption style |
| `sheets/<id>.png`, `sheets/<id>.json`, `sheets/look-board.png` | `art-direction` | Character and product sheets (primary image and roles), the look board |
| `shots.json` | `video-script`, then every stage | The shot list. The one file that drives generation |
| `voice/voice.wav`, `voice/parts.json`, `voice/words.json`, `voice/stats.json` | `voiceover` | Voice, line timings, word timings, measured words per second |
| `takes/<shot_id>/still-<n>.png` and `.json` | `keyframes takes` | Draft still takes and sidecars |
| `takes/<shot_id>/contact-<n>.png` | `keyframes takes` | Every still take of the shot tiled, for the judge and the person |
| `takes/<shot_id>/final-<k>.png` and `.json` | `keyframes finish` | The finished still at the project size; `from_take` names the take |
| `takes/<shot_id>/clip-<n>.mp4` and `.json` | `local-video takes`, `lipsync` | Clip takes and sidecars |
| `takes/<shot_id>/kept-<n>.mp4` and `.json` | `local-video trim` | The trimmed clip of take n; `source` names the take |
| `takes/<shot_id>/up-<n>.mp4` and `.json` | `local-video upscale` | The upscaled clip; `source` names the clip it came from |
| `judge/script.json` | `video-script lint` | Script checks SCR-1 to SCR-19 |
| `judge/<shot_id>/<take>.json`, `judge/<shot_id>/clip-<n>.contact.png` | `shot-judge` | Check results and verdicts per take |
| `judge/<shot_id>/history/`, `judge/<shot_id>/retry.json` | `shot-judge` | Earlier judge files, retry rounds |
| `judge/final.json`, `judge/feedback.jsonl` | `shot-judge` | The final's checks; each disagreement between the person and the judge |
| `audio/music/` | `music` | Music takes |
| `audio/bed.wav` | `music` | The chosen, levelled and fitted bed |
| `audio/<shot_id>.wav` | `local-video sound` | Clip sound kept for a shot |
| `audio/room.wav` | the person or the agent | Room tone under the whole cut, optional |
| `captions/` | `captions` | Caption PNGs and `captions.json` |
| `out/final-<n>.mp4`, `out/final-<n>.edl.json` | `reel-assemble` | Every render, numbered |
| `out/final.mp4`, `out/edl.json` | `reel-assemble` | Copies of the latest render and its edit list |
| `out/contact.png` | `shot-judge final` | One frame per shot of the final |
| `receipt.json` | `shot-judge` | What was asked, made, kept and measured, and every human gate |

Paths inside JSON files are relative to the project folder.

## Rules for every script

- Python 3 standard library only. Engines run as external programs.
- Engines are found through an environment variable with a default (`MFLUX_BIN_DIR`, `FFMPEG_BIN`, `FFPROBE_BIN` and one per new engine), so tests can point at fakes. Tests never start a real engine or reach a network.
- Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 4 engine or tool not found, 5 judged and failed.
- Print results as `key=value` lines on stdout. Errors go to stderr as `error: <text>`.
- Never overwrite an output. What that means per kind of file:
  - Takes, finished stills, kept and upscaled clips, contact sheets, look boards and renders get the next free number (`still-<n>`, `final-<k>`, `kept-<n>-2`, `look-board-2.png`, `final-<n>.mp4`).
  - A sheet id that exists is refused (exit 3); pick a new id, because shots name sheets by id.
  - Fixed-name stage outputs (`voice/`, `captions/`, `audio/bed.wav`) are refused with exit 3 unless `--redo`, which moves the old one aside (`voice.prev-<n>/`, `captions.prev-<n>/`, `bed.prev-<n>.wav`) first.
  - Judge files move to `judge/<shot_id>/history/` (or `judge/history/`) before a new one is written.
  - `shots.json`, `script.json` (`hooks --record`), `lines.json`, `judge/script.json` and `receipt.json` are rewritten in place. `out/final.mp4` and `out/edl.json` always copy the latest numbered render.
- One heavy model at a time on the Mac. A heavy run makes the lock folder with `mkdir` at `KAITO_HEAVY_LOCK` (default `/tmp/kaito-heavy.lock`), writes its pid to `pid` inside, and removes both on exit, also on failure. A waiter gives up after its timeout with exit 3 and never removes a lock it does not hold. `local-video` and `music` (through `comfy.py`) take over a lock whose `pid` names a dead process. `keyframes`, `local-video`, `music`, `voiceover` and `shot-judge` all follow this, so they exclude each other.
- Write JSON with `ensure_ascii=False`, two-space indent and a final newline. Write to a temp file in the same folder, then rename.
- Text is never passed through a filter that drops non-ASCII letters or combining marks. Bengali and Hindi must round-trip unchanged.
- Existing commands, flags and outputs keep working. New behaviour is a new subcommand or flag.
- Scripts do not call a language model for writing. The host agent writes; scripts validate, measure and run engines. The one model a script may run for judgement is the local vision judge in `shot-judge`.

## `brief.json`

```json
{
  "version": 1,
  "goal": "sends",
  "platform": "instagram-reels",
  "duration_s": 25,
  "language": "bn-IN",
  "code_mix": "none",
  "audience": "Office workers in Kolkata who drink tea at their desk",
  "feel": "calm, a little proud",
  "offer": "Lumen first flush, 100 g",
  "cta": "Order from the link in bio",
  "one_idea": "Good tea needs three minutes, not thirty seconds",
  "real_anchors": ["packshot"],
  "voice_profile": null,
  "tts": {"engine": "svara", "voice": "Bengali (Female)"},
  "take_budget": {"still": 4, "clip": 2},
  "owner": null
}
```

`goal` is one of `reach`, `sends`, `follows`, `conversion`. `real_anchors` lists what real material exists: `packshot`, `footage`, `person`, `voice`. It must not be empty.

## `research.json`

```json
{
  "version": 1,
  "phrases": [{"text": "...", "source": "https://...", "kind": "pain"}],
  "facts": [{"id": "f1", "text": "...", "source": "https://...", "surprise": 2}],
  "hook_patterns": ["..."],
  "category_codes": ["..."],
  "misconceptions": ["..."]
}
```

`kind` is `pain`, `desire`, `objection` or `praise`. Phrases are copied word for word. A fact without a source is not a fact.

## `script.json`

```json
{
  "version": 1,
  "framework": "hook-problem-solution-proof-cta",
  "hooks": [{"id": "h01", "type": "contrarian", "visual": "...", "spoken": "...", "text": "...", "score": null}],
  "chosen_hook": "h01",
  "lines": [
    {"id": "l01", "role": "hook", "text": "...", "tone": "calm", "pause_after": 0.3, "link": null, "claim": null, "source_ref": null}
  ],
  "last_line_written_first": true
}
```

- `type` is one of `result`, `contrarian`, `question`, `story`, `number`, `visual`.
- `top_hooks` (optional) lists the three best hook ids, written by `video-script hooks --record`.
- `provider_text` (optional, per line) is what the voice engine reads when it differs from `text` (numbers and acronyms written as said).
- `role` is one of `hook`, `setup`, `build`, `proof`, `payoff`, `cta`.
- `link` is `but` or `therefore` and says how the line follows the one before. The first line has `null`.
- `claim` holds a number, statistic or named fact stated in the line. `source_ref` is then a fact id from `research.json`.

## `look.json`

```json
{
  "version": 1,
  "brand": "Lumen Tea",
  "market": {
    "category_codes": ["green hills", "steam close-ups"],
    "deliberate_break": "desk at night instead of a garden",
    "position": {"tier": "premium", "promise": "tea that rewards patience"},
    "local_truth": ["a Kolkata office desk", "steel tiffin", "ceiling fan"]
  },
  "palette": {"dominant": "#F3EDE2", "secondary": "#2F4A3A", "accent": "#C8553D", "neutrals": ["#1E1E1C"]},
  "saturation_max": 0.55,
  "type": {"family": "Hind Siliguri", "heading_px": 96, "support_px": 56},
  "camera": {"line": "35mm lens, Kodak Portra 400, natural grain", "lens_mm": 35},
  "light": {"direction": "left", "quality": "soft window light with a cast shadow"},
  "grade": {"lut": null, "grain": 0.06, "reference_still": null},
  "caption": {"font": "Hind Siliguri", "size_px": 64, "y": 1380, "max_chars_per_line": 42, "max_lines": 2},
  "safe_zone": {"top": 288, "bottom": 1248, "side": 60},
  "style_text": "Soft window light from the left, muted greens and warm paper tones, real desk clutter.",
  "banned": ["flawless", "perfect", "stunning"]
}
```

`type` allows two sizes only. `grain` is 0 to 1. `style_text` is the text appended to still prompts, at most 900 characters. `audience` (optional) is `{"who", "feel", "do"}`.

`safe_zone.top` and `safe_zone.bottom` are y coordinates on the 1080x1920 canvas. Faces and on-screen text sit between them. Captions sit below `safe_zone.bottom`, at `caption.y`. `safe_zone.side` is the margin on each side. `art-direction validate` warns when `caption.y` is above `safe_zone.bottom`, `captions` notes the same, and `reel-assemble` places on-screen text with `top` at `safe_zone.top`, `bottom` ending at `safe_zone.bottom` and `middle` between them. `shot-judge` does not read the safe zone; it checks the shot's `text_zone`.

## `shots.json`

```json
{
  "version": 1,
  "aspect": "9:16",
  "size": [1080, 1920],
  "fps": 24,
  "language": "bn-IN",
  "duration_ms": 25000,
  "ai_label": true,
  "shots": []
}
```

`ai_label` is true when any shot shows a realistic generated person, place or event. The publish skills read it.

### One shot

```json
{
  "id": "s01",
  "role": "hook",
  "line_id": "l01",
  "share": 1.0,
  "start_ms": 0,
  "duration_ms": 2400,
  "vo": {"text": "...", "provider_text": "...", "measured_ms": null},
  "on_screen_text": {"text": "...", "zone": "top", "in_ms": 0, "out_ms": 2400},
  "visual": {
    "type": "generated_video",
    "description": "what the viewer must understand",
    "first_frame": "a static picture, with where the subject sits in the frame",
    "last_frame": null,
    "motion": "subject: ...",
    "camera": "locked",
    "shot_size": "close_up",
    "subject_position": "left_third",
    "text_zone": "top",
    "characters": ["c1"],
    "product": null,
    "references": ["sheets/c1.png"],
    "prompt": null,
    "negative_prompt": null,
    "model": null,
    "seed": null,
    "job": "people",
    "stylised": false,
    "speaks": false
  },
  "audio": {"sfx": ["kettle click"], "room_tone": "quiet office", "keep_clip_audio": false},
  "transition_in": "cut",
  "claim": {"text": null, "source_ref": null},
  "status": {
    "stage": "planned",
    "still": null,
    "clip": null,
    "last_still": null,
    "takes": {"still": [], "clip": []},
    "verdict": null,
    "score": null
  }
}
```

Field rules:

- `id` is `s` and two digits, in order. `role` is one of `hook`, `setup`, `build`, `proof`, `payoff`, `cta`.
- `line_id` names a line in `script.json`, or is `null` for a shot with no speech. Several shots may share one line; `share` is each shot's fraction of that line and the shares of one line sum to 1.
- `start_ms` and `duration_ms` are planned by `video-script` and then set from real audio by `video-script retime`. A shot with `line_id: null` keeps the duration it was given.
- `vo.text` is what is shown. `vo.provider_text` is what the voice engine reads (numbers and acronyms written as said). `vo.measured_ms` is written by `voiceover`.
- `on_screen_text.text` is overlaid in the edit, never generated. `zone` is `top`, `middle` or `bottom`. It may be `null`.
- `visual.type` is one of `generated_video`, `generated_image`, `parallax`, `kenburns`, `footage`, `text_card`.
- `first_frame` and `last_frame` are pictures at rest, with no action in them. `motion` holds only movement of the subject. `camera` is one of `locked`, `handheld`, `push_in`, `pull_out`, `pan_left`, `pan_right`, `tilt_up`, `tilt_down`, `orbit`. One move per shot.
- `shot_size` is one of `extreme_close_up`, `close_up`, `medium`, `wide`, `detail`, `top_down`.
- `subject_position` is one of `left_third`, `right_third`, `center`, `lower_third`, `upper_third`. `text_zone` is the area the still must leave clean, or `null`.
- `characters` and `product` name sheets in `sheets/` (`sheets/<id>.png`). `references` lists reference images for the still.
- `prompt`, `model` and `seed` start as `null`. The generating skill writes what it used.
- `job` (optional) is a routing hint for `keyframes`: `people`, `hero`, `layout`, `editorial` or `product`. `keyframes takes` uses it unless `--job` or `--model` is given; a shot with character sheets still goes to the same-face route.
- `stylised` (optional) is true for a clearly non-photoreal shot (illustration, cartoon, clay). Such a shot does not need `ai_label`: SCR-18 and EDT-7 skip it.
- `speaks` (optional) is true when a person speaks on camera. It decides the lip-sync check (VID-12); without it `shot-judge` guesses from the shot's words.
- `audio.sfx` entries are a project path or `{"file", "at_ms", "gain_db"}`. `audio.room_tone` is a description for the person; the sound itself is `audio/room.wav`.
- `status.stage` moves `planned` → `still` → `clip` → `judged` → `approved`, or to `failed`. A person approves a shot with `shot-judge gate --shot <id> --verdict ship`; `reel-assemble` takes only approved shots.
- `status.still` is the chosen still: a `still-<n>.png` after the judge, a `final-<k>.png` after `keyframes finish`. `status.clip` is the chosen clip: `clip-<n>.mp4` after the judge, `kept-<n>.mp4` after `trim`, `up-<n>.mp4` after `upscale`. `status.last_still` (optional) is the approved last-frame still for a first and last frame clip; `local-video takes` uses it when `--last-still` is not given.
- `status.takes` lists every take path. `status.verdict` is `ship`, `hold` or `block`. `status.score` is 0 to 100. Finishing, trimming and upscaling keep the verdict and score of the take they came from.

### Who writes what

| Skill | Writes in a shot |
|---|---|
| `video-script` | Everything at creation. Later `start_ms`, `duration_ms`, `on_screen_text.in_ms` and `out_ms` (retime), and `shots.duration_ms` |
| `voiceover` | `vo.measured_ms` |
| `keyframes` | `visual.prompt`, `visual.model`, `visual.seed`, `status.takes.still`, `status.still` (`finish`), `status.stage` |
| `local-video` | `status.takes.clip`, `status.clip` (`trim`, `upscale`), `status.stage`; the clip's model goes in the take sidecar |
| `shot-judge` | `status.verdict`, `status.score`, `status.stage`, and sets `status.still` or `status.clip` to the best take (or keeps a finished, trimmed or upscaled file made from it) |
| `reel-assemble` | Nothing in a shot |
| the person (by hand or the agent on their word) | `status.last_still`, and `ai_label` |

A script changes only its own fields and leaves every other key as it found it, including keys it does not know.

## Voice files

`lines.json`, written by `video-script lines` and read by `voiceover --project`:

```json
{"language": "bn-IN", "voice": "Bengali (Female)", "lines": [{"id": "l01", "text": "...", "provider_text": "...", "tone": "calm", "pause_after": 0.3}]}
```

`text` is the line as shown; captions and `words.json` use it. `provider_text` appears only when the engine must read something else.

`voice/parts.json` keeps the format `voiceover` already writes and gains `id` on each line (the script line id). Each line has `clip_start` and `clip_end`, the seconds its clip (speech plus its pause) spans in `voice.wav`. `video-script retime` sets each shot's length from them, and `vo.measured_ms` is the shot's `share` of `clip_end - clip_start`. `voice/words.json`:

```json
{"version": 1, "language": "bn-IN", "words": [{"text": "...", "start": 0.12, "end": 0.41, "line_id": "l01"}]}
```

Times are seconds from the start of `voice.wav`. Words come from the forced aligner (Qwen3-ForcedAligner) where it covers the language, else whisper.cpp, else a fallback that spreads the words over the line by letter count and writes `"aligned": false`. The forced aligner has no Bengali or Hindi, so those lines use whisper.cpp or the marked fallback.

## Take sidecar

Each take has a JSON file beside it with at least: `shot_id`, `kind` (`still` or `clip`), `model`, `prompt`, `seed`, `size`, `seconds`, `peak_gb` when known, `ai_generated: true`, and for a clip `fps`, `frames` and `trim` (`start`, `end` in seconds of the kept window, `null` until `trim` runs). `final-<k>.json` adds `from_take`; `kept-<n>.json` and `up-<n>.json` add `source`.

Draft takes are made at the model's own generation size (864x1536 for most still models, the backend's working size for clips), never smaller. Seed noise depends on the size, so a draft is finished by scaling it, re-rendering it at that same size with its seed, or upscaling it; it is never re-rendered at another size. `shot-judge` passes a draft whose aspect matches `shots.json` `size`; a finished still and the final cut must be the exact size.

## Judge file

```json
{
  "version": 1,
  "rubric": "1",
  "target": "takes/s01/still-2.png",
  "kind": "still",
  "checks": [
    {"id": "IMG-1", "type": "mechanical", "pass": true, "severity": "critical", "value": 0, "note": "no text found"}
  ],
  "score": 86,
  "verdict": "ship"
}
```

- `kind` is `still`, `clip`, `script` or `final`.
- `target` is the judged file. A gate on a finished, trimmed or upscaled file compares with the judge file of the take it came from.
- `type` is `mechanical`, `vision`, `identity` or `human`.
- `severity` is `critical`, `major` or `minor`. Any failed critical check gives `block`.
- `verdict`: `ship` at 75 or more with no failed critical check, `hold` from 50 to 74, `block` below 50 or on a failed critical check.
- Rule ids are stable: `IMG-n`, `VID-n`, `SCR-n`, `AUD-n`, `EDT-n`. The rubric file is `shot-judge/references/rubric.json`.

## `receipt.json`

```json
{
  "version": 1,
  "asked": "one line from the brief",
  "stages": [{"name": "stills", "seconds": 412, "peak_gb": 14.2}],
  "shots": [{"id": "s01", "model": "...", "seed": 7, "takes_made": 4, "take_kept": "takes/s01/still-2.png", "score": 86}],
  "final": {"path": "out/final.mp4", "duration_s": 25.0, "lufs": -14.1, "verdict": "ship"},
  "ai_label": true,
  "gates": [{"at": "...", "target": "takes/s01/kept-1.mp4", "verdict": "ship", "judge_verdict": "ship", "note": "..."}]
}
```

`instagram-publish` and `social-publish` take `--project <dir>`: when `receipt.json` (else `shots.json`) has `ai_label: true`, the post is proposed with the platform's AI label (`--disclosure ai`; X and YouTube also need `settings.made_with_ai`). LinkedIn has no AI label in its API, so the run prints `ai_label=true` and the agent tells the person to switch the label on by hand.

## The order of a run

1. `video-script`: brief, research, hooks, script, `lint`, the person approves the script. Then `art-direction` (look, board, sheets) and the shot list in `shots.json`.
2. `video-script lines`, `voiceover --project`, `video-script retime`, `video-script lint` again with measured audio.
3. `keyframes takes`, `shot-judge still --all`, `keyframes finish --all`.
4. `local-video takes`, `shot-judge clip --all`, `local-video trim`, `local-video upscale` (clips judged `ship`).
5. The person looks at each shot; `shot-judge gate --shot <id> --verdict ship` approves it.
6. `captions --project`, `music --project`, then `reel-assemble --project`.
7. `shot-judge final`, then the person's `shot-judge gate` on the final, then publish with the AI label.

Each stage reads only files that earlier stages wrote, so one stage can be run again alone; it changes only its own outputs and its own fields in `shots.json`.

## Outside services

Generation is local. The only cloud engine is Sarvam for voice, with the owner's consent as today. No cloud image or video fallback is wired in.
