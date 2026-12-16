# The look

The renderer draws all of this for you. This page is for planning beats so the video looks like the style,
and for checking stills.

## The map

- Old off-white paper with grain, faint brown spots, two soft fold creases and a slight dark edge. The whole map is
  ink on that paper: no photos, no gradients, no glow.
- Every line looks drawn by a pen: it wobbles a little, gets a touch thicker and thinner along its length, and
  the lines stay put on the map while the camera zooms (they don't swim).
- Sea: long thin lines with a gentle wave, plus 5 rings that follow the coast like an old engraving.
- Land: steep diagonal lines, light when you are far out and full when you are close.
- Coast: a black ink line that swells a little on the sea side and gets thicker as you zoom in. Borders: dashed.
- Edges are drawn on: a new yellow subject's ink edge, a wall, a route or a circle is traced by a pen tip from one
  end to the other, not faded in.
- A dashed grid of longitude and latitude lines over everything.
- Labels: spaced serif capitals for countries and cities, spaced italics for seas. A huge spaced label
  ("STATES", "EAST GERMANY") is a good way to fill a close shot.

## Colour

Only three: paper, black ink, and one mustard yellow.
- Yellow fill (with a fine dark crosshatch) = the subject of this moment. One yellow subject at a time.
- Grey crosshatch (`"style": "pending"`) = the other side, or "not yet" (a place before it changes hands).
- When the subject changes (country, then city), move the yellow to the new subject and make the old one grey.
- Yellow fills are revealed by a wipe from the bottom up, timed to the word that names the place.

## The caption card (top left)

- A torn paper card with a small yellow "FIG. 01" tag. The number goes up by one at every beat with a caption.
- The text types letter by letter as the words are said. Each `|` in the caption starts a new line, typed when its
  first word is spoken.
- Short: 14 characters or fewer per line, 2 lines. Examples: "The wall:|155 km.", "When?|Immediately.",
  "Meant for:|the next day.", "Nov. 9, 1989:|live TV." It names the beat; it doesn't repeat the sentence.

## Stickers and paper

- **Ransom letters**: the big number of the beat, cut-out letters in black, white and yellow, popping in one by one.
  Add `"backing": true` for a torn white strip behind, `"highlight": true` for a yellow marker swipe after.
  One ransom on screen at a time. The last beat often ends on a ransom phrase ("UNDONE BY\nONE WORD.").
- **Tags**: small yellow typewriter labels pinned to a place with a dot, an x or a ring, joined by a thin pen line
  when the label sits away from the pin. Use them for named spots.
- **Callouts**: handwritten words with a pen line and arrowhead pointing at a thing ("THE WALL"). One per shot.
- **Markers**: a `crossing` (open circle with a dot) or `pin` on each real place along a line, like a town plan.
- **Notes**: handwritten marker words, written on from left to right. One or two words: "OOPS.", "WRONG.", "AN ISLAND."
- **Icons**: grey halftone stickers with a white border (tv, mic, crowd, clock, gate, coins, ship, flag, treaty, bust...).
  At most 3 on screen. The `spokesman` icon is a finer engraved print (line shading, no dots): use it big, for the
  person the story turns on, without a face.
- **Tape**: clear tape strips hold the caption card, clippings and letter backings. Cut-out letters shiver slightly,
  like stop-motion paper.
- **Clipping**: a newspaper cut-out that slides in, for a rule, a headline or a quote.
- **Circle**: a hand-drawn ring around a place. **Route**: a dashed line or thin arrow between two places.
- **Compass**: a small compass rose in a corner of a wide shot.

## Camera and pacing

- A new shot every 1 to 3 beats. Between shots the camera flies (zooms out a little, moves, zooms in).
- Inside a shot it drifts slowly inward; it never sits still.
- Go wide, then close, then wide again at the end. Use 4 to 7 shots in 40 seconds.
- Items leave when the shot changes. Inside a long shot, use `"clear": true` on a beat to clear earlier stickers.
- Pace: one beat per spoken sentence. Something new should appear at least every 1.5 seconds.

## Lines and bars that explain

- Every beat shows what the words say with something that draws or grows: a measured line with its distance
  riding on it, a line tracing a border with a running number at the pen tip, a bar filling year by year, a split
  bar, arrows converging on a place, pulse rings, a stream of tiny figures, a red strike through a wrong word.
- Each frame holds 3 to 5 things to look at: the map's own lines, one subject in yellow, and one or two cut-outs.
  The map alone (fills, hatch, place names) never counts as enough, not even for half a second during a camera move.
- Words on tags, bars and counters are 30 px or more at 1080p, so they read when the video plays small on a phone.
- A flat colour block stays under about a third of the frame. Big fills on close shots get coarse engraving
  (`"hatch": 2`) or stay as engraved land while the yellow goes to the subject.
- Real landmarks, drawn as small engravings at their true places, make a close city shot read at a glance. Only
  ones that stood at the time of the story.
- At night in the story, a blue-grey tint and a small moon; keep the yellow subject bright on top of it.

## Sound

- One calm narrator, about 150 to 170 words a minute, with a short pause (about 0.7 s) between sentences.
- A quiet music bed under the voice (curious, light tension, no vocals).
- Small paper sounds: letters dropping, a marker scribble, a paper slide, a pen circle, a typewriter at each new card.
- Master to about -14 LUFS.

## Between shots

- The map should never sit bare. When the camera flies to a new shot, the old items leave at the cut; keep the
  last beat's tag, bar or sticker on through the move with an `end` cue on a word of the next line, and start the
  new shot with something that draws on. A measure or route from the beat before can stay through the flight too
  (`"end": "L3:wall"`); its tag slides along the line to stay on screen. A fill alone does not count.
