---
name: captions
description: Make a caption track for a video as transparent PNGs drawn by headless Chrome so Bengali, Hindi and other Indic conjuncts shape correctly. Builds phrase captions from aligned word times with line breaks, reading speed and an optional active-word highlight in the brand look, or times them from a voiceover parts JSON, with an ffmpeg overlay filter and a concat list. Works on a Reel project folder. Also transcribes existing video with whisper.cpp. Use for captions, subtitles, burned-in text, "transcribe this video".
pillars: [entities]
---

# Captions

Two jobs: draw captions from timed lines, or get timed lines out of a video that already has speech.

## Render a caption track

```bash
python3 <store>/captions/scripts/captions.py render --parts <dir>/parts.json --out-dir <dir>/captions
```

Input is the `parts.json` from `voiceover`, or the `transcript.json` from `transcribe` below. Each line needs `text`, `start` and `end` in seconds. A line may carry `caption` to show different text from what is spoken.

Why Chrome: ffmpeg's text filters do not shape Indic scripts, so conjuncts such as ক্ষ, ন্দ্র and স্ত্র break apart. Chrome's text engine joins them. Always look at one frame before a long render.

Output in `--out-dir`:
- `cap00.png` and on: 1080 px wide, transparent, one per caption (default box 1080x360).
- `blank.png`: the same size, empty.
- `captions.json`: each caption with `text`, `start`, `end`, `file`.
- `concat.txt`: an ffconcat list of the whole track, `blank.png` in the gaps. `-f concat -i concat.txt` gives a timed caption stream.
- `overlay.filter` and `overlay.args`: an ffmpeg overlay chain and its `-i` inputs.

Use the overlay chain like this, with the video as input 0:

```bash
ffmpeg -i video.mp4 $(tr '\n' ' ' < captions/overlay.args) -filter_complex "$(cat captions/overlay.filter)" -map "[vout]" -map 0:a out.mp4
```

Paths with spaces break that shell expansion; build the argument list in code instead. If the other skill already has more inputs, pass `--first-input N` (the ffmpeg index of the first PNG) and `--base-label` (the label to overlay on, default `0:v`). The last label is `[vout]`.

Options: `--y` top of the caption box in the frame (default 1380, for 1080x1920), `--height`, `--font-size`, `--font-family` (a CSS stack; the default lists Noto Sans and macOS Indic fonts), `--color`, `--stroke`, `--max-words N` to split long lines into timed chunks, `--lead` to shift all times, `--test-text` to render one test frame from a string.

Text fills the box width and wraps only when the next word does not fit.

Chrome is found at `CHROME`, then a headless shell from puppeteer or Playwright (made for screenshots), then Google Chrome, Chromium or Edge. Brave is not used: it hangs in headless screenshot mode on macOS. Missing: exit 4 with how to fix it.

## Captions from word times

```bash
python3 <store>/captions/scripts/captions.py render --project <dir> [--highlight] [--redo]
python3 <store>/captions/scripts/captions.py render --parts parts.json --words words.json --look look.json --out-dir <dir>
```

With `--words` (the `words.json` from `voiceover`) each caption is a phrase built from the aligned word times, not from a split of the line:
- A phrase ends at a sentence end (`।`, `.`, `?`, `!`), at a comma once the phrase is more than half a line, at a pause of 0.6 s or more (`--pause-split`), at the end of a script line, or when the next word would not fit.
- Lines hold at most `max_chars_per_line` characters (42 by default, Netflix's figure for Hindi) and at most `max_lines` (2). Length is counted in grapheme clusters, so a conjunct such as ক্ষ or श्र counts once. Lines break only between words: no word, conjunct or vowel sign is ever split.
- Breaks are bottom-heavy: the upper line is never longer than the lower one when such a break exists.
- A caption starts at its first word and stays at least `--min-dur` (0.8 s) and long enough for `--cps` (17 characters a second, the mobile default; Netflix allows up to 22). It ends `--gap` (0.08 s) before the next caption when there is room. The run prints `cps_over=` for captions that still read too fast; shorten those lines.
- `--highlight` draws one PNG per word: the whole phrase with the spoken word in the accent colour. Every word state is a normal caption entry, so the overlay chain is unchanged.
- When `words.json` says `"aligned": false` the times are estimates; the run prints `aligned=false`.

Style comes from `look.json` when given: `caption.font` (else `type.family`) ahead of the Indic fallback fonts, `caption.size_px`, `caption.y`, the lightest palette colour for the text, the darkest for the outline, `palette.accent` for the highlight, and `safe_zone.side` as the side margin. The box height follows the size and line count. Flags still win over the look, and without a look the old defaults stay. `safe_zone.top` and `safe_zone.bottom` bound the band where faces and on-screen text sit; captions sit below it. If the box starts above `safe_zone.bottom` or runs past the frame, the run prints a note and keeps `caption.y`. Avoid preset caption looks (bouncing word-by-word "Hormozi" styles); they read as templates. Use the brand type.

`--project <dir>` reads `voice/parts.json`, `voice/words.json` when present and `look.json`, and writes `captions/` in the project. An existing track is refused (exit 3); `--redo` moves it to `captions.prev-<n>/` first.

## Transcribe existing video

```bash
python3 <store>/captions/scripts/captions.py transcribe --video in.mp4 --out-dir <dir> [--model <ggml file>] [--lang auto]
```

Uses whisper.cpp: `whisper-cli` on PATH, or `WHISPER_CPP` set to the binary or its folder, and a ggml model from `--model` or `WHISPER_MODEL`. Writes `transcript.json` (the same shape as `parts.json`, `file` is null) and `whisper.srt`. Feed `transcript.json` to `render` to re-caption a video.

Not installed: exit 4 with install steps. The script never installs it. Small models misread Indic languages; use `small` or larger and read the result before burning it in.

Exit codes: 0 ok, 1 error, 2 usage, 3 refused (output exists), 4 Chrome, whisper.cpp or model not found.
