# Gotchas: what the test runs got wrong first

The engine in this skill already carries the fixes below. They are written down so you recognise the fault if your art or a change of yours brings one back, and so you know what to look for on the check sheets.

## The book and its pages
- **The book is bound at the side, like a real book.** The first full render had the book bound at the top (pages flipping away from the viewer). The viewer's note was: bind it at the side, spine on the left, pages turning sideways, the pop-up rising from the centre fold across both pages. That is what the engine does now. Do not rebuild it.
- **The picture opens sideways too.** In the first finished kit the pages turned sideways but the scenes did not: every layer lay flat until the page was down and then tilted up from the page, back layers first. The viewer's note was: "the book should open sideways also, not just scroll sideways, the picture should come sideways too". Now every layer is a folded card glued across the spine, as in a real pop-up book: it opens with the page and is standing when the page lands, and it folds into the spine as the next page lifts. Do not bring back a rise after the page is down.
- **One setting for how far the scenes swing.** `"wing"` in `book.json`, in degrees: 38 is the tested default, 64 the "double doors" look (it arrives as a tall folded spike that sticks far out of the book and opens late), 0 the first engine's motion.
- **One setting for the turn direction.** `"turn"` in `book.json`: `"right-to-left"` (spine on the left when shut, the right-hand page goes over to the left) or `"left-to-right"` (everything mirrored: book, cover art, camera, plane, the sound's stereo). Nothing else needs changing. Check the other direction with `make.py still 1 --turn left-to-right`.
- **Cards hang past the book's edge in the middle of a turn.** A sky card is 28.4 by 29.5 cm and a page is 18 by 32, so once it is swung back and leaning, a corner of it shows beyond the fore-edge or the far edge for about a third of a second per turn; tall back layers do the same. It reads as a big sheet unfolding. It was left like this on purpose: the cures that were looked at (sliding the whole scene toward the reader, a smaller swing for the back sheets, letting the sky card lie flat until late) each made cards cut through each other or stick out at the near edge instead. If it bothers on a spread, make that spread's tall back layers lower.
- **The fold starts and stops hard.** The wings begin to fold the moment a page lifts and stop dead when it lands (that is what keeps both bottom edges on their pages); the scene then rocks back a few degrees and settles. It reads as paper snapping open. The soft shadows between layers are single flat sheets, so they fade out 0.12 s before a page lifts and back in after it lands.
- **Nothing can show through a page during a turn** as long as the fold is left alone: each half of a card stays between its own page and the middle of the opening. The two older faults of that kind, both still handled in the engine:
  1. moving parts (sun, clouds) sat 4 mm in front of their layer even while it lay flat, so they poked through the page that turned over them for about 4 frames. Now a part lies flush on its layer while the layer is flat and moves out as it stands up;
  2. with both pages on one level, the next spread's flat pile showed through the lifting page for the first frames of a turn. Now the page under a lifting leaf lies 2 mm lower until it is uncovered, and the side a leaf lands on sinks 2 mm first.
  On the page-turn sheet (`check/range_*_9x16.png`) look for any shape of the old or the next spread drawn on the page that is in the air.
- **Blank or ghost page backs.** A turning page must show paper with the next scene opening on it, never an empty cream page and never a pale print. Both sides of every sheet are the same solid paper now.
- **A part that reaches over the centre fold** while its layer lies flat would be cut by the fold (it popped in and out). It now slides onto its own page as the layer folds. Keep moving parts on one side of x = 12.7 where you can.
- **The flat pile pokes through the shut cover** if flat layers have no height order. Flat layers sit 0.06 mm apart, in order. Keep the number of layers at 14 or fewer per spread.

## The tag
- **The tag must not slide.** In the first render the tag drifted a quarter of the frame sideways during each stay (4.7 px a frame) and touched the frame edge. The low camera now turns about the tag, which stays within 20 px of the middle while the scene slides behind it. If you ever touch the camera, measure the tag's position over a stay.
- **No tag while a page is in the air.** It slides up out of a slot 0.2 s after the page has landed and back down before the page turns.
- **Readable on a phone.** Plain rows are 0.84 cm tall in 9:16 and 0.78 cm in 7:8, the big row 1.2 cm. Lines longer than about 24 characters (20 for the big line) get squeezed: shorten the words instead. Three lines read better than two long ones.
- **Tags were cut by the bottom edge on later spreads** when the camera did not follow the page height. Fixed; if a tag is cut in your stills, the tag has four rows and a very long name: shorten it.

## Layers and paper
- **Layers closer than 3 mm flicker** (two sheets fighting for the same depth). `make.py plan` refuses them.
- **Thin layers and real shadow maps flicker**, so there are none: every piece has its own soft dark copy just behind and below it. Do not add lights or shadow maps.
- **Cut edges crawled** on slow camera moves when sheets were cut with a hard alpha test. The scene is drawn with 4x multisampling and alpha-to-coverage. Do not make layer materials transparent: they sort wrongly.
- **Paper not felt.** First stills looked like flat vector art. What fixed it: finer grain, a crisp light rim on every cut edge, tight shadows under small pieces. Keep `rim` and `sh` on for visible pieces; switch them off only for tiny repeated marks (bricks, window dots).
- **A layer fully hidden behind the next one** happened on three spreads in the first stills (rooftops behind a wall, a stone city behind terraces). Look for it on every still.
- **Wires too heavy.** Cloud and bird wires are thin and light grey; a dark thick wire reads as a pole.
- **The same sky on every spread** was a viewer's note: give each spread its own sky piece and palette.

## The plane
- **It sat on the landmark at the tag moment.** In 9:16 it now crosses the sky above the pop-up; in 7:8 it flies lower so it stays in frame, at the height `"plane": {"y78": ...}` per spread (7 to 19). In 7:8 it crosses the middle of the stage, so with a landmark in the middle it must go over the top (17.5 to 19.2, landmark top at 18.4 or lower) or in front of the foot (7 to 9): the test run had the plane on the landmark in 5 of 6 first stills with values from 7 to 14. Look at both stills.
- It is not drawn while the camera is pulled back for a page turn, and it enters and leaves outside the frame.

## The 7:8 film
- It is its own render with its own camera, not a crop. Things that are fine in 9:16 can be cut in 7:8: anything above y = 22 (a moon was cut in half), and the tag is smaller and propped lower there.
- During a page turn the open book is wider than the 7:8 frame. That is accepted.

## Facts
- **Sites that refuse a direct fetch** (encyclopedia, heritage and news sites often answer 403): try another source that opens, and mark anything you only saw as a search excerpt. Two sources you really read beat five you did not.
- **The famous number is often unsourced.** One landmark's "85 % is still underground" line had no source behind it and was replaced by a measured length. If only one site repeats a number, it stays out.
- **Say what the number counts.** "All its walls add up to 21,196 km" is true; "the wall is 21,196 km long" is not (it counts every section of every dynasty). Put that note in `sources.md` and word the tag accordingly.

## Render, encode, check
- **Only the changed frames.** Frames on disk are skipped, so after a fix draw just the affected spread again (`make.py render --spread N`). In the test run a fix to one layer changed 111 frames per cut; the spread's whole range is 206. A full render is 25 to 60 minutes; one spread with its two page turns is about 5 minutes.
- **The same picture on every renderer.** `Math.random` is seeded and all art randomness comes from `p.r()`. The three renderers draw interleaved frames; if one used the clock or an unseeded random, every third frame would differ and the film would flicker.
- **A redrawn frame is the same frame.** In the test run 368 frames of one spread were drawn again and every one came out byte-identical. One limit: a frame drawn on its own, out of sequence, can differ from the same frame drawn in sequence by one grey level (of 255) in a handful of pixels (seen once: 7 pixels of one frame while its tag was sliding). Nobody can see that and no check measures it, so do not chase it.
- **Constant quality made a 93 MB file** because of the paper grain. Both files are encoded 2-pass to a bitrate: 9 Mbit/s for 9:16 (about 1.1 MB per second), and the 7:8 file to just under 10 MB.
- **Colour tags.** Frames are full-range PNG; the files are TV-range yuv420p tagged bt709. `check` decodes frames from the files and compares them with the PNGs, so a brightness or colour shift fails.
- **What the flicker check can and cannot see.** It compares each frame with its two neighbours. Over the whole picture it runs on the whole film (a clean film scores at most 2.0 with a ratio of 1.07; a black frame scores over 100). In 48 tiles it runs only while the camera drifts over a standing spread (a clean film scores 0.12; a 60 px patch that pops for one frame scores 2 to 26; the limit is 1.0). During page turns real motion is as fast as a fault, so page turns are checked by eye on the sheets. The camera's dive into a spread is left out of the tile test too: on the second test film a thermometer's evenly spaced tick marks, moving half their spacing per frame during the dive, scored 3.5 although the motion was perfectly smooth (the tile moved 9, 8, 8, 7, 6 px per frame). Faults that last several frames (show-through, a sliding tag) are also only caught by eye.
- **Sound is measured, not heard.** Loudness (-14 LUFS), true peak, a swish inside every turn and a pop on every landmark are read back from the file. Nobody has listened to it. Say so.
