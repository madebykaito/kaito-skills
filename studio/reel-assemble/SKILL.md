---
name: reel-assemble
description: Assemble vertical short videos from a Reel project (approved shots cut to their planned times on one frame rate, brand on-screen text, one grade, voice, ducked music, clip sound and effects, a -14 LUFS finish, captions burned last) or from a bare list of shots, voiceover parts, timed caption PNGs and music, and check delivery media specs.
pillars: [entities]
---

# Reel assemble

For a brand, resolve the owner with `business` first. Use the voiceover `parts.json` and captions `captions.json` without rewriting them. Requires ffmpeg and ffprobe (`FFMPEG_BIN`, `FFPROBE_BIN`).

## Project mode

```sh
python3 <store>/reel-assemble/scripts/reel-assemble.py --project <dir> [--allow-unapproved] [--preset medium]
python3 <store>/reel-assemble/scripts/media-spec.py check <dir>/out/final.mp4 --target ig-reels
```

What it does, in order:
1. Reads `shots.json`. Every shot must have `status.stage` `approved`; otherwise it refuses with exit 3 and names the shots. `--allow-unapproved` makes a draft cut.

   The one order: judge the takes (`shot-judge still --all`, `clip --all`), finish, trim and upscale them, then the person looks at each shot and `shot-judge gate --project <dir> --shot s01 --verdict ship` approves it. Assemble after every shot is approved. Then `shot-judge final` and the person's `gate` on `out/final.mp4`.
2. Each shot uses `status.clip`, else `status.still`. A still is held, or moved with a Ken Burns zoom or pan when `visual.type` is `kenburns` (the move follows `visual.camera`: `push_in`, `pull_out`, `pan_left`, `pan_right`, `tilt_up`, `tilt_down`). A `text_card` shot with no clip is a plain card in the palette's secondary colour. Paths must stay inside the project.
3. One timeline at the `shots.json` `fps`. Every input is conformed to it (frames dropped or repeated), scaled and cropped to `size`. Each shot starts at `start_ms` and lasts `duration_ms`, rounded to the frame. A clip shorter than its shot holds its last frame.
4. Cuts are hard by default. `transition_in` per shot: `cut`, `fade` (a dip to black, `--dip` seconds each side) or `dissolve` (`--dissolve` seconds, starting at the cut). Transitions do not change the length or the cut times.
5. With `voice/words.json`, a cut that lands inside a spoken word moves to 30 ms before or after it, at most 200 ms. The run prints `cuts_moved=` and `edl.json` keeps the planned time. `--no-word-guard` turns this off.
6. Grade over the whole timeline: a per-shot colour match to `look.json` `grade.reference_still`, then `grade.lut` (a `.cube` file, through `lut3d`), then grain from `grade.grain` (ffmpeg `noise`, strength grain x 100). Nothing soft comes after the grain. `--no-grade` and `--no-match` turn parts off.
7. On-screen text from each shot's `on_screen_text` is drawn by headless Chrome through the `captions` skill, never generated: the look's type family, `heading_px` for a hook or short text and `support_px` otherwise, the palette colours, placed in its `zone` inside `safe_zone` (`top` at `safe_zone.top`, `bottom` ending at `safe_zone.bottom`, `middle` between them; the captions sit below at `caption.y`), shown from `in_ms` to `out_ms`.
8. Audio: `voice/voice.wav`; `audio/bed.wav` looped, ducked under the voice (`--bed-db`); `audio/room.wav` under everything when present (`--room-db`); per shot `audio/<shot_id>.wav` (`--clip-db`), or the clip's own sound only when `audio.keep_clip_audio` is true, so model-made music is dropped; and the shot's `audio.sfx` entries (a path, or `{"file", "at_ms", "gain_db"}`). Every clip sound and effect gets a 30 ms fade in and out at its cut.
9. The mix is measured and then corrected with a second, linear `loudnorm` pass to `--lufs` (-14 LUFS) and `--tp` (-1 dBTP). The finished file is measured with `ebur128` and the run prints `lufs=`, `true_peak=`, `lra=` and `voice_lufs=`.
10. Captions from `captions/captions.json` are burned last, over the grade and the text.
11. Writes `out/final-<n>.mp4` with the next free number, copies it to `out/final.mp4`, and writes `out/edl.json` (and `out/final-<n>.edl.json`): each shot's source, kind, transition, in and out times in the source, start and end on the timeline, planned start, and the sound placed under it; plus the grade, overlay counts and loudness. An earlier numbered render is never overwritten; `out/final.mp4` and `out/edl.json` are fixed names that always hold the latest render.

`--preset` and `--crf` set the x264 encode. `ultrafast` is refused because it drops the High profile the delivery check needs.

The colour match is an approximation: stock ffmpeg has no filter that matches one picture's colour to another. The script measures the mean red, green and blue of the reference still and of each shot (a clip at its middle frame) and scales each channel by the ratio, clamped to 0.6 to 1.6 (`colorchannelmixer`). That matches exposure and white balance on average, not contrast or the colour of shadows and highlights. Check it by eye.

Exit codes: 0 ok, 1 error, 2 usage, 3 refused (shots not approved), 4 ffmpeg, ffprobe, Chrome or the captions skill not found.

## Bare list of shots

```sh
python3 <store>/reel-assemble/scripts/reel-assemble.py --shots clip.mp4 still.png --parts voice/parts.json --captions captions/captions.json --bed music.wav --out reel.mp4
```

This older form loops short shots and the bed, gives each shot an equal slice of the voice, crossfades shots, ducks music under voice and ends at voice duration. `--fade` sets seconds. Prefer project mode for a Reel.

## Delivery check

`media-spec.py check <file> --target ig-reels`. The other targets are `yt-shorts` and `linkedin`. Review the output before proposing it to the ledger. See [specs](references/specs.md).
