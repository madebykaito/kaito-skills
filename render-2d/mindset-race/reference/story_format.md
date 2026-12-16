# story.json

One file per video, in the story's folder. `plan.py` checks it and fills in every default. A full example is
`examples/thin_ice/story.json`.

```json
{
  "slug": "thin_ice",
  "title": "WHO CROSSES THE ^ICE?^",
  "end_title": "WHICH ONE ARE ^YOU?^",
  "duration": 32.4,
  "end_at": 29.6,
  "accent": "gold",
  "palette": "white",
  "set": { "backdrop": "night_mountains", "ground": "ice", "weather": "snow", "length": 2.6,
           "props": [ {"type": "sign", "x": -0.09, "text": "THIN ICE"}, {"type": "flag", "x": 1.02} ] },
  "lanes": [
    { "name": "MADNESS", "events": [ {"t": 0, "do": "walk", "to": 0.12, "dur": 2.6}, {"t": 4.1, "say": "HAHA. IT'S JUST ^ICE.^"} ] }
  ]
}
```

## Top level

| Key | Default | What it does |
|---|---|---|
| `slug` | folder name | the video's file name: `out/<slug>.mp4` |
| `title` | | the question on top, all capitals. `^WORD^` is the accent colour (the goal word), `*WORD*` red. A `|` splits it into two lines (keep one line when it fits) |
| `end_title` | `WHICH ONE ARE ^YOU?^` | replaces the title at `end_at`; its `^WORD^` uses `end_accent` |
| `duration` | 34 | seconds. 32 to 36 is the sweet spot |
| `end_at` | duration - 2.6 | when the end title fades in |
| `accent` | `gold` | the title's goal word, rank tags and the default flag colour: `gold`, `orange`, `red`, `ice`, `green` or a `#hex` |
| `end_accent` | `orange` | the end title's last word |
| `palette` | `white` | `white`: white glowing figures, red labels for red names (the classic look). `colour`: each figure and label in its mindset's colour (MADNESS lime, OBSESSION red, DISCIPLINE blue, MOTIVATION yellow) |
| `figure_size` | 0.6 | figure height as a share of the lane's height |
| `fade_in` | 0.3 | seconds of fade from black at the start |
| `speech_y` | 66 | the row (px from the lane's top) where lines are typed |
| `events` | `[]` | whole-video events: `{"t": 9, "card": "30 DAYS LATER", "dur": 1.5}` (a black full-screen card), `{"t": 3, "subtitle": "DAY 1"}` (a line under the title; `""` clears it), `{"t": 20, "weather": "rain"}` |
| `auto_sfx` | true | sound.py places effects from the events; false turns that off |
| `sounds` | `[]` | extra effects: `{"t": 12.4, "cue": "bell", "gain": -6}` plays `sounds/bell.mp3` |
| `beats` | made by plan.py | your own still-check moments: `[{"t": 4.2, "label": "first crack"}]` |

## The set (shared by every lane)

| Key | Default | Choices |
|---|---|---|
| `backdrop` | `void` | `night_mountains` (a few stars, snowy ridges; a moon with `"moon": true`), `cave` (cobbled rock, a black tunnel band), `brick` (a cell wall), `city` (skyline, lit windows), `forest` (tree rows), `room` (wall, window, lamp), `factory` (girders, pipes, warm haze), `void` (dark gradient) |
| `ground` | `concrete` | `ice` (a thin sheet over black water, shores at both ends, holes can open), `snow`, `rock`, `concrete`, `wood`, `water` (set `water_level`), `grass`, `sand`, `none` |
| `weather` | `none` | `snow`, `rain`, `embers`, `dust`, `fog`, `none` (`weather_amount` scales it) |
| `length` | 2.4 | the course in lane widths. Longer = more camera travel |
| `start`, `end` | 0.35, 0.5 | room before the start line and after the goal, in lane widths |
| `camera` | `follow` | `follow`: each lane's camera trails its own figure. `fixed`: the whole course in view (then use `length` 1) |
| `follow` | 0.42 | where the figure sits across the lane when followed |
| `ground_y` | 0.85 on ice/water, else 0.88 | the ground line as a share of the lane's height |
| `light` | on | each lane is lit at its figure and falls off into darkness at the edges; `"none"` turns it off. `light_color` (default warm `#ffb878`), `light_falloff` (0 to 1, default 0.6) |
| `moon` | false | `true` puts a moon in the `night_mountains` sky |
| `breath` | true | on `ice` or `snow`, small breath puffs in the cold; false turns them off |
| `red_wash` | true | a lane going extreme (glow or evolve) flashes red and keeps a faint red pulse; false turns it off |
| `props` | `[]` | things on the course, drawn in every lane (below) |

### Props

Every prop has `type` and `x` (a course fraction: 0 = start line, 1 = goal; negatives sit before the start, above
1 after the goal). Optional: `id` (so lane events can move, open, hide, show, hit or break it), `front: true`
(drawn over the figure), `hidden: true` (starts hidden; a `show` event brings it in), `open: true` (a door that
starts open).

| Type | Options |
|---|---|
| `pine` | `h` (px, default 150) |
| `flag` | `h`, `color` (default the accent) |
| `campfire`, `fire` | `fire`: `w`, `h` |
| `lamp`, `bulb` | `h` |
| `sign` | `text` |
| `door` | `w`, `h`, `label`; a lane event `{"t": 20, "prop": "door1", "open": true}` swings it open with light |
| `rock_face` | the face being dug; everything right of `x` is rock |
| `diamonds`, `chest`, `trophy` | prizes. `diamonds`: `w`, `h`, `n` |
| `brick_wall` | `w`, `h`. Lane events `{"t": 6, "prop": "w1", "hit": true}` add cracks (more with every hit); `{"t": 22, "prop": "w1", "break": true}` brings the whole wall down with light pouring through |
| `wall`, `crate`, `boulder` | `w`, `h`; `crate`: `s`; `boulder`: `r`. Move one with `{"t": 9, "prop": "b1", "to": 0.6, "dur": 3}` |
| `bar` | a pull-up bar: `w`, `h` |
| `ladder`, `rope` | `h`; `rope`: `x2`, `y`, `sag` |
| `pit` | a gap in the ground: `w` |
| `finish` | a gate with `text` |
| `bench`, `fence` | `fence`: `x2`, `h` |
| `text` | `text`, `y`, `size`, `color` (writing on the scene) |

A lane can have its own props too: `"props": [...]` inside the lane, same format.

## Lanes

```json
{ "name": "DISCIPLINE", "held": "pole", "hat": "beanie", "hat_color": "#3a4a66", "start": -0.04, "events": [ ... ] }
```

| Key | Default | What it does |
|---|---|---|
| `name` | | the label, capitals. ANGER, OBSESSION, RAGE, MADNESS, INSANITY, MANIA, FURY get a red label and red lines |
| `red` | from the name | force the red label on or off |
| `color` | from the name | the figure's colour when `palette` is `colour` |
| `start` | 0 | where the figure stands at 0 s (course fraction) |
| `held` | `none` | `pickaxe`, `pole`, `torch`, `lantern`, `hammer`, `shovel`, `phone` |
| `hat` | `none` | `helmet` (with a lamp), `beanie`, `cap`, `headband`; `hat_color` |
| `hands_at` | 1.3 | for `hang`: how high the hands hold on, in figure heights |
| `events` | | everything that happens in this lane, each with `t` (seconds) |

## Lane events

Each event has `t` and one main key. Several events can share a `t`.

### Actions: `{"t": 5.4, "do": "walk", "to": 0.34, "dur": 2.4}`

The figure keeps doing the last action until the next one. With `to` it moves to that course fraction over `dur`
seconds (default: until its next action), its feet stepping in time with the distance. `at` jumps it to a place
without walking. `face: "left"` turns it around (moving left turns it by itself). `y` lifts it (figure heights) or
sinks it below the ground (negative), eased over `dur`.

| Moving | Standing | Down | Extreme | With things |
|---|---|---|---|---|
| `walk` | `idle` | `fall` (falls flat) | `laugh` | `dig` (with `held: pickaxe`; chips fly) |
| `run` | `look` (hand over eyes) | `lie` (face down) | `yell` | `test` (pokes the ground ahead with `held: pole`) |
| `sneak` (slow, careful) | `point` | `lie_back` | `stomp` | `punch` |
| `walk_back` | `shiver` | `knocked` (knocked onto the back) | `flex` | `push`, `pull` (moving, leaning) |
| `stumble` | `balance` (arms out) | `crawl` (moves) | `celebrate` | `hang`, `hang_tired` (hands on a bar at `hands_at`) |
| `slide` (skating) | `kneel` | `getup` | | `climb` (use `y` to go up) |
| `jump` (on the spot) | `sit` (hugs knees) | `dizzy` (sitting, swaying) | | `carry` (arms up), `carry_friend` |
| `leap` (moves) | `sit_back` | `fall_through` (drops through the floor: use with `y: -1.6`, `dur: 0.5`) | | `frozen` (stiff, arms up) |

### Lines: `{"t": 3.1, "say": "FASTER. *FASTER.*"}`

Typed letter by letter (20 a second, `speed` to change) on the lane's speech row above the speaker, held 1.4 s after
the last letter (`hold`), then faded. Capitals, 2 to 6 words. `*WORD*` red, `^WORD^` accent. `x` (0 to 1 across the
lane) pins it somewhere else.

### Effects: `{"t": 8.6, "fx": "crack", "x": 0.36, "size": 1.2}`

`x` is a course fraction (default: where the figure is at `t`), `size` scales it, `h` lifts it (figure heights;
a `crack` with `h` runs up a wall), `dur` for the ones that last.

| Effect | What it draws |
|---|---|
| `crack` | white cracks spreading across the ground, they stay |
| `splash` | water drops and a ring |
| `bubbles` | bubbles rising where someone went under (`dur`) |
| `shatter` | puff + ice shards flying |
| `poof` | a cartoon puff of smoke (the fall-out in place of anything gory) |
| `dust`, `chips`, `sparks` | small particles |
| `impact` | a white star flash for a hit |
| `flash` | the payoff light burst: glow, a horizontal streak, rays (put it on the winner) |
| `rays` | soft light rays behind the winner (lasts) |
| `stars` | dizzy stars circling the head (`dur`) |
| `sweat` | sweat drops (`dur`) |
| `zzz` | sleeping z's (`dur`) |
| `exclaim`, `question` | a `!` or `?` over the head |

### State changes

| Event | What it does |
|---|---|
| `{"grey": true}` | the lane fades to grey: this one quit. `{"grey": 0.6}` greys it part way, so the quitter (and the goal just past it) stay readable |
| `{"dim": true}` or `{"dim": 0.35}` | darkens the lane (the end, for everyone but the winner) |
| `{"glow": true}` / `false` | red electric outline on the figure (going extreme) |
| `{"evolve": "INSANITY"}` | the lane goes black for 1 s with the new name in big glowing outline letters and the figure in outline; then the label reads the new name and the figure glows red |
| `{"tint": "red"}` | the figure turns red without the card |
| `{"rank": "1ST"}` | a tag after the label: `• 1ST` |
| `{"block": true}` / `false` | an ice block around the figure (false: gone; add a `shatter`) |
| `{"hole": 0.34, "w": 170}` | opens a hole in an `ice` or `water` ground (`true` = where the figure is) |
| `{"held": "torch"}`, `{"hat": "cap"}` | changes what it holds or wears |
| `{"drop": true, "item": "pickaxe"}` | it drops what it holds; the item lies where it fell |
| `{"prop": "door1", "open": true}` | opens a door prop; `"to": 0.6, "dur": 3` moves a prop; `"hide": true` / `"show": true`; `"hit": true` / `"break": true` on a `brick_wall` |
| `{"zoom": 1.4, "dur": 0.6}` | the lane's camera punches in (1 = normal) |
| `{"shake": true, "dur": 0.5, "amp": 7}` | the lane shakes |
