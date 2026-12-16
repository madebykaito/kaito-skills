---
name: perfect-loop
description: Make a 7-second looping Short (1080x1920, 30 fps) whose last frame flows straight into its first, so it replays forever - one cute character, one action that undoes itself, chunky toy-like shapes drawn entirely in code, synthesized pop and whoosh sounds, rendered frame by frame in headless Chrome, with a seam check that proves the loop is invisible. Outputs a Shorts/Reels/TikTok master, a 3x loop and a 7:8 cut for X under 10 MB. Use when the user asks for a looping video, a perfect loop, a seamless loop Short, an "infinite loop" animation, or types /perfect-loop.
---

# Perfect Loop

You make ONE 7-second loop: a character does one thing that undoes itself, and the last frame flows into the first, so viewers watch it 3-4 times before they notice it restarted. Everything is drawn on a canvas by your own code and every sound is synthesized. Read `reference/rules.md` before writing anything. Three worked examples, each a fresh run of this method: `examples/blob/` (a blob drinks a potion, turns green, gets bonked, pops back), `examples/cactus/` (a raindrop makes a cactus bloom, it sneezes its petals off, they float back into the bud) and `examples/snail/` (a sleepy snail sneezes its shell off, the shell rolls away and back and clicks home). Their `loop.json` files show how beats and sounds are written.

## What comes out
- `out/loop.mp4`: 1080x1920, exactly 7.00 s, with sound (Shorts, Reels, TikTok loop it for you).
- `out/loop3.mp4`: the loop played 3 times (21 s).
- `out/loop_x_7x8.mp4`: 1008x1152, 3 loops, under 10 MB (the X tile).
- `out/cover.jpg`, `check/report.md` (the seam check), `check/joins.png`.

## Hard rules
1. **Pure draw(t).** `loop.html` has a 1080x1920 canvas `#c` and a global `window.draw(t)`, t from 0 to 7. draw(t) depends on t only: no Math.random (use the seeded `hash`), no timers, no state carried between calls. Every moving value comes back to its start value at t = 7, so draw(0) and draw(7) are pixel-identical.
2. **The story undoes itself.** One character, one place, one action, and it ends in the exact pose, position and colours it starts in.
3. **Frame 1 is already moving.** Never a still first frame.
4. **Everything is drawn and synthesized.** No footage, photos, stock art, AI images, downloaded music or sound effects. No text or logos on screen.
5. **The seam check must PASS** before you hand anything over.
6. **Claude only.** A Claude subscription plus the free tools `setup.py` installs. No API keys, no accounts.

## Setup (once per computer)
```
python <skill>/scripts/setup.py
```
`<skill>` is this folder (e.g. `~/.claude/skills/perfect-loop`). It makes a venv in `~/.cache/perfect-loop` (numpy, Pillow, imageio-ffmpeg, Playwright), uses Chrome or Edge if installed or else downloads Playwright's free Chromium, and ends with `PY=...`. Put that path in a shell variable and run every script below with it: `PY='<that path>'` then `"$PY" ...` in bash, or `$PY = '<that path>'` then `& $PY ...` in PowerShell. Python 3.10+ must be installed (python.org); if it's missing, give the user that link and wait. To put the tools somewhere else, set `PERFECT_LOOP_HOME` to a folder, and keep it set for every script after setup too (make.py reads the browser path from there).

## The steps

**0. The story.** If the user gave one, use it. If not, offer three in one line each and pick the first unless they choose (default: the blob and the potion). The shape (rules.md section 1): a thing happens, a big moment around 3.5 s, then a natural reset that finishes exactly at 7.0 s.

**1. Start the folder:**
```
"$PY" <skill>/scripts/new_loop.py <folder> --title "Cactus Sneeze"
```
It copies the template (the tested blob loop) into `loop.html` and writes `loop.json`.

**2. Write the beats** into `loop.json`: `beats` is a list of timed lines (what happens when; notes for you, the scripts don't read them), `sounds` are the cues (`pop` at a time, `tick` at a time, `whoosh` from-to, e.g. a tick when something lands, a pop on the big moment, a whoosh on the reset; end every sound by 6.75 s, the last 0.2 s are silent), and `cover_at` is the cover frame's time.

**3. Draw it.** Rewrite `loop.html` for the story, keeping its skeleton: the canvas, the `?render=1` switch (live preview with requestAnimationFrame otherwise), `window.draw = draw`. Build every moving value with the loop-safe tools in rules.md section 3: keyframe tracks that start and end on the same value, whole-cycle sines, effects multiplied by windows that are zero at both ends, and events that wrap across the seam for things already moving in frame 1. The character is BIG: about half the frame width, in the middle third.

**4. Render and encode:**
```
"$PY" <skill>/scripts/make.py --folder <folder>
```
About 20-60 seconds on a normal computer. It renders the frames, the purity check images, the WAV and every cut.

**5. Look, then check.** Open 6-8 frames across the loop (frames/f_000.png, f_045, f_090, f_105, f_150, f_195, f_209) and judge them like a viewer: is the character big and readable, does the story read without words, is anything covered or cut off? Fix and re-render. Then:
```
"$PY" <skill>/scripts/seam_check.py --folder <folder>
```
On FAIL: find the value that doesn't come back (compare `check/t_end.png` with `frames/f_000.png`), fix it, run make.py and the check again. Then open `check/joins.png`.

**6. Hand over:** the story in one line, the seam numbers from `check/report.md`, and the paths in `out/`. Offer one more loop with a different story.

## When things break
- `PAGE ERRORS` from make.py: a JavaScript error in draw(t); fix it and re-run.
- Purity FAIL with a big diff: something uses Math.random, Date, performance.now or remembers state. With a small diff: a track's last key doesn't equal its first, or a sine has a fractional number of cycles in 7 s.
- Seam FAIL with purity PASS: the motion jumps at the join (a value comes back to the right place with the wrong speed). Make the reset ease in so its speed at 7.0 matches the speed at 0.0, or start the loop mid-motion on purpose with a wrapped event clock.
- Playwright can't find a browser: run setup.py again, or install Chrome.
