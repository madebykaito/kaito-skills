# Proof: what was made with this kit, and what is still untested

## The example video
"The Shoemaker Who Robbed a Town Hall" (Wilhelm Voigt, the Captain of Koepenick, 1906) was made with this kit, in the
art look of version 3. Its inputs are in `examples/shoemaker/`: the script, the fact sources, the cast, the drawn
costumes, the word timing, the captions and the full scene (`scene.py` and `scene_v3b.py`).

How it was made:
- The story, script, voice, word timing and captions come from a fresh Claude Code run of the first version of this
  guide (Stickman Studio). They were kept unchanged.
- The picture was built on the version 2 kit (sets, the film camera, dissolves, the finish grade), then given the art
  route of version 3: painted sheets, drawn props, drawn costumes and hands.
- This was not a fresh run from this guide alone. No fresh Claude Code session has made a video from `CLAUDE.md` yet.

## The art pack
- The 129 pictures in `kit/art_v3b/` were cut from 64 images made with ChatGPT's image model. `kit/art_v3b/SOURCES.md`
  lists every image, the prompt it was made from, and the pictures cut from it.
- They are drawn for this one story's world: a European town around 1900, its streets, rooms, train and fair, and
  its people. The top of `CLAUDE.md` says what that covers.
- Why the pack exists: before it, the same scene was pushed through four passes of code-only looks (painted
  patterns, ink lines from the render). Four fresh critics in a row gave it Overall 5, and it stopped there. The
  critics named the same three things each time: surfaces that read as tiling patterns, props that read as
  placeholder shapes, and lines that come from a filter. Drawn art fixed those three.

## The scene in this zip (from its `edit.json`)
- 1,880 frames at 30 fps, 32 shots, all with the film camera (`Cam`).
- 31 edits: 23 dissolves of 8 frames, 6 hard cuts where the script punches, and 2 whip pans.
- Longest shot 4.07 s, shortest 0.76 s.
- Nine sets 1,000 m apart: the town hall square, the mayor's office, a secondhand shop, the barracks street, a
  shooting range, the train line, a Berlin street, the Kaiser's palace room and a fair.
- Light: `story_day` on 10 shots, `story_room` on 6, `story_morning` on 4, `story_late` on 4, `story_gold` on 2,
  `v3_tower` on 2, and `story_night`, `v3_papers`, `v4_throne` and `v3_coat` on 1 each. `v3_tower`, `v3_papers`,
  `v4_throne` and `v3_coat` are the scene's own looks.
- 184 handle frames for the dissolves.

## check.py on the finished video
`kit/check.py` passed on the full render in the art look:

| check | result |
|---|---|
| size and length | 1080x1920, 62.67 s |
| voice | Kokoro (am_liam + am_puck), 227 words, 219 words a minute |
| loudness | -13.9 LUFS, true peak -1.3 dBFS |
| hard cuts counted from colour change | 33, longest shot 4.0 s |
| frozen frames | none |
| verdict | PASS |

## What fresh critics said
Every critic was a new Claude session that saw only our frames next to frames from the best channel in this format,
plus a rubric. None was told how the frames were made or what earlier critics said. 10 = can't tell them apart,
5 = clearly a cheaper channel.

**Two test stills** (4.00 s, the town hall square; 52.60 s, the barracks street with the coat on a stand):

| round | critics | Overall, square | Overall, barracks | Overall, the set |
|---|---|---|---|---|
| code-only look, last pass | 1 | 5 | 5 | 5 |
| first try of the art route | 2 | 6 and 6 | 8 and 6 | 7 and 6 |
| after the drawn costumes, hands and shadows (third pass) | 2 | 7 and 7 | 8 and 7 | 7 and 7 |

The Characters column moved least: 6.0 on average before the drawn costumes, 6.75 after, and one of the two last
critics still gave 6 and 6.

**Six stills from across the video** (square, office, newspaper street, palace, barracks street, statue): one critic
gave the set 6, with the palace at 5. After one fix pass (the throne, the office light, the crowd's arms, a stray well),
a second critic gave the set 7, with no still under 6.

**The finished video** (one critic, 48 frames of the video, 14 frames side by side with the best channel's video, and
eight runs of frames around cross-fades and fast moves):

| | Surfaces and lines | Light | Characters | Fullness | Composition and depth | Overall | Motion and edit |
|---|---|---|---|---|---|---|---|
| whole video | 7 | 7 | 8 | 7 | 6 | 7 | 7 |
| outdoor scenes | 7 | 7 | 8 | 7 | 7 | 7 | 7 |
| indoor scenes | 8 | 7 | 8 | 8 | 6 | 7 | 7 |

The version 2 video got Overall 5 from its video critic, on the same scale.

How much this score can carry: the video critic saw each frame about 340 pixels wide on a sheet and never saw the video
play. The stills critics saw full-size frames and gave the office and the palace 6 each. So read it as 7 on a phone
scroll and 6 to 7 at full size. The critic's last line put it at the lower edge of the best channel's tier: a viewer
"scrolling past would take it for the same tier", and one who watches all 63 seconds would place four sets one tier
below.

## What the video critic still found wrong
Things a normal viewer would notice:
- 5.85 s, the prison yard: a tiny figure, plain grey blocks, more than half the frame empty ground.
- 13.25 to 13.75 s, the costume change: the head is cropped above the eyebrows for the whole shot.
- 14.95 s, the barracks wide shot: about 60% of the frame is empty cobbles and the figures are small.
- 15.75 to 16.15 s: a barrel sits in the middle of the frame for about half a second and hides the four soldiers the
  caption names.
- 20.15 s, the shooting range: half the frame is a flat green lawn.
- 22.50 to 23.00 s, the train: the station sign is see-through and blurry, the wheel is a plain black blob, the
  spires behind are blank white shapes.
- 29.25 s: the mayor is half cut off by the right edge and a head is cut at the left edge.
- 35.75 s: the pen writes with no hand, and the caption sits on the white signature.
- 40.20 to 41.00 s: the clock insert is on screen for about 0.6 s between two cross-fades.

Smaller things: heads and signs cut by the frame edge in several shots, a very orange shop floor, a bare shop
counter, and the coat on the stand and the statue wear a cap and coat that don't match the captain's.

Its five changes, in its order:
1. Fix the framing (cropped heads, figures cut by the edge, half frames of empty ground).
2. Bring the prison, range, train, shop and barracks sets up to the town square and the office.
3. Add light and depth: a time of day that changes with the story, warm against cool, shade on the figures.
4. Swap most cross-fades for hard cuts, and give the clock a full second.
5. Add acting and continuity: a hand on the pen, the hanger held, the same cap and coat on the captain, the stand
   and the statue.

None of these was fixed in the example. Most are camera framings the version 2 video already had. The art look shows
them more, because nothing is blurred any more.

## Render times (RTX 3070 8 GB, Blender 5.2)
- Scene build: 75 to 104 s before each render.
- Full render: 1,880 frames in 96.7 min (3.09 s a frame). Streets 2.4 to 3.2 s a frame, the office 3.5 to 3.7 s,
  the palace 7.4 to 8 s.
- The same story in the version 2 look took 89.2 min, so the art look costs about 8% more.
- Dissolve handles: 184 frames in 16.4 min.
- `finish.py` (dissolves, grade, captions, sound): 12.2 min.
- One full-size still: 4.2 to 12.3 s.

## Not done yet
- No fresh run from this guide alone.
- No new story has been made in the art look. The pack was drawn for the example, and the top of `CLAUDE.md` says
  what that means for yours.
- The scores above come from side-by-side critics, not from the 8-row rater in `rater/`.
- Tested on one PC (Windows, RTX 3070, Blender 5.2).
