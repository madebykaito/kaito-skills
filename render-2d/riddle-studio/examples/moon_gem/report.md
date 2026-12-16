# QA report: moon_gem

Overall: **LOOK** (LOOK = open the named pictures and judge; FAIL = fix and render again)

| check | result | detail |
|---|---|---|
| moon_gem_9x16.mp4 | PASS | 1080x1920, 30 fps, 40.20 s, 28.41 MB |
| moon_gem_9x16.mp4 loudness | PASS | -12.7 LUFS, true peak -2.3 dBFS (want -12 +-1, peak <= -1) |
| moon_gem_x_7x8.mp4 | PASS | 1008x1152, 30 fps, 40.20 s, 9.14 MB (cap 10 MB) |
| moon_gem_x_7x8.mp4 loudness | PASS | -14.7 LUFS, true peak -4.3 dBFS (want -14 +-1, peak <= -1) |
| length and pace | PASS | 40.2 s, 102 words, 152 words a minute (the format: 40-62 s, 100-170 words, 120-160 wpm with the pause beat) |
| line 1 | PASS | starts at 0.05 s, 12 words: "You have one minute to find out who stole the moon gem."; title card: Can you solve the / stolen moon gem riddle? (the format opens on the stakes, said over the title, from 0.0 s) |
| caption chunks | PASS | 37 chunks |
| frame count | PASS | 1206 frames, the plan has 1206 |
| dark frames | LOOK | near black at [3.4, 3.43, 23.97, 24.0] s (fine only if planned) |
| single-frame flicker | PASS | none |
| big jumps | PASS | 32 at planned cuts; unplanned (t, size): none |
| nothing holds still | PASS | longest frozen stretch 0.10 s |
| a new picture per chunk | LOOK | 16 of 37 chunks start on nearly the same picture as the one before: 0.9 s "to find out", 1.5 s "who stole", 2.0 s "the moon gem.", 4.6 s "took it.", 5.9 s "always lies.", 7.2 s "The other two" |
| z-fighting | PASS | hottest spot flips 0.9 grey levels a frame (3.6x the noise) at x 47%, y 68%: open qa/zfight.jpg |
| contact sheets | LOOK | 80 tiles in qa/sheet_1..7.jpg: open every sheet, write one line per tile in qa/tiles.md |
