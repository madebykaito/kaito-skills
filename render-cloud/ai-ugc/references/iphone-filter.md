# The iPhone filter (picture + sound)

`scripts/iphone/iphone_pass.py` makes an AI clip look and sound filmed on an iPhone front camera. It was matched to 13 real iPhone creator videos: after the pass, every measured value sat inside the real creators' range.

```
python3 scripts/iphone/iphone_pass.py in.mp4 out.mp4 [--seed N] [--no-video] [--no-audio] [--motion 1.0] [--keep] [--info run.json]
```
About 5 s of work per second of video. All settings are at the top of the file (PIC and MIC).
On a Mac the camera step uses Apple's own HEVC encoder (the same family as the iPhone). Elsewhere it falls back to libx265.

## When to run it
- Run it **once over the whole finished video**: hook text, cards and the app demo included. Parts that skip the filter look different from the rest.
- **Never twice** on the same picture: the grain and the sharpening halo double. If a layer was already passed, re-run from the unfiltered render with `--no-audio` and put the already-passed sound back:
  `ffmpeg -i pic.mp4 -i passed.mp4 -map 0:v -map 1:a -c copy out.mp4`
- `finish.py` already does it in the right order: the mic model on the voice stem, then the picture pass once over the composed frame.

## Picture, in camera order
Careful sharpen of the 720p source after upscaling (no AI upscaler and no halo). 1.2% barrel distortion + 1.6% zoom. Hand-held micro-motion (about 0.75 px typical, 2.2 px max, `--motion 2` for more, `--motion 0` for a tripod). A 7% vignette. Smart-HDR style tone (lifted shadows, softened bright parts, local contrast). Slightly warm, saturation +8%, a little more redness in skin. Phone-style edge sharpening. Grain heavier in the shadows plus a little colour grain. A HEVC camera encode at 7 Mbps. Delivered as H.264 9 Mbps, 1080x1920, 30 fps.

## Sound
A steady noise floor 57 dB under the voice (so pauses are never digital silence), an 80 Hz low cut, +1.5 dB presence at 5 kHz (set `presence_db` to 0 if "s" and "t" sound too bright), a roll-off above 7 kHz and a cut above 12 kHz, a slow phone-style gain (up to 2.5 dB, too slow to flatten stressed syllables), -14 LUFS.
No reverb. No room. Nothing moves in time, so the lips stay in sync.
If the voice sounds flat after it, lower `agc_slope` in MIC. A peak-raising low cut once shaved stressed syllables. The script uses a zero-phase version that does not.
