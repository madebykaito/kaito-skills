# Worked examples

Each folder holds the `loop.html` (the drawing code), the `loop.json` (length, sound cues, cover time) and the `seam_report.md` from its run. To render one again: copy the folder somewhere, then run `PY <skill>/scripts/make.py --folder <copy>` and `PY <skill>/scripts/seam_check.py --folder <copy>`.

- **blob/**: a coral blob drinks a glowing potion, turns green, gets bonked by a falling block, pops back to coral with a ring of sparkles, and hiccups the potion back onto the floor. Big moment (the bonk) at 3.5 s, pop at 5.0 s, reset whoosh 5.95-6.9 s. Seam 2.78 against steps of 2.41 / 1.88 beside it: PASS (the loop starts mid-motion on purpose).
- **cactus/**: a raindrop falls on a little cactus (it's already falling in frame 1), a pink flower blooms, the cactus sneezes at 3.5 s and the petals fly off, then float back into the bud by 6.45 s. Tick at 1.0 s, pop at 3.5 s, whoosh 5.25-6.5 s. Seam 0.21 against a median step of 0.53: PASS.
- **snail/**: a sleepy snail gets a dandelion fluff on its nose, sneezes at 3.5 s so hard its shell pops off, the shell rolls down into a dip and back up the slope, and the tail flicks it home at 6.45 s. Made from this kit's README alone in an empty folder. Seam 0.10 against a median step of 0.40: PASS on the first check.
