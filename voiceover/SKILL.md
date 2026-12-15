---
name: voiceover
description: Turn a script into a spoken voiceover for a Reel, Short, ad or explainer. Rewrites the script for the ear, then makes one TTS request per line (svara-TTS, Maya2, rumik-oss, Chatterbox, Indic Parler-TTS or Sarvam), trims, fades the joins, levels to -16 LUFS in two passes and writes voice.wav at 48 kHz, timed parts, word timings and measured words per second. Works on a Reel project folder. Bengali, Hindi, English and other Indian languages. Use for voiceover, narration, TTS, "read this script aloud".
pillars: [entities, voice]
---

# Voiceover

Script in, `voice.wav` and a timed `parts.json` out. The parts JSON is what `captions` and the reel assembler read, so the timing is real: it comes from the length of each rendered line.

## 1. Rewrite for the ear first

The agent does this before any TTS call. Written copy sounds stiff when read aloud.

- One idea per line. Keep a line under about 12 words; the engines drift and hang on long ones.
- Short sentences. Split at the comma if you would take a breath there.
- Spell numbers and symbols the way they are said: "₹499" becomes "four hundred and ninety-nine rupees", "20%" becomes "twenty percent", "24/7" becomes "all day, every day". In Bengali or Hindi write the number words in that script.
- No abbreviations, hashtags, emoji, URLs or brackets. Say "dot com" only if the brand wants it said.
- Write in the script of the language. Keep one language per line; a brand name in Latin letters is fine if the engine handles it, otherwise spell it phonetically.
- One tone per line: `neutral`, `warm`, `excited`, `calm` or `serious`. If a line needs two, split it.
- `pause_after` is the silence after the line in seconds. Use 0.2 inside a thought, 0.4 to 0.6 before a turn or the call to action.
- Read the result out loud in your head. Cut anything you would stumble on.

Show the rewritten lines to the user when they own the wording, and wait for a yes before spending render time.

## 2. Lines file

```json
{
  "language": "bn-IN",
  "voice": "Bengali (Female)",
  "lines": [
    {"text": "...", "tone": "calm", "pause_after": 0.4},
    {"text": "...", "tone": "warm", "pause_after": 0.3}
  ]
}
```

`language` is a BCP-47 code (`bn-IN`, `en-IN`, `hi-IN`). `voice` is optional. A line may carry `id` (kept in `parts.json`), `provider_text` (what the engine reads when it differs from the shown text) and `language`.

## 3. Run

```bash
python3 <store>/voiceover/scripts/voiceover.py --lines lines.json --out-dir <dir> [--engine svara|parler|sarvam] [--owner <id>]
```

Output folder: `voice.wav` (48 kHz mono, -16 LUFS), `parts.json`, `words.json`, `stats.json`, `lines/lineNN.wav`. With an owner, the folder is `$KAITO_HOME/owners/<id>/studio/<job>/`.

### Project mode

```bash
python3 <store>/voiceover/scripts/voiceover.py --project <dir> [--engine NAME] [--align auto|mlx|whisper|none] [--redo]
```

Reads `lines.json` (from `video-script lines`) or else `script.json`; every line needs an `id`. A line's spoken text is its `provider_text`, else the shots' `vo.provider_text` joined in order, else its text. Engine and voice default to `brief.json` `tts`, the language to the lines, `shots.json` or the brief. Writes `voice/voice.wav`, `voice/parts.json`, `voice/words.json` and `voice/stats.json`, then sets `vo.measured_ms` on each shot of `shots.json`: its `share` of its line's clip (`clip_end - clip_start`), in ms. No other key in `shots.json` changes. An existing `voice/` is refused (exit 3); `--redo` moves it to `voice.prev-<n>/` first.

In project mode pauses are nudged so the joins do not sound metronomic: a little longer after a sentence end, a little shorter after a comma, and a fixed small jitter per line id. `parts.json` keeps the planned value as `pause_planned`. `--even-pauses` turns this off; `--vary-pauses` turns it on outside a project.

Engines:

| Engine | What | Needs |
|---|---|---|
| `svara` (default) | svara-TTS v1 through mlx-audio. Local, free, Apache-2.0. No tone input: tone becomes pace. | `SVARA_PYTHON` (default `~/AI-Tools/tts/mlx/bin/python`), model `kenpath/svara-tts-v1` in the Hugging Face cache |
| `maya2` | Maya2 Native (`maya-research/maya2-native`) through mlx-audio. 11 Indic languages and English, 20 voices (default `Ahana`). Tone becomes pace. | `MLX_AUDIO_PYTHON` (else `SVARA_PYTHON`) with a current mlx-audio |
| `rumik` | rumik-oss 1 (`rumik-ai/rumik-oss-1-mlx-8bit`) through mlx-audio. 22 Indic languages and English, voices `Ira`, `Aisha`, `Siya`, `Zoya`. Tone and language go in the delivery description. | as `maya2` |
| `chatterbox` | Chatterbox multilingual v3 (`mlx-community/chatterbox-multilingual-v3`) through mlx-audio. 23 languages including Hindi, not Bengali. Tone sets `--exaggeration`. | as `maya2` |
| `parler` | Indic Parler-TTS. Local. Tone becomes the voice description. | `PARLER_HOME` or `PARLER_PYTHON` (default `~/AI-Tools/tts/parler`) with `parler_tts`, and the model `ai4bharat/indic-parler-tts` in the Hugging Face cache (set `PARLER_MODEL` for another) |
| `sarvam` | Sarvam Bulbul. Cloud: the script text leaves the machine. | `--owner`, key file `~/.config/sarvam/<owner>.env` with `SARVAM_API_KEY=`, and the owner's consent |

The engine list is a table in the script. `$KAITO_HOME/voice/engines.json` overrides a row or adds an mlx-audio row after a listening test, for example `{"engines": {"rumik": {"voice": "Siya"}, "house": {"kind": "mlx", "model": "org/model", "tone": "tempo"}}}`. `--list-engines` prints the table in use. Sarvam stays a cloud engine whatever the file says.

Rules:
- The script takes the heavy-model lock (`/tmp/kaito-heavy.lock`, or `KAITO_HEAVY_LOCK`) itself for local engines and local aligners, waits up to `--lock-timeout` seconds (default 1800), refuses with exit 3 after that, and removes the lock on exit, also on failure.
- Do not put emotion tags such as `<happy>` in the text. They made svara hang, so the script strips them. svara and Maya2 get tone as pace (calm 0.96, serious 0.98, excited 1.05). Pick `rumik`, `chatterbox`, `parler` or `sarvam` when tone must change the delivery.
- Joins get a 12 ms fade in and a 25 ms fade out on the speech, so two lines never click where they meet. Real breaths are not synthesised.
- Sarvam needs consent. If `business/scripts/kaito-engines.mjs` is installed, the script runs its `consent` check for the owner. Without that tool it refuses unless `--cloud-ok`, which you pass only when the owner has agreed in this conversation. Never print or log the key.
- One request per line keeps each line's tone and lets one bad line be redone alone.
- Exit codes: 0 ok, 1 error, 2 usage, 3 consent needed or refused (lock busy, output exists), 4 engine or ffmpeg not found.

### Sarvam text

Before a Sarvam request the script prepares the line the way Sarvam's Bulbul guidance asks. Only punctuation and spaces change; letters and vowel signs pass through untouched.
- A full stop after Indic letters becomes the danda `।`.
- The ellipsis (`…`, `...`) becomes a comma, which gives a short pause.
- Text over the 2,500 character limit is split only at sentence ends (`SARVAM_MAX_CHARS` changes the limit).
- `enable_preprocessing` is on, so write numbers as printed. `language_code` is the line's language; `--sarvam-numerals en-IN` sends another code when the numerals should be read in that language.
- No SSML.

Write Indic words in their own script and English words in Latin script. The script does not transliterate.

## 4. Word timings

`--align` picks how `words.json` is timed. The default is `auto` in project mode and `none` otherwise.
- `mlx`: Qwen3-ForcedAligner (`mlx-community/Qwen3-ForcedAligner-0.6B-8bit`, `ALIGN_MODEL` to change) through mlx-audio's Python entry point `mlx_audio.stt.load(...).generate(audio=, text=, language=)`. Its README lists Chinese, Cantonese, English, German, Spanish, French, Italian, Portuguese, Russian, Korean and Japanese. It has no Bengali or Hindi, so those lines skip it.
- `whisper`: whisper.cpp word timestamps (`whisper-cli -ml 1 -sow -oj`, one word per segment) on each line clip. Needs `WHISPER_CPP` or `whisper-cli` on PATH, and `WHISPER_MODEL`.
- `auto`: the aligner when it covers the language, whisper.cpp as the cross-check (`cross_check_ms` in `words.json`) and the fallback, and then the honest fallback.
- The fallback spreads a line's words over its speech by letter count and writes `"aligned": false`, so `captions` and the edit know the times are estimates.

The script's words are placed on the heard words by letter position, so `words.json` always holds the script text exactly, Bengali and Hindi included.

```json
{"version": 1, "language": "bn-IN", "aligned": true, "aligner": "whisper.cpp",
 "words": [{"text": "...", "start": 0.12, "end": 0.41, "line_id": "l01"}]}
```

## 5. Measured rate

`stats.json` holds each line's words, speech seconds and words per second, and the totals per language. Each run also adds its totals to `$KAITO_HOME/voice/rates.json` per language and engine, so scripts can be fitted to measured audio. No published words-per-second figure exists for Bengali or Hindi TTS; use this file. The run prints `wps_<language>=`.

## 6. parts.json

```json
{
  "version": 1,
  "engine": "svara",
  "language": "bn-IN",
  "sample_rate": 48000,
  "lufs": -16.0,
  "voice": "voice.wav",
  "duration": 11.4,
  "lines": [
    {"index": 0, "id": "l01", "text": "...", "tone": "calm", "start": 0.12, "end": 2.31, "pause_after": 0.4,
     "clip_start": 0.0, "clip_end": 2.71, "file": "lines/line00.wav", "duration": 2.71, "aligned": false}
  ]
}
```

`start` and `end` are when the speech is heard in `voice.wav`: use them for captions. `clip_start` and `clip_end` bound the whole line clip (a short breath before the speech, the pause after it): use them to cut shots, since one clip's `clip_end` is the next clip's `clip_start` and `duration` is their difference. Paths are relative to the folder holding `parts.json`. The line durations add up to the length of `voice.wav`.

Next: `captions` to burn the lines in, or the reel assembler to cut shots to them.

## Checked upstream (December 2026)

- mlx-audio TTS CLI (`Neywa-Labs/mlx-audio`, `mlx_audio/tts/generate.py`): `--model`, `--text`, `--voice`, `--lang_code`, `--instruct`, `--exaggeration`, `--output_path`, `--file_prefix`, `--audio_format`, `--join_audio` (writes `<prefix>.wav`; without it `<prefix>_000.wav`).
- Model ids and options from the mlx-audio README and model code: Maya2 Native (`lang_code` as, bn, en, gu, hi, kn, ml, mr, or, pa, ta, te; default voice Ahana), rumik-oss 1 (`instruct` is the delivery description, voices Ira, Aisha, Siya, Zoya), Chatterbox v3 (`lang_code` from its 23-language list, `exaggeration`), Qwen3-ForcedAligner (Python `load(...).generate(audio, text, language)` returning items with `text`, `start_time`, `end_time`).
- whisper.cpp `whisper-cli` 1.9: `-ml`, `-sow`, `-oj`, `-l`, `-of`.
- Sarvam text-to-speech: `enable_preprocessing`, `language_code`, `pitch` -0.5 to 0.5, `pace` 0.5 to 2, `loudness`, 2,500 character limit, models `bulbul:v3` and `bulbul:v4-flash`.

Not run on real models here: the new engines, the aligner and whisper on real speech need a listening test on the 48 GB Mac before they become defaults.
