---
name: video-script
description: "Write the script and shot list for a local Reel, Short or vertical ad, stage by stage: brief, research from real audience words, angle and framework by goal, 15 to 20 hooks picked by order-swapped pairwise judging, a native Bengali, Hindi or English draft with sourced claims, a lint and critic pass, then a shot list that drives keyframes and local-video. The script validates the project files, lints the script with stable SCR checks, scores hooks, writes the voiceover lines file and retimes shots to real audio. Use when a Reel needs a script, hooks, a shot list or a storyboard plan before any image, voice or clip is made."
pillars: [entities, voice]
---

# video-script

Brief in, `script.json` and `shots.json` out. The host agent writes every word. `scripts/video_script.py` (Python 3 standard library) checks, measures and transforms the files; it never calls a language model. The file shapes are in [references/contract.md](references/contract.md), shared by every Reel skill.

Run it as `python3 <store>/video-script/scripts/video_script.py <command> --project <dir>`. `<store>` is `~/.kaito/store`.

| Command | What it does |
|---|---|
| `init` | Makes the project folders (`sheets`, `voice`, `takes`, `judge`, `audio`, `captions`, `out`). |
| `validate [--file brief\|research\|script\|shots\|all]` | Checks files against the contract. Exit 1 with one `error:` line per problem. |
| `lint` | Deterministic script and shot checks. Writes `judge/script.json`. Exit 5 when a critical check fails. |
| `hooks` | Prints the hooks as a table and every pair in both orders for judging. |
| `hooks --record FILE` | Reads the judges' winners, writes each hook's `score` (win share) and `top_hooks` (best 3) into `script.json`. |
| `lines` | Writes `lines.json` for `voiceover` from the script: each line's `id`, its shown `text`, and `provider_text` when the engine must read something else. |
| `retime [--parts FILE]` | After `voiceover`, sets each shot's `start_ms` and `duration_ms` from `voice/parts.json`. |
| `similar --against DIR...` | Word 3-gram similarity to earlier projects. Exit 5 above 0.8 (`--limit`). |

Exit codes: 0 ok, 1 error, 2 usage, 5 judged and failed.

## The stages

Stop for the user's yes at four gates: after the brief, after the hooks (they pick 1 of 3), after the script, after the shot list.

### 1. Brief → `brief.json`

Ask for the goal (`reach`, `sends`, `follows`, `conversion`), platform, length, language, audience, offer and call to action. Write the one idea as one sentence. List the real material in `real_anchors` (`packshot`, `footage`, `person`, `voice`); it must not be empty, because a Reel with nothing real in it reads as generated. Run `init`, write the file, run `validate --file brief`. Gate 1.

### 2. Research → `research.json`

Extract only. No copywriting at this stage.

- Read reviews, comments and the transcripts of 5 to 10 top videos in the niche. Copy audience phrases word for word into `phrases`, each with its source URL and kind (`pain`, `desire`, `objection`, `praise`).
- Facts go in `facts` with an id and a source URL. A fact without a source is not a fact.
- Note the niche's hook patterns, its category codes (what every brand in the category shows) and common misconceptions.
- Prefer patterns that recur across independent sources over one striking example.

The method for mining comments is in [social/references/listening.md](../../growth/social/references/listening.md) and [reverse-engineering.md](../../growth/social/references/reverse-engineering.md).

### 3. Angle and framework

Pick the framework from the goal. The table is in [references/frameworks.md](references/frameworks.md): loop for reach, hook-problem-solution-proof-CTA or PAS for conversion, story spine for brand, myth-bust for education. Set `framework` in `script.json`.

### 4. Hooks

Write 15 to 20 hooks that differ in structure (`result`, `contrarian`, `question`, `story`, `number`, `visual`). Each is a triple of visual, spoken line and on-screen text that carries one subject and one question, with the text at most 5 words. It must work muted. Rules and sources: [references/hooks.md](references/hooks.md).

Select by pairwise comparison:

1. `hooks --project <dir>` prints the table and every match-up in both orders.
2. Judge each match-up: the host agent, or subagents, pick the hook that would stop this audience. Swapping the order cancels position bias. For a second opinion from another vendor, run a read-only Codex or other CLI judge as [models.md](../../helpmekaito/references/models.md) describes.
3. Save the winners as a JSON list: either winner ids in printed match order, or `{"a": "h01", "b": "h02", "winner": "h02"}` objects (several judges may add rows; the majority wins through the win share).
4. `hooks --project <dir> --record winners.json` writes scores and `top_hooks`.

Show the top 3 to the user. Gate 2: they pick one, which becomes `chosen_hook`.

### 5. Last line first

Write the last line before the body: the payoff or CTA the hook promised. Set `last_line_written_first: true`. Join beats with "but" or "therefore", never "and then"; each line's `link` says which.

### 6. Draft

- Draft natively in the target language. Never translate an English draft into Bengali or Hindi; write it there. Notes: [references/indic.md](references/indic.md).
- The first line is the chosen hook's spoken line and fits 3 s.
- Use at least one verbatim audience phrase from `research.json`.
- At least two concrete specifics from verified facts. Every `claim` has a `source_ref` that is a fact id.
- One CTA, the last line, in the last 15%.
- Write for the ear: short sentences, numbers as said. The rules are in [voiceover](../voiceover/SKILL.md) section 1 and [narration.md](../hyperframes/references/narration.md). Cut slop with [stop-slop](../../stop-slop/SKILL.md).

### 7. Critic pass

Run `lint`. Fix every failed check. Then score the rubric in [references/rubric.md](references/rubric.md) (1 to 5 per item) and revise any item below 3. At most two loops. Gate 3: show the script.

### 8. Shot list → `shots.json`

Rules in [references/shots.md](references/shots.md). In short: one or more shots per line, a visual change every 2 to 4 s, varied lengths, first frame, last frame and motion written apart, one camera move, each shot independent, subject position and a clean text zone per shot, characters named by visible traits. Pick `visual.type` per shot and set `ai_label`. Optional per shot: `visual.job` (a model route for `keyframes`: people, hero, layout, editorial, product), `visual.stylised` (clearly non-photoreal), `visual.speaks` (a person talks on camera). `validate` checks them; the full list is in [references/contract.md](references/contract.md). Take the look from `art-direction` (`prompts` prints each shot's art-direction block). Run `validate` and `lint`. Gate 4.

### 9. After voiceover

`lines` writes `lines.json` in the project. `text` is the line as shown (captions and `words.json` use it); `provider_text` is added when what the engine reads differs (from the line, else from its shots' `vo.provider_text`). Run `voiceover --project <dir>`: it reads `lines.json`, writes `voice/` and sets `vo.measured_ms`. Then `retime` sets shot timing from real audio and `lint` checks the measured total against the brief within 5%.

## lint checks

Ids are stable. Severity `critical` fails the run (exit 5) and gives `block`.

| Id | Severity | Check |
|---|---|---|
| SCR-1 | critical | Word budget: words at the language's rate plus pauses fit the length (5% over allowed, under 60% is too thin). With `vo.measured_ms` on every spoken shot, measured total within 5%. Rates: [speech-rates.json](references/speech-rates.json), provisional for Bengali and Hindi. |
| SCR-2 | critical | First line has role hook, carries the chosen hook's spoken line and fits 3 s. |
| SCR-3 | critical | Every hook has visual, spoken and text; text at most 5 words. |
| SCR-4 | major | No spoken sentence over 15 words. |
| SCR-5 | major | No banned phrase ([banned-phrases.txt](references/banned-phrases.txt) plus the look's `banned`). |
| SCR-6 | major | At most one "not X, it's Y". |
| SCR-7 | critical | Every claim has a `source_ref` in `research.json`; a line with digits needs a claim. |
| SCR-8 | critical | Exactly one CTA line and it is last. |
| SCR-9 | critical | No vague attribution ("experts say", "studies show") without a source. |
| SCR-10 | major | No em dashes. |
| SCR-11 | critical | Text survives a JSON round trip and NFC unchanged; Indic lines are in native script. |
| SCR-12 | major | Lines link with but or therefore; no "and then". |
| SCR-13 | critical | Every line has a shot and the shares of each line sum to 1. |
| SCR-14 | major | No shot over 4 s unless it is footage. |
| SCR-15 | minor | Shot lengths are not all equal. |
| SCR-16 | major | On-screen text stays up at least characters / 17 seconds. |
| SCR-17 | minor | Generated video at most about a third of runtime when real anchors exist. |
| SCR-18 | critical | `ai_label` is true when a generated shot shows a character, unless the shot has `visual.stylised: true`. |
| SCR-19 | major | `motion` holds no camera move. |

Score: 100 less 30 per failed critical, 10 per major, 4 per minor. Verdict as in the contract's judge file.

## Notes

- Shot checks report "no shots.json yet" until the shot list exists, so `lint` works from stage 7.
- `hooks --record`, `retime` and `lines` rewrite their target file and keep keys they do not know.
- `retime` cuts on each line's clip bounds (`clip_start` to `clip_end`), splits a line across its shots by `share`, keeps the length of shots with no line and shifts the rest. On-screen text keeps its place in the shot. It leaves `vo.measured_ms` to `voiceover`.
- Run `similar` against the brand's earlier projects before shooting a series.
