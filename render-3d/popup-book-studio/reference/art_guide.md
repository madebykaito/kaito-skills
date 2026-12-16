# Art guide: book.json and the paper toolkit

A book is three things in the book folder: `book.json` (what stands where), `art/*.js` (what each sheet of paper looks like) and `sources.md` (the facts). The worked example is in `example/` (the same files as `starter/` in the skill): read `example/book.json` and two of its art files before you start. All sizes are centimetres.

## 1. The stage

An open spread is two pages, 36 wide and 32 deep, lying flat. In its middle is the **stage**, 25.4 wide: stage x runs from 0 (left) to 25.4 (right), 12.7 is the fold. **z** is depth: 0 is the far edge of the page, 32 the near edge (toward the lens). **y** is height above the page.

Every layer is one sheet of paper standing on the page along a hinge at its depth `z`. Its art is drawn on a sheet `w` wide and `h` tall: sheet x = stage x (for the default width 25.4), y = 0 is the hinge, y up. Whatever you do not cover with paper is a hole you can see through.

Depth slots that work (the example uses them on every spread):

| z | what |
|---|---|
| 1.0 | the sky card: `"stage": true, "w": 28.4, "h": 29.5` |
| 3.0 | far hills, far skyline |
| 4.4 to 9.8 | the landmark, in 3 to 5 layers 1.4 to 2.4 apart |
| 11 to 15 | near ground: slopes, lawns, trees, walls |
| 18 to 19.5 | people and animals |
| 22.5 to 23 | the front layer: bushes, big leaves, rocks |
| 30.4 | the fact tag (the engine puts it there) |

Rules the engine depends on: layers are listed from back to front; each is at least 0.3 (3 mm) in front of the one behind it (closer flickers); `z` stays between 1 and 23; `h` is at most 29.5; exactly one layer has `"landmark": true` (the layer that must read in one second).

Every layer is a card with a fold at x = 12.7, where the two pages meet. While it stands it is flat and the fold does not show. During a page turn its two halves swing back like wings and the whole card leans toward the reader, so the scene opens and closes sideways with the page. You draw nothing for this; two things follow from it: keep moving parts on one side of the fold (section 2), and expect the tall back sheets (the sky card above all) to reach past the book's edge for a moment in the middle of a turn.

### What the camera sees
At the moment of the still (tag up), in stage coordinates:

| | 9:16 (1080x1920) | 7:8 (1008x1152) |
|---|---|---|
| height visible on the sky card (z 1) | up to y = 26 | up to y = 21.5 |
| height visible at the landmark (z 9) | up to y = 26 | up to y = 22 |
| width at the landmark (z 9) | x 1.0 to 24.5 | x 0 to 25.4 |
| width at the front layer (z 22.6) | x 3.2 to 22.2 | x 2.2 to 23.2 |

The camera drifts about 1 cm sideways during the stay, so keep 1 cm of margin. In practice:
- **Landmark:** centred near x = 12.7, top at y = 14 to 18.4 (so the plane can pass over it in the 7:8 film, see `plane` below). Taller than 21 is cut in the 7:8 film.
- **Sky pieces** (sun, moon, clouds on wires): tops between y = 16 and 21.5 if they must be whole in both cuts. Higher ones show only in 9:16.
- **Front figures:** between x = 4 and x = 21.5.
- **The tag** stands at the front, 13.8 wide and up to 6 tall (11.6 x 5 in 7:8), and hides the middle of the front layers below about y = 6. Put the front layer's interesting things left and right of the middle (x 1 to 7, x 18 to 24.5), and stand people on something (a wall, a terrace, a slope) so their feet are above the tag: in the example the hikers stand on a wall 2.6 high at z = 18.
- **Hinges:** every sheet should reach its bottom edge with paper (a ground strip, a ridge), or you see a floating piece. `p.ridge` does this for you.

Do not trust the table over your eyes: render the still in both cuts and look.

## 2. book.json

```json
{
  "title": "7 WONDERS",
  "slug": "7_wonders",
  "cover": {"lines": ["7", "WONDERS"]},
  "turn": "right-to-left",
  "wing": 38,
  "spreads": [
    {
      "name": "The Great Wall of China",
      "fact": "All its walls add up to 21,196 km: more than halfway around the Earth.",
      "sky_piece": "rayed sun, turning",
      "tag": {"name": "GREAT WALL OF CHINA", "lines": [{"t": "all its walls: 21,196 km", "big": true}, {"t": "more than halfway"}, {"t": "around the Earth"}]},
      "colors": {"sky": "#BDE0E6", "sky2": "#D6EEE6", "hill1": "#6FA773", "stone": "#DDBB8E", "red": "#D9482F", "tag": "#C8402F"},
      "ground": {"type": "grass", "base": "#5E9A5E", "alt": "#548C56", "path": "#D9BE8E"},
      "plane": {"y78": 12},
      "layers": [
        {"id": "sky card", "art": "gw_sky", "z": 1.0, "w": 28.4, "stage": true, "h": 29.5, "mechs": [
          {"art": "m_sun", "type": "spin", "x": 19.6, "y": 23.6, "w": 8.4, "h": 8.4, "speed": 0.35, "col": "#FFD24A"},
          {"art": "m_cloud", "type": "sway", "x": 6.2, "y": 13.4, "w": 5.0, "h": 10.6, "amp": 0.045, "f": 0.33, "ph": 0.4} ] },
        {"id": "far mountains with the wall", "art": "gw_far", "z": 3.0, "h": 15.6},
        {"id": "the big watchtower", "art": "gw_tower", "z": 9.2, "h": 17.6, "landmark": true},
        {"id": "front pine and maple", "art": "gw_front", "z": 22.5, "h": 7.2}
      ]
    }
  ]
}
```

**Book:** `title`; `slug` (file names); `cover.lines` (1 or 2 lines; a first line of 1 to 3 characters is set as a big numeral); optional cover colours `cover.board`, `panel`, `spine`, `gold`, `ink` (the numeral), `cream` (the title), `sky`, `sun`, `hill`, `hill2`; `turn`; `wing` (how far the scenes' two halves swing back during a page turn, in degrees: 38 the tested default, 64 the double-doors look, 0 the first engine's tilt-up motion); optional `cover_at` (seconds: which frame becomes the cover picture; default the first spread with its tag up).

**Spread:**
- `name`, `fact` (the full sentence, for you and for `sources.md`), `sky_piece` (a note to yourself).
- `tag`: `name` in capitals (22 characters at most) and 2 or 3 `lines`. Letters, digits, `, . : % °` and a minus sign are fine (tested with the Windows hand-lettering face; on a computer without one the browser picks its own cursive face, so look at the tag in the still). One line is `"big": true` and carries the number (about 20 characters at most; "words: NUMBER" sets the words before the colon smaller). Plain lines hold about 24 characters. Every number on the tag must stand in this spread's section of `sources.md`.
- `colors`: any names you like; your art functions get this object as `C`. `tag` is required: the tag's accent colour (stitching and the big line), dark enough to read on cream.
- `ground`: `type` is one of `grass`, `jungle`, `sand`, `paving`, `water`, `snow`, `plain`; `base` and `alt` are its two colours (`path` adds a footpath on grass). For your own ground add `"art": "my_ground"` and write `ART.my_ground(p, g, { SW, PD, OX, Z })` (see `example/art/06_taj_mahal.js`).
- `plane`: where the paper plane crosses in the 7:8 film: `{"y78": 11}` is its height above the page at the tag moment, 7 to 19. In 9:16 it flies through the sky above the pop-up by itself. In 7:8 the sky is mostly out of frame, so the plane crosses in front of the scene: at the tag moment it is in the middle of the stage (x about 12.7), about 5 cm wide, between the landmark and the lens, and during the stay it travels from one side to the other. It will pass the landmark; you choose where:
  - **over its top:** keep the landmark's top at y = 18.4 or lower and use 17.5 to 19.2 (a height at the plane's depth looks about 15 % higher against the landmark's layer);
  - **in front of its foot:** 7 to 9;
  - **across a plain part of it** (a wall, a slope, the open sky beside a narrow tower): anything between.
  Look at the 7:8 still and the 7:8 scan. A spread can also have its own path: see Petra in `example/book.json`.
- `layers`: back to front. Each: `id` (a name for you), `art` (the function `ART.<art>`), `z`, `h`, optional `w` (default 25.4) and `x` (centre on the stage, default 12.7) for a narrow sheet, `landmark`, `mechs`.

**Moving parts** (`mechs`): small sheets of their own, glued in front of their layer. Each: `art`, `type`, `x`, `y` (where its pivot sits on the layer: sheet coordinates, or stage coordinates on the sky card), `w`, `h` (its own sheet), and per type:

| type | pivot | what it does | settings |
|---|---|---|---|
| `spin` | centre | turns | `speed` (radians per second, 0.2 to 0.4) |
| `sway` | bottom | rocks left and right: things on wires | `amp` (radians, 0.02 to 0.07), `f` (Hz, 0.2 to 0.6), `ph` (phase, so parts do not move together) |
| `bob` | bottom | bobs up and down and nods: animals | `amp` (cm, 0.04 to 0.1), `f`, `rot` |
| `slide` | bottom | slides sideways: water, mist, a boat, a train | `amp` (cm), `f` (0.1 to 0.35), `ph`, `slope`, `"pivot": "center"` |
| `drive` | bottom | drives off sideways | `v` (cm per second) |
| `rise` | bottom | rises slowly: a sun | `v` (cm per second) |
| `flutter` | left edge | a flag on its pole | `amp` (0.45), `f` (1.5) |
| `flap` | centre | wings: butterflies, small birds (keep them under 2.5 wide) | `amp`, `f`, `ph` |

Keep every moving part on one side of the fold: its whole sheet left of x = 12.7 or right of it (the layer folds there during every page turn; a part that reaches over the fold has to slide aside). The sky card's sun, moon and clouds too. `rise` with a negative `v` sinks (a setting sun). To make a ready-made part bigger or smaller, give it a bigger sheet (`w`, `h`); in a part you draw yourself, `p.x.scale(k, k)` at the top of its function scales everything after it.

`dz` is how far the part stands in front of its layer (default 0.4; 0.35 for animals; negative puts it behind). Other fields (`col`, `kind`, `flip`...) are passed to the part's art function. A hanging part's sheet is a wire with the thing at its top: `"y"` is where the wire starts (hide it behind a hill, y 12 to 17 on the sky card) and `"h"` is wire plus thing, so the thing's top is at y + h.

Ready-made parts in the toolkit: `m_sun` (`col`, `rays`), `m_disc` (a plain low sun: `col`, `col2`, `col3`, `rays`), `m_moon`, `m_star`, `m_cloud` (`col`, `two`, `ch` = cloud height), `m_bird` (`col`), `m_bolt` (a storm cloud with lightning), `m_flag` (`kind`: `pennant`, `tri` or plain; `col`, `col2`), `m_strip` (water; `"kind": "mist"` for mist; `col`, `col2`), `m_boat`, `m_train`, `m_vespa`, `m_camel` (`rider`), `m_llama`, `m_toucan`, `m_peacock`, `m_pigeon`, `m_butterfly`, `m_parrot`. Write your own the same way: `ART.m_whale = (p, C, M) => { ... }` draws on a sheet `M.w` by `M.h`.

## 3. Art files

One file per spread in `art/`, plus `art/cover.js`, each listed in `art/index.js`:

```js
// art/index.js
import './01_everest.js';
import './02_angel_falls.js';
import './cover.js';
```

```js
// art/01_everest.js
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

ART.ev_sky = (p, C) => {                      // the sky card: 28.4 wide, 29.5 tall
  skyCard(p, C.sky);                          // the card itself, with rounded top corners
  band(p, 19.5, 0.5, C.sky2);                 // a wavy band of a second sky colour from y = 19.5 down
  band(p, 12.0, 0.4, C.haze);
  p.x.translate((p.w - 25.4) / 2, 0);         // from here on x is stage x (the card is wider than the stage)
  E.cloud(p, 4.0, 26.0, 3.4, 1.3, '#FFFFFF', { sh: 0.2 });   // a cloud glued on the card
};
ART.ev_far = (p, C) => {                      // a far range: one ridge down to the hinge, lighter facets, snow caps
  p.ridge([[-0.6, 8], [3, 11], [6, 9.5], [10, 13], [14, 10], [18, 12.4], [22, 9.6], [26, 11]], C.far);
  facets(p, [[[8.4, 10.6], [10, 12.8], [11.2, 11], [10, 9]]], lighten(C.far, 0.2));
};
ART.ev_peak = (p, C) => {                     // the landmark: one clear outline, then what is glued on it
  const peak = [[-0.6, -0.6], [-0.6, 5], [5, 9], [9.5, 15.5], [12.2, 19], [14.6, 15.8], [19, 9.5], [26, 5.5], [26, -0.6]];
  p.poly(peak, C.rock, { rim: 0.045, jit: 0.05 });
  p.poly([[9.9, 15.2], [12.2, 18.8], [14.2, 15.6], [13.2, 14.4], [12.3, 15.6], [11.2, 14.2]], '#FDFEFF', { rim: 0.03, sh: 0.2 });  // snow cap
};
```

Each function draws ONE sheet. `p` is the Paper, `C` the spread's `colors`, the third argument the layer's (or moving part's) own entry from `book.json`. Later pieces lie on top of earlier ones: draw people before the wall they stand behind. Art must be the same every time: use `p.r()` / `p.rnd(a, b)` for randomness, never `Math.random`, never the clock. No images, no downloads, no text on layers (text ignores a sheet's transform; the only words in the film are the tag and the cover title, which the engine sets).

### Paper: the pieces
Coordinates are cm on the sheet, y up. Points are `[x, y]` pairs.

| call | what |
|---|---|
| `p.poly(pts, col, o)` | one cut-out piece. `o`: `jit` edge wobble (0.03; 0 for straight machine cuts, 0.05 for rock), `rim` light cut edge (0.04; 0 to switch off), `sh` shadow strength (0.3; 0.1 to 0.2 for small pieces, 0 for none), `grad` tonal shading (0.09; 0 for flat), `holes: [pts, ...]` |
| `p.rect(x, y, w, h, col, o)` | rectangle, bottom-left at x, y |
| `p.circ(cx, cy, r, col, o)`, `p.ell(cx, cy, rx, ry, col, o)` | circle, ellipse |
| `p.arch(x, y, w, h, col, { k })` | rectangle with a round top (`k: 1.3` = pointed): doors, windows, niches |
| `p.ridge(ctrl, col, o)` | a hill: a smooth curve through the control points, filled down to the hinge. Run the points past both sides (x from -0.6 to 26). `{ raw: true }` if the points are already a dense curve |
| `p.line(x1, y1, x2, y2, w, col, o)` | a thin strip: wires, poles, stems |
| `p.cut(pts, o)` | a real hole through everything drawn so far on this sheet |
| `p.clip(pts, fn)` | run `fn` with drawing limited to a shape (stripes on a cliff, a pattern on a blanket) |
| `p.w`, `p.h`, `p.r()`, `p.rnd(a, b)`, `p.pick(list)` | sheet size, seeded randomness |

Shape helpers (they return point lists): `curve(pts, seg)` smooth curve through points; `rectPts(x, y, w, h)`; `ellPts(cx, cy, rx, ry, n, a0, a1)` ellipse or arc; `archPts(x, y, w, h, k)`; `blobPts(cx, cy, rx, ry, p.r, irregularity)` an uneven blob; `cloudPts(cx, cy, w, h, p.r, bumps)` flat bottom, bumpy top; `leafPts(x, y, angle, length, width, droop, notch, p.r)`. Colours: `mix(a, b, t)`, `lighten(c, t)`, `darken(c, t)`.

### E: ready-made paper things
All take `p` first; x, y is the foot (bottom centre) unless noted; `h` is the height.

`E.cloud(p, cx, cy, w, h, col, { two })` · `E.sun(p, cx, cy, r, col, { rays })` · `E.tree(p, x, y, h, col, { col2, wide })` · `E.pine(p, x, y, h, col, { wide })` · `E.cypress(p, x, y, h, col)` · `E.umbrella(p, x, y, h, col)` (a stone pine) · `E.palm(p, x, y, h, col, { lean, n })` · `E.bush(p, x, y, w, h, col, { two })` · `E.grass(p, x, y, w, h, col)` (x = left end) · `E.leaf(p, x, y, angle, length, width, col, { droop, notch })` · `E.flower(p, x, y, r, col, { c2 })` · `E.rock(p, x, y, w, h, col)` · `E.bird(p, cx, cy, w, col)` · `E.person(p, x, y, h, { top, bot, skin, hair, hat: 'brim' | 'cap' | 'chullo' | 'scarf' | 'turban', hatCol, pack, arm: 'up' | 'out' | 'cam', long: true (a robe), flip })` · `E.llama(p, x, y, h, col, { blanket, graze, flip })` · `E.camel(p, x, y, h, col, { rider, flip })` · `E.toucan(p, x, y, h, { flip })` · `E.pigeon(p, x, y, h, col)` · `E.peacock(p, x, y, h)` · `E.cat(p, x, y, h, col)`.

People are 3 to 4.5 tall on the people layer and have no faces. For clothes `E.person` does not have (a hood, a diving suit), draw the person and glue pieces over it: `examples/extreme_earth/art/04_vostok.js` has a `parka()` that does this. Anything else you need (a penguin, a yak, a submarine, a dinosaur), draw from `p.poly` pieces the same way: look at `E.llama` in `engine/js/paper.js` for how little it takes (a body, four legs, a neck, a head, an ear, an eye).

### artkit: helpers for scenery
`skyCard(p, col)` · `band(p, y, amp, col)` a wavy horizontal band down from y · `facets(p, [pts, ...], col)` lighter planes on a hill or rock · `wall(p, curveOrPts, thickness, col, { mw, mh })` a wall with battlements along a curve · `tower(p, x, y, w, h, col, { win, door, bricks, merlons })` · `stripAlong(p, curve, thickness, col)` a strip under a curve (a road, a river bank) · `along(curve, step, (x, y) => ...)` do something every `step` cm along a curve · `crestY(curve, x)` the curve's height at x · `tinyFolk(p, [x, ...], y, h, [colours])` a row of small people · `stepPts(cx, y0, baseWidth, tiers, tierHeight, inset)` a stepped pyramid outline.

## 4. How to draw a spread that reads

1. **Silhouette first.** Write the landmark as one `p.poly` outline, render the still, shrink it in your head to a thumbnail. If the outline alone does not say what it is, fix the outline before adding anything.
2. **Split it in depth.** What is behind the main body (a far wing, a second peak, a back wall) goes on a layer 1.5 behind; what stands in front of it (a gate, columns, a stair, a foreground tower) goes 1.5 in front. Three sheets with small gaps read as a solid thing with real depth when the camera drifts.
3. **Big simple shapes, then small glued pieces.** 5 to 15 pieces for a far layer, 20 to 60 for the landmark. Repeat small pieces with a loop (windows, battlements, steps, tiles).
4. **Each layer lighter and cooler toward the back, darker and warmer toward the front.** The front layer is the darkest.
5. **Every layer shows.** After the still, ask of each layer: can I see it? If the layer in front covers it, lower the front one or raise the back one.
6. **Life on the front two layers.** 2 to 5 people (one pointing or taking a picture), one animal that belongs there, plants at the left and right edges.
7. **Two or more moving parts per spread**, and a sky piece no other spread has.
8. **The cover scene.** `ART.cover_scene = (p, K) => { ... }` in `art/cover.js` draws the book's landmarks as miniatures in a box 20.1 wide with y = 0 at the window sill; keep them below y = 11. Three or four ridges in the cover's hill colours, a mini landmark of 2 to 6 pieces on each. See `example/art/cover.js`.

## 5. The loop

```
"$PY" engine/make.py plan        # book.json, art names, sources
"$PY" engine/make.py still 2     # spread 2, both cuts, full size: about 20 s
"$PY" engine/make.py still 2 --fmt 9x16
```
Open `stills/9x16/still_02_*.png` and `stills/7x8/still_02_*.png` after every change. To watch the film move, run `"$PY" engine/serve.py` and open the address it prints in a browser (`?fmt=7x8` for the X cut, `?t=7.8` for one moment); stop it with Ctrl+C before rendering.
