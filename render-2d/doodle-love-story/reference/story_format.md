# story.json: everything it can say

(The `//` notes below are for this page only: JSON has no comments.)

World units: a wide shot at zoom 1 shows x 0 to 1080 and y 0 to 740 of the room. The floor is at y = 640 (people
stand on it), the wall meets the floor at y = 470. x grows to the right. Times are seconds from the start of the shot.

```json
{
 "slug": "wrens_copier",                         // the output file name: out/wrens_copier.mp4
 "title": "12 - wren's copier",                  // for you; not drawn
 "series": {"number": 12, "word1": "Coffee", "word2": "Break", "color2": "#f3a6b8"},   // "hide": true to drop the card
 "handle": "@yourhandle",
 "cast": {"ollie": {"type": "lead"}, "wren": {"type": "crush"}, "rex": {"type": "rival"}, "pat": {"type": "extra"}},
 "auto_sfx": true,                               // sound cues for bubbles, flights, falls, bursts (default true)
 "vignette": 0.18,                               // the soft dark edge on the strip (0 to 0.5)
 "shots": [ ... ]
}
```

## cast

Each name maps to `{"type": "lead" | "crush" | "rival" | "extra"}` plus optional colour overrides:
`body`, `shade` (the lower end of the body's soft fade), `hair`, `hairDark`, `skin`, `top`, `topDark`, `skirt`,
`legs`, `shoes`, `clip` (the crush's hair clip), `tie`, `tieDark`, `lanyard`, `bubble` (bubble colour), `H` (height,
default 262 to 312), `hr` (head radius). Two extras in different colours: `{"type": "extra", "body": "#9fd49a",
"shade": "#7fb87a"}`. `"tuft": false`, `"glasses": true` work on the lead.

## shots

| key | what |
|---|---|
| `dur` | seconds (0.5 to 3.5 is normal) |
| `set` | `office`, `copy_room`, `hallway`, `break_room`, `lobby`, `elevator` (outside the lift doors), `lift` (inside a lift: doors, a floor-button panel, a handrail), `street`, `desk_top`, `plain` |
| `set_props` | `false` drops the set's own props (walls and floor stay) |
| `hide_props` | list of set prop types to drop in this shot, e.g. `["sign", "clock"]` |
| `props` | extra props for this shot (below) |
| `keep_props` | `true` keeps the set's props in a medium/close/two shot (they drop out by default) |
| `cam` | the camera (below) |
| `actors` | who is in the shot and what they do (below) |
| `say` | speech bubbles (below) |
| `fx` | effects (below) |
| `shake` | `[{"at": 0.5, "dur": 0.35, "amp": 16}]` shakes the picture (hits only) |
| `sfx` | extra sound cues `[{"at": 0.9, "name": "gasp", "gain": -2}]`: plays `<story>/sounds/gasp.mp3` |

## cam

`{"size": "wide" | "full" | "medium" | "close" | "xclose" | "two", "on": "<who>"}`

- `wide`: frames everyone in the shot (over the whole shot, walks included; people thrown out by `fly` don't count).
  `"include": [x0, x1]` keeps that stretch in frame. `"zoom"`, `"x"`, `"y"` set it by hand. `"full": true` shows the
  whole room at zoom 1.
- `full`, `medium`, `close`, `xclose`: on one person (`"on": "wren"`), framed where that person stands at time
  `"from"` (default 0). `"follow": true` keeps them framed as they move. `"offset": -0.2` slides the frame sideways
  (in half-widths), `"dy"` moves it down in world units.
- `two`: `"on": ["ollie", "wren"]`, both heads, low enough to leave room for two bubbles above them. `"dy"`
  (moves the frame down in world units, so people sit higher; negative = lower), `"offset"` and `"zoom"` work here too.
- Any size, by hand: `"zoom": 1.9, "at": [x, y]` puts world point (x, y) in the middle of the strip at that zoom.
  A `wide` with `"zoom"`, `"x"`, `"y"` does the same. Use it when the automatic framing cuts someone or a bubble.
- `"push": 1.08` zooms in slowly over the shot. `"pan": [dx, dy]` slides over the shot. `"zoom"` overrides the size.

## actors

```json
{"who": "wren", "x": 570, "facing": "left", "pose": "arms_crossed", "face": "stare", "hold": "paper_stack", "do": [ ... ]}
```

| key | what |
|---|---|
| `who` | a cast name |
| `x`, `y` | where the feet are (y defaults to the floor, 640; bigger y = nearer the camera) |
| `s` | size (1 = normal; 1.2 for a near over-the-shoulder figure) |
| `facing` | `"left"` or `"right"` (default right) |
| `pose` | `stand`, `relaxed`, `wave`, `point`, `hand_mouth`, `hands_cheeks`, `arms_crossed`, `hold`, `give`, `reach`, `press`, `hands_up`, `cheer`, `shrug`, `finger_guns`, `chin_hand`, `flail`, `lean`, `phone`, `hug_self` |
| `face` | a face of that type (see `look.md`), plus add-ons: `"heart+blush"`, `"normal+nervous"` |
| `hold` | an item in the hand: `paper` (`{"type": "paper", "mark": "heart"}`, marks heart/star/smiley), `mug`, `cup`, `umbrella`, `phone`, `flower`, `box`, `sticky`, `paper_stack`, `donut` |
| `back` | `true`: seen from behind (no face) |
| `lying` | `"back"` (head to the LEFT of `x`) or `"forward"` (head to the right): starts the shot lying on the floor, about one body length long. `fall` uses the same sides |
| `hidden` | `true`: starts invisible (use `show`) |
| `z` | draw order (higher = in front); otherwise whoever is lower on screen is in front |
| `blink` | `false` stops the automatic blinks |
| `do` | actions, in time order |

Where the hands are in each pose (so an item or a button lines up): `press` forward at hip height (a copier, a
counter), `give` and `reach` forward
at chest height, `point` forward at shoulder height, `wave` raised beside the head (an item held up next to the face
reads well in a close-up), `phone` at the ear, `hand_mouth` at the mouth, `chin_hand` under the chin, `hold` both at
the belly with the item in front, `hands_up` and `cheer` above the head. For a lift's buttons: the crush's `point`
reaches the bottom row of a `buttons` panel set to `"y": 520` (stand her about 100 to the side of it); the lead's
`point` reaches the middle rows of a panel at its default y. Check with `render.py stills`.

### actions (`do`)

Every action has `"at"` (seconds into the shot) and most take `"dur"`.

| action | keys | what |
|---|---|---|
| `walk` | `to` (x), `dur` or `speed` (default 230 units/s), `facing`, `back`, `y`, `s` | walks with a leg cycle and a bob |
| `move` | `to` [x, y], `s`, `dur` (0.5), `ease` (`"linear"`) | slides without walking (a lunge, a lean in) |
| `pose` | `pose`, `dur` (0.16) | blends to a new pose |
| `face` | `face` | changes the face at once |
| `turn` | `facing` (optional) | turns round (or to that side) |
| `back` | `back` (true/false) | turns away from / back to the camera |
| `hold` | `item` (or null) | puts an item in the hand |
| `hide`, `show` | `dur` (0.3) | fades out / in |
| `fly` | `to` [x, y], `dur` (0.6), `arc` (120), `spin` (turns, 1.25), `face` | thrown: arcs and spins with speed lines |
| `fall` | `dir` (`"back"`/`"forward"`), `dur` (0.42), `pose` | faints flat with a small bounce |
| `getup` | `dur` | stands back up |
| `hop` | `h` (40), `dur` (0.34) | a little jump (joy, a start) |
| `shake` | `amp` (4), `dur` (0.6) | trembles |
| `scale` | `to`, `dur` | grows or shrinks |
| `spin` | `turns`, `dur` | spins in place |
| `lean` | `angle` (8), `dur` | leans |
| `slump` | `dur` | sags a little |

## say (speech bubbles)

```json
{"who": "wren", "text": "how many?", "at": 0.35}
```

`end` (default: the end of the shot), `side` (`"left"`/`"right"`: which side of the head, or which frame edge for
someone off screen), `size` (52 px), `wrap` (430 px), `pos` [x, y] (the bubble's centre in pixels of the 1080x1920 frame; the strip is
y 590 to 1330 and bubbles may reach up into the black bar, never over the series card), `color`, `ink`,
`style: "think"` (a cloud), `caps_ok: true` (allow capitals). The bubble is filled in the speaker's colour and
finds its own place: above the head, beside it, clear of faces, earlier bubbles and the series card.
If the speaker isn't in the shot, the bubble sits at the frame edge (`side`) with its tail pointing out of frame.

## fx

Every effect has `"at"` and an optional `"dur"`; most take `"on": "<who>"` (placed at that person's head) or
`"pos": [x, y]` (world units).

| fx | keys | what |
|---|---|---|
| `stars` | `on` | three stars circling the head (after a hit) |
| `burst` | `on`/`pos`, `size` | a cartoon impact starburst |
| `hearts` | `on`, `n` | hearts rising from the head |
| `sparkle` | `on`/`pos`, `n`, `color` | twinkles |
| `papers` | `pos`, `n`, `dir` (-1 left / 1 right) | sheets of paper flying out |
| `throw` | `item`, `from`, `to`, `arc`, `spin`, `dur` | an item flying from one place to another |
| `dust` | `on`/`pos` | puffs where someone lands |
| `nervous` | `on` | curved nerves marks beside the head |
| `exclaim`, `question` | `on` | a ! or ? popping over the head |
| `rays` | `on`/`pos`, `color` | soft rays turning behind (a big moment) |
| `speed` | `dir` | white speed lines across the strip, behind the people |
| `rain` | | rain over the strip |

## props

`{"type": "copier", "x": 350, "y": 600, "s": 0.85}`: `x`, `y` = bottom centre (each type has a sensible default `y`),
`s` size, `flip`, `rot` (degrees), `front: true` (drawn in front of people), `keep: true` (stays in close shots),
`ink` (outline colour), `soft: false` (no soft shade).

`window` (w, h), `desk`, `monitor`, `chair`, `plant`, `clock` (time), `board`, `shelf`, `copier` (state:
"printing"), `sign` (a framed chalk board: text, size, color, frame, ink), `door` (color), `glass_door`, `exit_sign`, `cooler`, `counter` (w),
`coffee_machine`, `fridge`, `elevator` (open), `bench`, `lamp`, `buildings`, `frame` (hue), `mug` (color, steam),
`paper` (mark, w, h), `paper_stack`, `sticky` (color, mark, w), `umbrella` (color, open), `phone` (color),
`flower`, `box`, `cup`, `donut`, `table`, `buttons` (a lift's floor buttons: `lit` floor number or list, `floor`
shown on the display, `floors`), `rail` (w), `lift_doors` (open: 0 to 1, seen from inside).
