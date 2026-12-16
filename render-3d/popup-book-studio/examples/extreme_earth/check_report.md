# check report: EXTREME EARTH: PASS

936 frames per cut, 31.20 s, 6 spreads, pages turn right-to-left.

| result | check | measured |
|---|---|---|
| PASS | 9x16 frames on disk | 936 of 936 |
| PASS | 9x16 no black frames | 936 frames looked at |
| PASS | 9x16 no blank frames |  |
| PASS | 9x16 no frozen frames |  |
| PASS | 9x16 no one-frame flicker, whole picture | largest step - skip -0.47 (ratio 0.44) at frame 839; a fault needs over 4.0 and a ratio over 1.4 |
| PASS | 9x16 no one-frame flicker in a part of the picture (standing spreads) | 329 frames, 48 tiles each: largest 0.43 at frame 692 (limit 1.0) |
| PASS | 9x16 the book opens in the first second | frame 0 against frame 30: 62.9 grey levels (over 6.0) |
| PASS | 7x8 frames on disk | 936 of 936 |
| PASS | 7x8 no black frames | 936 frames looked at |
| PASS | 7x8 no blank frames |  |
| PASS | 7x8 no frozen frames |  |
| PASS | 7x8 no one-frame flicker, whole picture | largest step - skip -0.43 (ratio 0.48) at frame 839; a fault needs over 4.0 and a ratio over 1.4 |
| PASS | 7x8 no one-frame flicker in a part of the picture (standing spreads) | 329 frames, 48 tiles each: largest -0.06 at frame 259 (limit 1.0) |
| PASS | 7x8 the book opens in the first second | frame 0 against frame 30: 63.8 grey levels (over 6.0) |
| PASS | extreme_earth_9x16.mp4 is 1080x1920, 30 fps, H.264 yuv420p | h264 (High) (avc1 / 0x31637661), yuv420p(tv, bt709, progressive), 1080x1920, 8948 kb/s, 30 fps, 30 tbr, 15360  |
| PASS | extreme_earth_9x16.mp4 colour tags: TV range, bt709 |  |
| PASS | extreme_earth_9x16.mp4 length | 936 frames, 31.20 s (the film is 936 frames, 31.20 s) |
| PASS | extreme_earth_9x16.mp4 has stereo AAC sound | aac (LC) (mp4a / 0x6134706D), 48000 Hz, stereo, fltp, 198 kb/s (default) |
| NOTE | extreme_earth_9x16.mp4 size | 35707115 bytes = 35.71 MB |
| PASS | extreme_earth_9x16.mp4 decodes to the rendered frames | mean difference 2.89 of 255 (worst 3.37), brightness shift +0.27, luma 19..255 |
| PASS | extreme_earth_x_7x8.mp4 is 1008x1152, 30 fps, H.264 yuv420p | h264 (High) (avc1 / 0x31637661), yuv420p(tv, bt709, progressive), 1008x1152, 2300 kb/s, 30 fps, 30 tbr, 15360  |
| PASS | extreme_earth_x_7x8.mp4 colour tags: TV range, bt709 |  |
| PASS | extreme_earth_x_7x8.mp4 length | 936 frames, 31.20 s (the film is 936 frames, 31.20 s) |
| PASS | extreme_earth_x_7x8.mp4 has stereo AAC sound | aac (LC) (mp4a / 0x6134706D), 48000 Hz, stereo, fltp, 134 kb/s (default) |
| PASS | extreme_earth_x_7x8.mp4 is under 10 MB | 9530019 bytes = 9.53 MB |
| PASS | extreme_earth_x_7x8.mp4 decodes to the rendered frames | mean difference 3.88 of 255 (worst 4.68), brightness shift +0.43, luma 0..255 |
| PASS | sound length | 31.200 s (the film is 31.200 s) |
| PASS | sound loudness | -14.00 LUFS integrated (target -14) |
| PASS | sound true peak | -1.29 dBTP (at most -1) |
| PASS | sound is not clipped | 0 clipped samples |
| PASS | no silent second | quietest second -19 dBFS, loudest -16 dBFS |
| PASS | left and right are balanced | left is -0.55 dB against right |
| PASS | a paper swish inside every page turn | weakest: page turn 5, 38.2 dB over the film's median in the 5-12 kHz band (7 turns) |
| PASS | a pop when every landmark stands up | weakest: The Dead Sea, 9.6 dB over the half second before (6 pops) |
| PASS | extreme_earth_9x16.mp4 sound read back | -14.04 LUFS, 31.20 s, sample peak -1.87 dBFS |
| PASS | extreme_earth_x_7x8.mp4 sound read back | -14.03 LUFS, 31.20 s, sample peak -1.50 dBFS |
| PASS | cover picture 9x16 | out/extreme_earth_cover_9x16.jpg |
| PASS | cover picture 7x8 | out/extreme_earth_cover_7x8.jpg |

Sheets to look at (the numbers above cannot see a wrong picture):
- `check/every_0.5s_9x16.png`, `check/every_0.5s_7x8.png`: a frame every half second
- `check/range_0_60_9x16.png`: the first 2 seconds
- `check/range_*_9x16.png`: the first page turn and the last 2.8 seconds

Not checked by anyone: how it sounds. The levels and the positions of the sounds are measured; nobody has listened.
