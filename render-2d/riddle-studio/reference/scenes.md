# Drawing the scenes (renderer/paint.js)

Every shot in `shots.json` is one function in your `scenes/scenes.js`:

```js
const P = Paint;
function S_gold(ctx, t, T, sh, f) {   // t = seconds into the shot, T = its length, f = the frame number
  const b = sh.beats;                   // beat name -> seconds into the shot, timed to the spoken word by plan.py
  ...
}
```

It draws on a 2D canvas, from the frame number alone (no state kept between frames), so frames render in any order on several Chrome workers. The worked example is `examples/sinking_temple/scenes/scenes.js`: 18 shots in one flooded hall. Copy its structure: one `room()` that draws the world, one `finish()` for light and the clock, then a short function per shot.

## Coordinates and the camera
- **World units:** the 1080x1920 frame at zoom 1, y grows downward. Draw the world bigger than the frame (the 7:8 cut and the drifts see past the edges): the example's wall runs from x -420 to 1500.
- **`P.cam(ctx, c)`** sets the world camera: `c = {x, y, z}` (the world point at the centre, the zoom) or `[x, y, z]`. Use `P.drift(t, T, [x, y, z], [x, y, z])` so every shot moves. `P.shake(c, t, t0, amount)` jolts it.
- **`P.screen(ctx)`** switches to screen pixels for lettering that stays put. Lay it out with `P.W`, `P.H` and the overlay scale `P.U` (1 on 9:16, about 0.87 on 7:8), and `P.WIDE` (true on the 7:8 cut).
- **`P.toScreen(x, y)` / `P.toWorld(sx, sy)`** convert with the current camera.
- **The 7:8 X cut** is drawn again at 1008x1152, not cropped: every camera zooms out (`P.FIT.zoom` 0.74) and lifts. Tune one shot with `window.FIT78 = { S_board: { zoom: 0.66, lift: -64 } }`. A negative `lift` moves the picture down, which leaves room for lettering at the top.

## Timing things to the voice
- `P.pop(t, b.name)`: 0 before the beat, then an overshooting 0 → 1 (things pop in on their word).
- `P.prog(t, b.name, secs)`: a plain 0 → 1 ramp (a pen stroke, a door opening).
- `P.ease.sine / in / out / inout`, `P.lerp`, `P.clamp`, `P.sm`.
- `P.time(f)` is the global time in seconds, for things that run across shots (the clock, rising water).

## The library
**Light** (the look of the format: dark frame, light pools)
- `P.darkness(ctx, lights, a)`: darkens the whole frame except soft holes at `[{x, y, r, k}]` (world units, `k` 0..1 how open). Call it after the world and before the lettering.
- `P.glow(ctx, x, y, r, color, a)`: an additive soft light. `P.shaft(ctx, x, y0, y1, w0, w1, a)`: a moonbeam. `P.rays(ctx, x, y, dir, spread, len, a, color, t)`: god rays from a door or window. `P.motes(ctx, x0, y0, x1, y1, t, n)`: dust drifting in a beam.
- `P.vignette(ctx, a)`; film grain is added to every frame automatically (`window.NO_GRAIN = true` turns it off).

**Places**
- `P.stoneTex(name, w, h, {seed, block, wide, color, light, dark})` makes a stone-block wall texture once; draw it with `P.wall(ctx, tex, x0, y0, x1, y1)`.
- `P.door(ctx, x, yTop, yFloor, w, {open, light, emblem, metal})`: an arched doorway; `open` 0..1 sinks its stone slab into the floor, `light` 0..1 fills it with daylight.
- `P.plinth(ctx, x, y, w, h)`, `P.emblem(ctx, "sun" | "moon" | "star" | "key" | "eye", x, y, r, P.METAL.gold)`.
- **Water:** `P.water(ctx, level, t, {refl})` mirrors everything above the world line `level` into rippling water and tints it; call it after the room and before anything standing in the foreground. `P.fall(ctx, x, y0, y1, w, t)`: a stream of falling water with a splash. `P.caustics(ctx, x0, x1, y, h, t)`: light bands thrown on a wall.

**Characters**
- `P.guardian(ctx, x, feetY, h, {metal, eyes, mood, emblem, nod, rim, spec})`: a hooded metal figure with a staff. `metal`: gold | silver | bronze | stone. `eyes` 0..1 glow (they "speak" with their eyes). `mood`: "smug" (eyes narrowed) or "liar" (eyes go red).
- `P.figure(ctx, x, feetY, h, {lantern, walk, side})`: the viewer's silhouette seen from behind, with a lantern; `walk` = seconds for the step cycle.
- `P.lantern(ctx, x, y, r, k, t)` on its own.
- Need a dragon, a robot, a box, a clock tower? Draw it in your scenes.js with plain canvas paths: a silhouette shape, a gradient for the material (copy the guardian's `metal()` stops for anything shiny), one glow, and a rim light on the side the light comes from. Keep characters to readable silhouettes with glowing eyes and no mouths.

**Lettering and marks**
- `P.hand(ctx, text, x, y, {size, color, k, boil: f, weight, maxW, fitW, align, rot, font})`: lettering. Pass `boil: f` so it wobbles like hand-drawn animation, `k` to pop it in. `maxW` wraps it; `fitW` shrinks it until its widest line fits (use it on every top line so it clears the clock on the 7:8 cut); `"\n"` breaks lines.
- **Theme:** `window.THEME = "bright"` (the default) or `"dark"` at the top of scenes.js. Bright: ink lettering with a cream outline, ink pen strokes, clear water, cream dips and countdown card, a light warm vignette. Dark: bone lettering with a shadow, night water, black dips.
- **Lettering per world:** `window.LETTERING = "fell"` at the top of scenes.js switches every lettering call to IM Fell English SC (old storybook print, the Wonderland world); the default `"hand"` is Amatic SC (hand-lettered). One call can pass `font: "hand"`. The clock and the countdown digits are always hand-lettered, because old-style print figures read 1 as I.
- `P.pen(ctx, points, {k, boil: f, w, color})`: a hand-drawn stroke revealed 0..1 by `k` (underlines, links, braces, arrows). `P.loop(x, y, rx, ry, seed)` gives the points of a hand-drawn circle.
- `P.mark(ctx, "check" | "cross", x, y, r, {k, boil})`: a green tick or a red cross.
- `P.stamp(ctx, "LYING", x, y, k, {size, color, rot})`: a word that slams in, boxed.
- `P.title(ctx, lines, f, k)`: the title card lettering at the top. `P.timer(ctx, secondsLeft)`: the clock. `P.countdown(ctx, n, k)`: a full-screen ANSWER IN card, if you want it instead of the example's overlay.

## Shot patterns (all in the example)
- **The hook (`S_open`):** the widest, most striking view of the place, the title lettered over its dark top, the clock fading in on "minute".
- **The choice (`S_doors`):** hand-drawn loops around each option on its word, a "?" over each.
- **The speaker (`S_gold`):** close on one character (zoom 2.1-2.3, camera about 110 units below the eyes so the feet stay above the caption line), their eyes glowing on "says", the clue in two lines at the top, the key word underlined on its beat. Move between speakers with `slide_left`.
- **The board (`S_board`, `S_pause`):** everyone in one wide shot, each clue lettered above its speaker, the rule and the question at the top. The countdown sits on top of the board so a paused frame still shows the whole riddle.
- **The reasoning (`S_pair` ... `S_only`):** darkness on everything except the characters the step is about, ticks and crosses, a brace, a single big word.
- **The reveal (`S_goldlie`, `S_opendoor`):** a stamp on the liar, then the answer acted out with light.
- **The punchline (`S_end`):** close on a character for the wry last line, then a dark end card.

## Gotchas
- **Overlays after `finish()`**: the darkness covers everything drawn before it, so draw lettering after it, in screen space (`P.screen(ctx)`) or after `P.cam()` again for lettering pinned to the world.
- **The water mirrors the whole canvas above the waterline.** Draw the room, then `P.water()`, then the foreground and the lettering, or the lettering gets mirrored too.
- **A canvas transform persists.** `P.cam()` and `P.screen()` set it with `setTransform`; wrap one-off changes (alpha, clip, composite) in `ctx.save()` / `ctx.restore()`.
- **Big textures are made once per page** with `P.tex()` / `P.stoneTex()`; never build one inside a shot function without a cache name.
- **Speed:** the example renders about 2.6 frames a second with 6 Chrome workers on a 6-core CPU (about 11 minutes for 55 s at 9:16, less for 7:8). The water reflection and full-frame darkness cost the most; skip `P.water()` in shots that don't show water.
