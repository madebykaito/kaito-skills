---
name: popup-book-studio
description: Make a paper pop-up book Short about any subject (26 to 41 s, 1080x1920, 30 fps, plus a 1008x1152 cut for X under 10 MB, a cover picture and sound) - a book lies on a wooden table, its cover opens, and 5 to 8 places or things fan open out of the spine as cut-paper layers with each page turn (like a real side-bound pop-up book), each with a hand-lettered tag carrying one checked fact. Every frame is drawn in code (three.js + canvas) and rendered on the CPU in headless Chrome; the music box, page swishes and pops are synthesized. Use when the user asks for a pop-up book video, a paper pop-up Short, "a pop-up book about X", or types /popup-book-studio.
---

# Pop-up Book Studio

You make ONE film: a paper pop-up book about the user's subject. The engine (the table, the book, the page turns, the way every scene opens sideways out of the spine with its page, the camera, the paper plane that flies through every spread, the sound, the encode and the checks) is finished and tested. Your work is the book itself: the facts, `book.json`, and the paper art of each spread, drawn with the toolkit in `reference/art_guide.md`.

Read these three before you write anything:
- `reference/look.md`: what the film looks like, in words, with our own stills in `reference/look/`.
- `reference/art_guide.md`: `book.json`, the drawing toolkit, where things sit in the frame.
- `reference/gotchas.md`: what two full runs got wrong first.

The tested example is the 7 Wonders book in `starter/` (copied into every book folder as `example/`). Copy its patterns, not its landmarks. A second whole book, made by a fresh session from this skill alone, is in `examples/extreme_earth/` (`examples/README.md` says what each of its spreads is good to copy from: an underwater cut-through, a night scene, a waterfall, hooded people).

## What comes out
- `out/<slug>_9x16.mp4`: 1080x1920, 30 fps, with sound (Shorts, Reels, TikTok).
- `out/<slug>_x_7x8.mp4`: 1008x1152, under 10 MB (X). It is rendered on its own with its own camera framing, not cropped.
- `out/<slug>_cover_9x16.jpg`, `out/<slug>_cover_7x8.jpg`: the cover pictures.
- `stills/contact_sheet_9x16.png`: the cover and every spread on one sheet.
- `sources.md`: every fact with its links. `check/report.md`: the checks.

Length = 0.05 + 4.8 x spreads + 2.35 s: 5 spreads 26.4 s, 6 spreads 31.2 s, 7 spreads 36.0 s, 8 spreads 40.8 s.

## Hard rules
1. **Everything is drawn or synthesized.** No photos, downloaded textures, pictures, 3D models, fonts, music or sound effects. No AI images or AI video. No logos or brands. No real person's face or likeness (people are tiny paper figures without faces).
2. **Every fact on a page is checked.** One fact with a number per spread. You open at least two independent sources for it, write them into `sources.md`, and put the number on the tag exactly as the sources give it. What you cannot verify stays out: pick another fact.
3. **At most two questions up front** (step 1). Then you work until the stills are ready.
4. **Stills before the render.** You show the contact sheet and the fact list and wait for a go. The full render takes 25 to 60 minutes of CPU.
5. **The checks must pass** (`check/report.md`) and you must have looked at the check sheets yourself before you call the film done. Say plainly what nobody verified: nobody has listened to the sound.
6. **Claude only.** A Claude subscription plus the free tools `setup.py` installs. No API keys, no accounts, no paid services.
7. **Leave `engine/` alone** unless a check fails for a reason that is in the engine. A new book is `book.json` + `art/` + `sources.md`.
8. **One render at a time.** It uses most of the CPU. Before `render` or `all`, make sure no other heavy job (another render, a video encode) is running on this computer; if one is, wait or ask.

## Setup (once per computer)
Run it after the user has answered step 1, not before: nothing is installed until they have said what they want.
If `~/.cache/popup-book-studio/tools.json` already exists, setup has been done on this computer: `PY` is the `python` path written in that file and you skip the install.
```
python <skill>/scripts/setup.py
```
`<skill>` is this folder (for example `~/.claude/skills/popup-book-studio`). Python 3.10+ must be installed (python.org); if it is missing, give the user that link and wait.
It makes a Python environment in `~/.cache/popup-book-studio` with numpy, Pillow, imageio-ffmpeg (its own ffmpeg) and Playwright (about 300 MB), then picks the browser that draws the frames: Google Chrome or Microsoft Edge if one is installed and passes a WebGL test, else it downloads Playwright's Chromium (about 290 MB more). three.js ships inside this skill. It ends with `PY=<path>`: run every script below with that Python.
- bash: `PY='<that path>'`, then `"$PY" ...`
- PowerShell: `$PY = '<that path>'`, then `& $PY ...`

To use a browser you already have, run `python <skill>/scripts/setup.py --browser "<path to Chrome, Chromium or Edge>"`. It still runs the WebGL test on it.

**A 3 second draft** proves the whole chain (frames, sound, encode) without the 25 to 60 minute render. From a book folder made with `new_book.py <folder> --starter`:
```
"$PY" engine/make.py render --fmt 9x16 --frames 0-89 --workers 2
"$PY" engine/make.py sound
"$PY" engine/make.py encode --fmt 9x16
```
`encode` writes the sound for the whole book, so the mp4 holds 3 s of picture and 36 s of audio. Cut it with `ffmpeg -i out/7_wonders_9x16.mp4 -t 3 -c copy out/draft.mp4`.

If a download fails, setup says exactly what is missing. Offline it still works when the packages are already there and Chrome or Edge is installed. To keep the tools somewhere else set `POPUP_BOOK_HOME` to a folder, and keep it set for every later command.

## The steps

**1. Ask, once.** Before anything is installed or written. Ask only what the request has not already told you, in one message, then wait:
- the theme and its 5 to 8 spreads (places or things). If they gave a theme but no list, propose the 6 or 7 spreads you would make, one line each, with 3 or 4 spares, and ask for a yes or a swap. If they gave no theme or say "you pick", pitch 3 themes in one line each and take the first unless they choose;
- a short title for the cover (1 to 3 words; a number first works well: "7 WONDERS"). Offer one or two.

In the same message tell them: everything is free and installs itself (the list in Setup), nothing needs an account or a key, the film renders on the CPU (about half an hour on a desktop computer), and you will show stills and the facts with their sources before that render.

**2. Set up and start the folder.** Run the setup above if it has not been done. Then make the book folder (the current folder if it holds nothing but hidden folders, else a new sub-folder):
```
"$PY" <skill>/scripts/new_book.py <folder> --title "EXTREME EARTH"
cd <folder>
"$PY" engine/make.py doctor
```
`doctor` draws one small still of the example book (about 20 s). Open `check/doctor/still_01_*.png`: a paper Great Wall means the whole toolchain works. From here on every command runs from the book folder.

**3. The facts first.** For each spread find ONE surprising, true fact with a number that a 12-year-old would repeat. Open at least two independent sources per fact and read the sentence yourself. Write `sources.md` as you go, one `## N. Name` section per spread, in book order:
- the tag fact as it will be printed;
- each source: who, the page title, `(read)` if you opened the page or `(search excerpt)` if it refused and you only saw a search result's excerpt, the sentence quoted, and the link on its own line;
- a note saying what the number counts, and what you left out because only one source had it.

Put the date you read the pages (YYYY-MM-DD) at the top. If sources disagree, use the wording all of them support ("over 1 km" when they say 1.0 to 1.2 km). If your own sum is on the tag ("more than halfway around the Earth"), show the sum and source both numbers. Never round a number up.

**4. Plan the book in `book.json`.** One entry per spread: `name`, `fact`, `tag` (the name plus 2 or 3 short lines, one of them `"big": true` with the number), `colors` (its own 4 or 5 colour families, plus `tag`: the tag's accent), `ground`, and `layers` from back to front (8 to 14, the sky card first, exactly one with `"landmark": true`). `reference/art_guide.md` has every field. Give each spread a sky piece of its own (a turning sun, a moon and stars, a rainbow, mist, a storm cloud) so no two spreads look alike. Then:
```
"$PY" engine/make.py plan
```
It reads `book.json`, `art/` and `sources.md` and fails on anything that would break later: a missing art function, layers out of order or closer than 3 mm, a tag number that is not in that spread's sources, fewer than two source sites. Fix every FAIL line. (It will fail on missing art until you have drawn it; that is expected.)

Tell the user the spread list with each fact and its sources in a few lines as part of your running commentary, without stopping or asking anything: they can correct you while you draw. (They see the full list again with the stills.)

**5. Draw one spread at a time.** One file per spread in `art/` (`01_everest.js`, ...), one function per layer, and a line for the file in `art/index.js`. For each spread:
1. Draw the landmark first, as its outline. It must be recognisable in one second from the silhouette alone.
2. Add the layers behind it (sky card, far shapes) and in front of it (near ground, then plants, animals and tiny people on the layers nearest the lens).
3. Render it and look:
```
"$PY" engine/make.py still 3
```
writes `stills/9x16/still_03_*.png` and `stills/7x8/still_03_*.png` at full size, at the moment the tag is readable (about 20 s; spreads you have not drawn yet show as grey placeholders, so you can plan the whole book in `book.json` first). Open BOTH. Check: the landmark reads at thumbnail size; nothing important is hidden behind the tag or cut by the frame in either cut; every layer is visible (a layer fully hidden behind the next one is wasted); there is depth (things overlap from back to front); the paper plane does not cover what makes the landmark recognisable in the 7:8 still (set its height with `"plane": {"y78": ...}`, 7 to 19: over the landmark's top or in front of its foot, see the art guide); the tag text is not squeezed.
4. Fix and render again until the still is good. Then the next spread.

Page errors (a typo in an art file) are printed by the command with the file and line.

**6. The cover.** Write `art/cover.js` with `ART.cover_scene`: the book's landmarks in miniature in the cover's arched window (simple silhouettes). The title comes from `book.json` `cover.lines`.

**7. Stills and scan, then STOP.**
```
"$PY" engine/make.py stills
"$PY" engine/make.py scan
```
`stills` renders the cover and every spread in both cuts and builds `stills/contact_sheet_9x16.png` and `stills/contact_sheet_7x8.png`. `scan` draws the whole film small, a picture every half second, into `check/scan_9x16.png` and `check/scan_7x8.png` (about 2 minutes): look for a spread that opens wrong, a plane crossing a face, an empty moment. To look closely at a moment of a page turn: `"$PY" engine/make.py still --times 5.2,5.5` draws those seconds at full size into `check/moments_9x16/` and `check/moments_7x8/`. Look at every tile of all four sheets and fix what is off.

Then show the user the two contact sheets and the fact list (each fact, its number, its two sources) and **wait for a go or for notes**. Apply notes, rebuild the sheets, show them again.

**8. Render, sound, encode, check.** After the go (and rule 8):
```
"$PY" engine/make.py all
```
Run it in the background and wait: it prints progress every 15 seconds. It renders every frame of both cuts (frames already on disk are skipped, so after a crash you just run it again), builds the sound, encodes both files and the covers, and runs the checks. The test run (6 spreads, a 12-core desktop) took 28 minutes: 15 for the 9:16 frames, 10 for the 7:8 frames, 3 for sound, encode and checks. Allow an hour or more on a laptop.

**9. Look, fix, repeat.** Read `check/report.md`: every line must say PASS. Then open the sheets it names, because numbers cannot see a wrong picture:
- `check/every_0.5s_9x16.png` and `check/every_0.5s_7x8.png`: every landmark reads, every tag is readable, nothing is clipped;
- `check/range_0_60_9x16.png`: the first 2 seconds show the cover opening with the first scene fanning out of the spine, standing as the cover lands;
- the first page turn (`check/range_*_9x16.png`): the old scene folds into the spine as the page lifts and the new one opens with it; no blank page, no card poking through a page, no tag on screen while a page is in the air;
- the last 2.8 seconds: the book closes on the table with the title on the back cover.

After a fix to one spread, render only that spread again, then encode and check again:
```
"$PY" engine/make.py render --spread 2
"$PY" engine/make.py encode
"$PY" engine/make.py check
"$PY" engine/make.py stills
```
- `render --spread N` draws again every frame in which spread N can be seen, in both cuts: from the moment the page that uncovers it starts to lift until the page that covers it has landed (about 200 frames per cut, 6 minutes for both). It covers a change to the spread's art, to its entry in `book.json` and to its plane height. It then builds sheets of the two page turns, into and out of the spread, for both cuts (`check/range_*.png`): look at them, because `check` only builds the first turn's sheet.
- `stills` afterwards keeps the contact sheets in step with the film (the `scan` sheets are not rebuilt; run `scan` again if you want to show them).
- `sound` is only needed again if the number of spreads or the turn direction changed.
- A change to the cover, the title, the turn direction or the number of spreads changes frames all over the film: run `"$PY" engine/make.py clean`, then `all`.
- Any other range: `"$PY" engine/make.py render --frames 174-284 --force` (frame = seconds x 30; `out/timeline.json` has the times), and `"$PY" engine/sheet.py range 9x16 174 284 3` makes a sheet of any frames, every third one.

**10. Hand over.** Give: the two video paths, the cover, the contact sheet, the check verdict with the loudness numbers, the facts with their sources, and what nobody verified (the sound has been measured, not listened to; say if any source was only a search excerpt). Tell them `frames/` holds several GB and `"$PY" engine/make.py clean` deletes it once they are happy.

## The page-turn direction
`"turn"` in `book.json` is the one setting. `"right-to-left"` (the default): the book lies shut with its spine on the left, the cover opens to the left and each right-hand page turns over to the left, like a book in English. `"left-to-right"` mirrors the whole book, the cover art, the camera, the plane and the sound's stereo. To see the mirrored book without changing the file: `"$PY" engine/make.py still 1 --turn left-to-right`. Ask nothing about it unless the user brings it up.

## How the scenes open
`"wing"` in `book.json`, next to `"turn"`, is the one setting. Every layer is a folded card glued across the spine; during a page turn its two halves swing back like wings and open again as the page lands. `38` (the default) is the tested look: the scene opens along the whole turn. `64` is the "double doors" look: the scene arrives folded almost shut and opens late. `0` is the first engine's motion (layers lie flat until the page is down, then tilt up from the page). To look without changing the file: `"$PY" engine/make.py still --times 5.2,5.5 --wing 64`. Ask nothing about it unless the user brings it up.

## When things break
- **`PAGE ERRORS`** from a still or a render: a JavaScript error in `art/*.js` or a field missing in `book.json`. The line names the file. Fix it and run the command again.
- **plan check FAIL on a tag number:** the number on the tag is not in that spread's section of `sources.md`. Either the fact is not sourced yet or the tag words it differently from the source. Fix the fact, not the check.
- **A layer does not show:** its art function draws nothing above y = 0, another layer in front covers it, or it is not in `art/index.js`.
- **Flicker FAIL in `check/report.md`:** open the `check/flicker_*.png` it names (the frame before, the frame, the frame after). Two layers closer than 3 mm, or a moving part that is too fast: space the layers, or lower the part's `f` or `amp`. Then render those frames again.
- **The 7:8 file is over 10 MB:** `encode` already retries at a lower bitrate; if it still fails the film has too much fine texture in motion, which should not happen with this engine. Report it.
- **The render stops halfway:** run `make.py render` again; finished frames are kept. Renderer logs are in `frames/render_*_w*.log`.
- **No browser passes the WebGL test in setup:** install Google Chrome, or go online once so Playwright's Chromium can be downloaded.
