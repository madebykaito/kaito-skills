# What real creators measure like

The targets for every AI UGC video. Measured on 13 real creators talking to an iPhone front camera (TikToks, 46 to 97 s each, 330K to 5.7M views): word timestamps from ElevenLabs Scribe, voice measured on ElevenLabs Audio Isolation (music removed), face and head from MediaPipe on every frame.
Numbers are min / median / max across the 13 unless it says otherwise.

## Speech
| | real |
|---|---|
| words per minute, first 12 s | 188 / 238 / 299 |
| words per minute, whole video | 175 / 257 / 299 |
| syllables per second | 3.7 / 4.9 / 6.5 |
| gap inside a phrase (median) | 0.04 / 0.06 / 0.06 s |
| pause at a comma (median) | 0.04 / 0.11 / 0.34 s |
| pause at a sentence end (median) | 0.10 / 0.22 / 0.63 s |
| longest pause in the first 12 s | 0.18 / 0.40 / 0.86 s |
| share of time in pauses | 3% / 8% / 25% |
| first word starts at | 0.00 / 0.14 / 0.44 s |
| video ends after the last word | 0.03 / 0.17 / 0.47 s |
| jump cuts per 10 s | 1.3 to 2.7 in 11 of 13 (the cuts are how the pauses got that short) |
| pitch range, music removed | 4.9 / 6.8 / 10.1 semitones |
| stressed vs unstressed syllables | 10.0 / 13.5 / 16.9 dB |
| consonants vs vowels | -26.5 / -14.9 / -10.8 dB |
| um / uh | zero in all 13 |

Plain rules from it:
1. Fast: about 250 words per minute. Small words last about 0.10 s, content words about 0.23 s.
2. Sentences run into each other. A full stop is 0.10 to 0.30 s. A comma about 0.10 s. One slightly longer breath per 6 to 10 s is normal.
3. The first word is out by about 0.15 s. No settling in. The video ends about 0.2 s after the last word.
4. There is never digital silence: a faint noise floor sits under the voice the whole time.
5. "And" is the top sentence opener. "Literally", "just", "like" show up in most videos.

## Word by word (13 creators, first 30 s each, 1,534 words)
| Word kind | stressed | louder | higher | nod | notes |
|---|---|---|---|---|---|
| the key words of the topic | 62% | +3.9 dB | -0.2 st | 3.7 deg | stressed by LOUDNESS, not pitch |
| emotional words (love, saved, deserve...) | 63% | +3.2 dB | +0.8 st | 4.8 deg | the biggest nods |
| call to action (share, send, app...) | 49% | +4.1 dB | -0.2 st | 3.9 deg | the loudest. Pitch falls inside the word |
| references and numbers | 46% | +1.8 dB | +0.8 st | 4.2 deg | the most head movement (reading) |
| last word of a sentence | 19% | -1.6 dB | -0.7 st | 4.0 deg | settles 2.1 st UNDER its phrase |
| small words (the, to, that...) | 22% | -2.6 dB | +0.1 st | 2.1 deg | 0.10 s long, the mouth stays small |

What comes out of it:
- **Emphasis is in the voice.** Loudness jumps 5.8 dB (SD) between words, pitch 2.3 semitones. Nods follow stress (3.4 deg on stressed words vs 2.4).
- **The face mostly holds still.** Brows barely move between stressed and unstressed words (0.11 vs 0.10). One big expression change about every 2 s (0.54 per second), 0.18 change per word. AI takes change 2.5 to 5x more often.
- **The mouth opens on stressed words only** (jaw 0.24) and stays small on small words (0.14). AI over-opens on small words (0.17 to 0.33).
- **Statements fall.** 70% of real sentence ends sit under their phrase, by about 2.1 semitones on average.

## Face and head
| | real |
|---|---|
| mouth opening, average (0 to 1) | 0.02 / 0.11 / 0.21 |
| lips follow the voice (0 to 1) | 0.01 / 0.21 / 0.43 |
| sound vs lips | within about 50 ms |
| head tilt spread | 1.2 / 3.4 / 8.1 deg |
| blinks per minute | 4 / 28 / 60 |
| eyebrow raises per 10 s | 0 / 2.7 / 10 |
| smile, average (0 to 1) | 0.00 / 0.12 / 0.31 |
| nods per 10 s | 9 to 14 |
| hands | low, mostly out of the frame |

## Picture (after a TikTok-style re-encode)
| | real median |
|---|---|
| eye detail / face detail / sharpening halo | 0.33 / 0.35 / 0.15 |
| local contrast | 15.8 / 22.1 / 25.8 (min / median / max) |
| saturation | 12.5 |
| grain dark / mid / bright | 0.13 / 0.23 / 0.33 |
| camera motion per frame | 0.56 px |
The iPhone filter (iphone-filter.md) puts an AI clip inside these ranges.

## How to measure your video
- Sentence ends: `python3 scripts/talking/endpitch.py <voice.wav> <scribe.json>` (end_vs_phrase_st, real about -2.1).
- Head tilt, eyes, word check, audio events: `python3 scripts/talking/check_takes.py <project> --face-model face_landmarker.task`.
- Jump cuts per 10 s and speed: printed by `build.py`.
- Loudness: `ffmpeg -i final.mp4 -af ebur128=peak=true -f null -` (target -14 LUFS, true peak under -1.5 dB).
- Pitch range: measure on the voice stem (`work/voice.wav`), never on a mix with music.
