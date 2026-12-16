# story.json

One file describes the whole video. `examples/berlin_wall/story.json` is a complete one.
Positions are `[longitude, latitude]` (east and north are positive; New Orleans is `[-90.07, 29.95]`).

```json
{
  "slug": "louisiana",
  "title": "The Louisiana Purchase",
  "format": {"w": 1920, "h": 1080, "fps": 30},
  "lines": [{"id": "L1", "text": "In 1803, America bought a third of a continent."}],
  "shapes": {},
  "labels": [],
  "auto_sfx": {"ransom": "paper_drop", "note": "marker", "clipping": "paper_slide", "circle": "pen_circle",
               "icon": "sticker", "tag": "sticker", "caption": {"sfx": "typewriter", "gain": -8}},
  "sounds": [{"t": "L8:crowd", "sfx": "crowd", "gain": -4}],
  "style": {},
  "beats": []
}
```

## lines

The script, one sentence each. `"say"` (optional) is what the voice reads when it should differ from the text,
for example `{"id": "L3", "text": "The wall ran about 155 km around them.", "say": "The wall ran about 155 kilometres around them."}`.
With `"say"`, cues use the spoken words (`"L3:kilometres"`). Local voices read digits as words on their own, so
`"say"` is rarely needed.

## Cues (when something happens)

Every `"t"` can be:

| Cue | Means |
|---|---|
| `"L3"` | when line L3 starts |
| `"L3:wall"` | when the word "wall" in line L3 is said |
| `"L3:wall#2"` | the second "wall" in line L3 |
| `"L3:end"` | when line L3 ends |
| `"L3:wall+0.4"` | 0.4 s after "wall" (use `-` for before) |
| `0.8` or `"+0.8"` | 0.8 s after the beat starts (the beat the item is in; also for `"end"`) |
| `"L11+0.8"` | 0.8 s after line L11 starts |
| `"@12.5"` | 12.5 s from the start of the video |

Words are matched without punctuation and case: `"L5:1989"` finds "1989,".

## shapes

Your own shapes, used by fills, lines and cameras. Every country is already a shape under its id
(`data/countries.md`), for example `"FRA"`.

```json
"shapes": {
  "territory": {"poly": [[-90.0, 29.0], [-94.0, 33.0], [-104.0, 41.0], [-111.0, 49.0], [-95.0, 49.0], [-90.0, 29.0]], "clip": ["USA"]},
  "two_countries": {"countries": ["ESP", "PRT"]},
  "one_country": {"country": "FRA"},
  "border_line": {"line": [[10.9, 54.0], [10.8, 53.5], [11.5, 53.0]]},
  "islands": {"polys": [[[...]], [[...]]]}
}
```

- `poly` is one closed outline, `polys` several, `line` an open line (for borders and walls).
- `"clip": ["USA"]` cuts the shape to those countries, so you can draw a rough outline and let the coast be exact.
- Old borders: trace them by hand through points you can source, and list the points in sources.md.

## labels

```json
{"text": "Pacific Ocean", "pos": [-150, 30], "kind": "sea", "size": 30, "km": 6000}
```

- `kind`: `"land"` (default, spaced capitals), `"sea"` or `"water"` (spaced italics), `"big"` (huge and very
  spaced), `"city"`, `"district"` (small, light, very spaced capitals: parts of a city on a close shot).
- On close shots, give the main names a bigger `size` (40 to 50) and add district names at `size` 18 to 20, so the
  map reads like a real town plan. Check every name against a source and keep them off the coloured edge.
- `size` is in pixels at the zoom where the screen is `km` wide. Labels grow and shrink with the zoom. A label is
  fully shown while the screen width is between `km / 1.4` and `km x 1.4`, fades out by `km / 1.8` and `km x 1.8`,
  and is hidden beyond. Run `render.py <story> views` to see each shot's width; when two shots are close in width,
  limit labels with `"t"` and `"end"` instead.
- `"t"` and `"end"` (cues) limit a label to part of the video. `"\n"` breaks a label into two lines.

## beats

One beat per line of the script:

```json
{"line": "L3", "caption": "The wall:|155 km.", "clear": true,
 "camera": {"center": [13.33, 52.505], "km": 62},
 "items": [ ... ]}
```

- `caption`: the card text. `|` starts a new line, typed when its first word is said. 14 characters a line at most.
  Put stars round the key words (`"The wall:|*155 km.*"`): a yellow marker bar sweeps in behind them as they are
  typed. One key phrase per card. Leave `caption` out to keep the previous card.
- `clear: true`: earlier stickers, notes and letters leave when this beat starts (fills and lines stay; so does any
  item with `"stay": true`).
- `camera` (starts a new shot): one of
  - `{"fit": "FRA"}`, `{"fit": ["ESP", "PRT"]}` or `{"fit": [[west, south], [east, north]]}`: frame those
  - `{"center": [lon, lat], "km": 800}`: put that place at the focus point, 800 km across the screen. The focus
    point is not the middle of the screen: by default it is `[0.56, 0.54]` (a little right of and below the
    middle, because the caption card sits top left). Add `"focus": [0.5, 0.5]` for the true middle.
  - extras: `"fill": 0.74` (how much of the frame the fit uses), `"focus": [0.56, 0.54]` (where the centre sits),
    `"zoom": 1.2`, `"drift": 0.05` (slow push-in over the shot), `"pan": [0.03, 0]`, `"move": 1.1` (seconds to fly
    there), `"style": "fly"` / `"pan"` / `"cut"`.
- `camera_v`: the same, used only for the 1080x1920 cut.

## items

Every item has `"type"` and `"t"` (a cue; default: when the beat starts). Optional on all: `"end"` (a cue),
`"fadeout"` (seconds it takes to fade before its end, default 0.22),
`"keep": true` (stays to the end of the video), `"stay": true` (survives `clear`), `"sfx"` (a sound name) and
`"sfx_gain"`. Items placed on the screen use `"screen": [x, y]` (0 to 1 across and down, `"screen_v"` for the vertical
cut); items placed on the map use `"pos": [lon, lat]`, and `"offset": [dx, dy]` in pixels moves them from there.
Map fills and lines last until the next camera move; everything else leaves with a short fade. To keep a fill or a
line on screen in the next shot, repeat it in that shot's first beat with `"t": 0` and `"wipe": "none"` (a fill)
or `"dur": 0.01` (a line), as beats L3, L5 and L8 of the example do.

| type | What | Options |
|---|---|---|
| `fill` | colour a shape | `shape`, `style` (`yellow`, `pending` grey crosshatch, `dark`, `paper`), `wipe` (`up`, `right`, `fade`, `none`), `dur`, `cut` (shape ids to leave out, like a hole), `outline` (false for none), `draw` (false: the ink edge is there at once instead of drawn by pen), `draw_dur` (seconds the pen takes, default 1), `hatch` (2 = coarser engraved lines; use it when a fill covers a big part of the frame, so it reads as lines and not a flat block) |
| `line` | draw along a shape or `line` | `shape`, `style` (`ink`, `dashed`, `border`, `wall`: a heavy rule, a thin second rule and ticks on the far side; `strip`: a hatched band with small tower marks just outside the edge, for a guarded border strip, a map sign and not to scale; `band`, `gap`, `tower_every` in pixels, `towers: false`, `color: "grey"`), `width`, `dur` (draw-on time; `0.01` = already there), `tick` (wall tick spacing in pixels), `side` (1 or -1: which side of an open line the wall's ticks go), `counter` (a number riding at the pen tip while it draws: `{"from": 0, "to": 155, "suffix": " km"}`) |
| `route` | a path between places | `from`, `to` (or `points`, or `screen_points` for an arrow between things on the screen), `style` (`dashed` or `arrow`), `bend` (-0.5 to 0.5), `arrow: true` (head on a dashed route), `width`, `dur`. Several short `arrow` routes with small time steps (`"L8:rushed+0.12"`) make people converging on a place; give the main one a bigger `width` |
| `measure` | a measured line between two places, drawn on, with end caps and a yellow tag riding on it | `from`, `to`, `label` (`"over 100 km inside the East"`: the number must be in sources.md), `bend`, `rest` (where the tag stops along the line, 0 to 1, default 0.5; while the camera moves the tag slides along the line to stay on screen), `label_side` (-1 puts the tag on the other side of the line), `label_rot`, `size` (default 30), `width`, `dur`, `color: "red"` |
| `bar` | a paper card with a bar that fills while the voice speaks: a timeline, a split of a total, or a counter | `screen`, `width` (pixels), `height`, `title`, `segments` (`[{"value": 43.1, "label": "43 km in the city"}, {"value": 111.9, "label": "112 km facing the GDR", "style": "grey"}]`; styles `yellow`, `grey`, `ink`, `red`; `min` pixels for a tiny sliver; `label` is optional. Labels sit under the bar: each starts at the left of its segment, and the last one lines up with the right end of the bar, so two labels on short segments can run into each other: check a still), `max` (the full length, default the sum), `ticks` and `tick_every` (marks above the bar, e.g. one per year, a longer one every 5), `ends` (two words over the ends, like two dates), `counter` (a climbing number: `{"from": 0, "to": 20000, "step": 100, "prefix": "about "}`; `plain: true` for years), `dur`, `rot`, `tape`. Words on the card are 30 px by default (`title_size`, `label_size`, `ends_size`), so give the bar enough `width` for its labels: about 20 px a letter |
| `pulse` | rings pulsing out from a place or a sticker (a broadcast, an alarm, a crowd) | `pos` or `screen`, `r` (pixels, default 90), `n` rings, `every` (seconds per ring), `width`, `color: "red"` (alarms only) |
| `flow` | many tiny walking figures along a dashed path (people crossing) | `points` (or `from`, `to`, `bend`), `n` (default 24), `every` (seconds to walk the path), `size`, `path: false` (no dashes) |
| `strike` | a marker line struck through something wrong, in red | `screen`, `width` (pixels), `rot`, `thick`, `double: false` (one stroke), `color: "ink"` |
| `landmark` | a small engraved building at its real place | `icon` (`gate`, `dome`, `tower`, `airport`, `booth`, `watchtower`), `pos`, `size` (default 52), `label`, `label_size`, `label_dx`, `label_dy`. Only places a source puts there, and only ones that stood at the time of the story |
| `night` | a blue-grey night tint over the map, fine lines and a small moon | `dur` (fade-in), `strength`, `moon` (`[x, y]` on screen, or false), `moon_size` |
| `ransom` | cut-out letters | `text` (`\n` for two lines), `size` (default 118), `backing`, `highlight`, `stagger` (seconds between letters), `rot`, `align: "left"` |
| `tag` | yellow label pinned to a place | `text`, `pos`, `marker` (`dot`, `x`, `ring`, `none`), `offset` (where the label sits from the pin), `size` (default 30 px, readable on a phone; keep it at 30 or more); a thin pen line joins label and pin when they are apart (`leader: false` to drop it) |
| `callout` | handwritten words with a pen line pointing at a place | `text`, `pos` (where the line points), `offset` (pixels from the place to the middle of the words, default `[140, -120]`), `bend`, `arrow` (false: a dot instead of a head), `size` (default 56), `rot`, `dur` |
| `note` | handwritten marker words | `text`, `size` (default 62), `rot` (degrees), `dur` |
| `icon` | grey paper sticker | `icon`, `size` (default 150), `rot`, `sway`, `params`, `anim` |
| `clipping` | newspaper cut-out | `headline`, `sub`, `body`, `width`, `rot` |
| `circle` | hand-drawn ring | `pos`, `r` (or `rx` and `ry`), `width`, `dur` |
| `marker` | a mark alone on the map | `pos`, `marker` (`dot`, `x`, `ring`, `pin`, `crossing`: an open circle with a dot, for a border crossing), `size` (a scale: 1 is normal, 2 is twice as big; pins default to 1.6) |
| `compass` | compass rose | `screen`, `size` |

Icons and their `params`:

| icon | params |
|---|---|
| `clock` | `time`: `"11:30"` |
| `calendar` | `day` (9), `month` ("NOV"), and optional `weekday` and `year`: a torn calendar page; a weekday you show must be checked |
| `crowd` | `n` people, `arms: true` |
| `gate` | `open`: 0 to 1 (animate it: `"anim": {"open": {"from": 0, "to": 1, "t": "L9:opened", "dur": 0.9}}`) |
| `bust` | `hat`: `none`, `crown`, `bicorne`, `tophat`, `cap`; `beard`, `medal` |
| `spokesman` | none. An engraved print of a man from behind at a press table, microphones pointing at him (no face). Drawn with its own lines, so no dots on top. Use it at `size` 215 to 300 |
| `coins` | `label`: the number on the coin, 1 to 3 characters ("10", "$") |
| `flag` | `stripes`: list of greys, `vertical` |
| `stamp` | `text` (6 letters at most) |
| `tv`, `mic`, `papers`, `wall`, `moneybag`, `ship`, `treaty`, `quill`, `pin`, `house`, `car`, `train` | none |

## Movement: every beat draws something

Every beat needs at least one item that draws on or grows while its words are said: a `line` or `route` that
draws, a `measure`, a `bar`, a `pulse`, a `flow`, a `strike`, a `circle`, a `callout`, a `fill` with a wipe, or an
icon with an `anim`. `plan.py` prints a WARN for a beat with none. Stickers, notes and letters popping in do not count.
Between them, nothing on screen should sit still for more than about 1.5 seconds.

The map alone is never enough. `plan.py` also prints `WARN EMPTY` (and `check.py` prints EMPTY) when for half a
second or more nothing is on screen but the map and the caption card: no tag, bar, sticker, note, letters, route or
line drawing on. It happens most while the camera moves to a new shot, because the last beat's items leave at the
cut. Two fixes: keep the last beat's items on until the camera has moved (`"end": "L11:wall"`, a word in the next
line), and give the new shot something that draws on from its first moment (a bar filling, a line tracing).
Fills, map labels and the compass do not count, and neither does a line that is already drawn. An `end` cue must
reach past the camera move into the next shot's first item: a word in the next line (`"L11:wall"`) is the safest.

"3 or more things to look at" means things besides the map and the caption card (its fills, hatch and place names
are the background). plan.py checks the movement rule and EMPTY, not the count: count them on the stills.

Good pairings (the voice says it, the map shows it):
- a distance: `measure` from place to place with the number on its tag
- a length: the `line` traces with a `counter` at the pen tip, then a `bar` splits the total into its parts
- a span of years: a `bar` with `ticks` (one per year) and the two dates as `ends`, a `counter` on the years
- a broadcast or an alarm: `pulse` rings on the place or the sticker
- many people moving: a few `route` arrows converging, then a `flow` of figures through the place
- a wrong word: a red `strike` through the letters
- a small thing against a big thing: two `bar` cards on one scale, the small one a sliver (`min` pixels)

## Sounds

`auto_sfx` gives a sound to every item of a type (and `"caption"` to every new card). `"sounds"` adds sounds at cues.
Names are file names in `<story>/sounds/` or the kit's `sounds/` folder (see `sounds/README.md`).

## style

Colours and switches, all optional: `{"paper": "#e8e4da", "ink": "#1a1815", "yellow": "#d6a22a", "tag": "#e5b52f",
"vignette": 0.16, "grid": 1, "seaLines": 1, "landLines": 1, "rings": 5}`. `"caption": false` at the top level hides
the caption card.

Print feel switches (1 = on, 0 = off, numbers in between make them lighter):

| switch | default | What it does |
|---|---|---|
| `age` | 1 | brown foxing spots, faint stains and two soft fold creases on the paper |
| `misregister` | 1 | the yellow is printed a hair off the ink lines, like a real two-colour print |
| `bleed` | 1 | ink spreads a little into the paper |
| `boil` | 1 | cut-out letters shiver a little, 8 times a second, like stop-motion paper |
| `tape` | true | tape strips on the caption card, clippings and letter backings (`false` to drop them; a `ransom` item also takes `tape: false`) |
