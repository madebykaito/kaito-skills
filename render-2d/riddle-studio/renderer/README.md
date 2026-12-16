# The renderer

- `paint.js`: the drawing library (`Paint`): camera, light pools, stone, doors, water with reflections, the guardian and the lantern figure, hand lettering and marks, the clock, the transitions, and `Paint.render(f)`, which draws frame `f` of `build/plan.json` on one `<canvas>`. Every frame is rebuilt from nothing, so frames can be rendered in any order and in parallel. `reference/scenes.md` lists every function.
- `render.py`: builds `build/page/page.html` (the plan, `paint.js`, the Short's `scenes/scenes.js` and the fonts: Amatic SC for the lettering, Nunito) and screenshots it frame by frame in headless Chrome, Edge or Chromium over the DevTools protocol. Each worker is its own browser with its own profile and port, so several renders on one computer never collide.

```
PY render.py stills [--shots 0,4,9] [--frames 640,700] [--at 0.85]  one frame per shot -> build/stills/sheet.jpg
PY render.py frames [--workers 6]                                    every frame -> build/frames/
PY render.py frames --size 1008x1152 --out frames_x                  the X cut's own 7:8 frames -> build/frames_x/
```

The contract with the rest of the pipeline:
- It reads `build/plan.json` and writes exactly `plan["frames"]` PNGs named `f00000.png`...
- Finished frames are kept while the plan, `scenes/` and this folder are unchanged (a hash in `.key`); any change starts over.
- It never draws captions: `encode.py` burns them in from `build/timing.json`.

Speed on a 6-core desktop CPU: about 2.5 frames a second with 6 workers on the example's busiest scenes, so 55 s of 9:16 takes about 11 minutes and the 7:8 cut about 7. The water reflection and the full-frame darkness cost the most; leave `P.water()` out of shots that don't show water.
