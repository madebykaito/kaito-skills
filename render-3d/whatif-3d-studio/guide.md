# Guide: make ONE "How a Hole in Your Yard Becomes a ___" 3D Short (free tools only)

This folder is a one-video studio. Follow this file top to bottom. You'll make **one** finished vertical 3D explainer Short, 60 to 75 seconds, in the format that took one new page from zero to 57 million TikTok views in 18 days (its first video, "How a Hole in Your Yard Becomes a Swimming Pool", has 13.1M on TikTok and 7.7M on YouTube).

The format:
- A suburban house and a striped lawn sit above a block of soil cut open like a cake, so we see underground in cross-section.
- A calm male narrator "builds" an everyday thing step by step: "If you dig a hole in your yard and fill it with water, you have a pool. But... So you... This is a ___."
- One word of caption at a time, mid-screen.

**Hard rules**
1. **One video.** No series, no "part 2", no channel plan. One video that is as good as the best one on that page.
2. **Free only.** Blender, Python packages, the Kokoro voice model and CC0 assets from Poly Haven. Nothing that needs an account, an API key, a card or a login. If something asks for one, stop and use the free path here.
3. **Voice: Kokoro `am_michael`.** It's the calm male narrator voice. If Kokoro fails, fix the install (step 1). The script falls back to other voices by itself, but a fallback voice is a failed video; `check.py` fails it.
4. **True facts only.** Every "But" and every "This is a ___" must be real engineering. If you're not sure a fact is right, cut it.
5. **Never paint over problems.** If a frame looks broken, fix the scene and re-render it. Captions and music don't hide anything.

Times below are for a PC with an RTX 3070. Slower GPUs take longer, but every step works on any GPU or Apple Silicon.

---

## 1. Setup (10 to 15 min, once)

1. The kit (`kit/`) and the examples (`examples/`) are already in this folder. Copy the whole folder to a work folder and work there: your `story/` goes next to `kit/`.
2. Choose where the big downloads live: `export WHATIF_ROOT=~/.cache/whatif-3d-studio` (the default for `sh kit/setup.sh`). The kit then keeps its venv and its 570 MB of assets there, not in the folder. If `WHATIF_ROOT` is not set, the assets go to `./assets/`.
3. Mac / Linux: run `sh kit/setup.sh`. It makes the venv (`kokoro-onnx soundfile faster-whisper edge-tts numpy pillow imageio-ffmpeg`), downloads the assets (step 5) and finds Blender (step 4). Windows: `python -m venv .venv`, then `.venv\Scripts\python -m pip install kokoro-onnx soundfile faster-whisper edge-tts numpy pillow imageio-ffmpeg`. Below, `PY` means that venv's python.
4. Blender: run `PY kit/blender_path.py`. It prints the path of a Blender 4.2+ it found, or downloads the free portable Blender 5.2 into `./blender/` (about 350 MB, no account). Below, `BLENDER` means that path. On a Mac with no Blender, install it from blender.org first.
5. Assets: `PY kit/fetch_assets.py`. It downloads about 570 MB once:
   - the Poly Haven sky, textures and models (CC0);
   - the Nunito font (OFL);
   - the Kokoro voice model (Apache-2.0).

   Run it again if anything failed.
6. Smoke test: copy `examples/smoke` to `smoke/`, then run `PY kit/voice.py smoke`, `BLENDER -b --factory-startup --python kit/build.py -- smoke --stills 0.5,3` and look at the JPGs in `smoke/stills/`: a yard with a hole and a hose.

## 2. Pick the premise (10 min)

Pitch **10** everyday things that can be "built" in or under a backyard, then score each 1 to 5 on these five points:
- **Everyone has one or has seen one**, and has wondered how it works. Toilets and pools beat bank vaults.
- **There are 5 to 7 real "But" problems**, each with a real fix that has a name ("This is a hydrostatic valve").
- **There's one "huh" fact**, the kind people repeat to a friend. "That pipe on your roof is not a chimney, it's how your toilet breathes."
- **It can be shown with the kit**: holes, boxes, pipes, water, layers, arrows, flows, moving parts. Things that happen underground or in the yard work best.
- **The last shot is satisfying**: a finished, pretty thing.

Skip what the original page already made: swimming pool, toilet, septic tank, running water (well), refrigerator, fireplace, road, roof, air conditioner, washing machine, stove, shower, dishwasher, clothes dryer, central heating, house electricity, garage door, foundation, hot tub, front door, vending machine, water tower, car wash, gas station, sprinkler system, escalator, fire hydrant, roller coaster, storm shelter, bank vault, bowling alley, traffic light, ATM, railroad crossing, claw machine, tower crane, soft-serve machine, automatic door, garbage truck, ice rink, elevator, airport baggage system, concrete mixer truck, airplane toilet, water slide. Also skip the pond: it's this kit's worked example.

Ideas that fit: a basement, a rainwater cistern, a compost heap, a root cellar, a geothermal heat pump, a French drain, a fence post (frost heave!), a driveway that doesn't crack, a sinkhole repair, a koi-free wildlife pond, a retaining wall, a buried oil tank, a lightning rod and ground. Write your 10, keep the top scorer, and give the reason in one line.

## 3. Write the script (15 min): `story/script.json`

The engine of every video in this format:

1. **Line 1:** "If you [the naive way], you have a [thing]." The naive way is concrete and a bit funny: dig a hole, fill it with a hose.
2. **5 to 7 rounds** of
   - "But [a real failure, said as a picture]." (by morning the water has soaked into the dirt)
   - "So you [the real fix]." (lay a rubber sheet over a bed of sand)
   - "This is a [named part]." (a liner)

   Each failure is caused by the last fix or by nature, never random. Not every round needs the "This is" line, but at least 4 do.
3. **One twist:** "And that [everyday sign] is not [what people think]. It is [the truth]." Or an equally surprising "because" fact (water is heaviest at four degrees).
4. **The end:** "Add [2 small finishing touches]. Congratulations, you have built a [thing]."

Length: **240 to 270 words.** At Kokoro speed 1.22 that's about 66 to 74 s. Words only: say numbers the way they're spoken ("four degrees", "two feet"). Short plain sentences. No "imagine", no "let's", no questions.

Then a **fact-check pass**. List every claim, mark each one sure or unsure, and rewrite or cut every unsure one. Keep the list in `story/facts.md`.

Four rules from blind ratings of earlier runs:
- **Every fix solves its own problem.** "Roots grow in, so you flush it with a hose" fails: a hose doesn't stop roots.
- **Name the part in at least 4 rounds** ("This is a first-flush diverter"). Give those lines `"pause": 0.3`, so the name lands before the next sentence.
- **Keep the last line short and on topic:** "Add [one finishing touch]. Congratulations, you have built a [thing]." No tangents and no fragments.
- **No round without a picture.** If you can't show it with the kit, cut it.

Format: one beat per line, each with a short unique `id` (you'll key the animation to it):
```json
{ "title": "How a Hole in Your Yard Becomes a Pond", "voice": "am_michael", "speed": 1.22,
  "lines": [ {"id": "open", "text": "If you dig a hole in your yard and fill it with a hose, you have a pond."},
             {"id": "leak", "text": "But by morning, the water has soaked into the dirt, and the hole is empty again."} ] }
```

## 4. Voice (2 min): `PY kit/voice.py story`

This writes `story/narration.wav` and `story/timing.json` (every word's start and end, measured). Check the last lines it prints:
- `voice: kokoro` (anything else means the install is broken: fix step 1, don't continue);
- 64 to 76 s.

If it's too long, cut words. Don't speed the voice up past 1.25.

## 5. Build the scene (the main work, 45 to 90 min): `story/scene.py`

`scene.py` has one function, `build(W, T)`. `W` is the kit (`kit/world.py`), `T` is the timing. It builds the 3D world, animates it on the narration, and returns the camera shots. The pond example in section 8 is a complete, working scene: read it fully before writing yours. It shows every technique below.

### 5.1 The world
- **Units and axes.** Metres, Z up, the lawn at z = 0.
- **The cut face is the plane y = 0.** The camera always stays at y < 0 and looks toward +y. Underground things show only when they touch the cut face (y between 0 and about 0.05) or sit inside an open hole. A pipe meant to be seen in the soil runs at y = 0.02. A tank cut open shows its inside when it starts at y = 0.
- `W.yard()` builds the standard set:
  - the soil block, 30 x 16 x 16 m, cut open at y = 0;
  - the striped lawn;
  - the two-storey house (front wall at y = 9.8, spanning x -5.2 to 6.3);
  - the patio at y 7 to 9.7;
  - the neighbours, the back fence, trees, shrubs, a gnome and pots.

  Keep your build between x -6 and 6, y 0 and 6.
- **Holes.**
  - `W.hole(name, ("box", (sx, sy, sz)), loc=(x, y0, 0), t0, t1)` digs a box hole from the lawn down, opening through the cut face.
  - `("prism", profile, depth)` digs any cross-section, e.g. a stepped pit. A profile is a list of (x, z) points going around the outline, with the top points at z = 1.0 so the cut starts above the lawn.
  - With `t0`/`t1` it's dug on screen, with flying dirt clods and a growing dirt pile: `extra=dict(pile=(x, y), start=0.3, arc=1.3)`.
    - `start` makes frame 1 show a hole already part dug.
    - `arc` is how high the clods fly, in metres. Keep it low, so they visibly come out of the hole and not past the upstairs windows.
- **Organic holes** (ponds, craters, sinkholes, anything natural). A rectangle reads as a man-made pool, so keep box holes for built things (tanks, footings, basements).
  - `OUT = W.blob(cx, cy, rx, ry)` is a natural outline. Put its centre close behind the cut face (`cy` about 0.6), so the cut passes through the deep middle.
  - `W.pit(name, OUT, levels, t0, t1, extra)` digs it, with levels = `[(scale, depth), ...]`, e.g. `[(1.0, -0.04), (0.95, -0.38), (0.72, -0.42), (0.6, -1.3)]` for a plant shelf and a deep middle.
  - `W.pit_shell(name, OUT, levels, thick, mat, inset=)` is a lining (sand, rubber, concrete). `W.pit_liquid(name, OUT, levels, mat, keys, inset=)` is the water: it returns body, level box and shape.
  - `W.pit_cap(name, OUT, z, thick, mat)` is ice or a lid. `W.inside(OUT, scale, n)` gives spread-out points (lilies, plants), `W.outline_points(OUT)` gives the edge (stones), and `W.clip_to(layer, shape)` keeps a cut-face layer inside the water.
  - The example pond uses all of these.
- **Things.**
  - `W.box`, `W.cyl`, `W.sphere` and `W.prism` make shapes. Box and cylinder pivots sit at the bottom by default.
  - `W.pipe(name, points, r, mat, t0, t1)` makes a pipe through 3D points, growing along its path during t0 to t1.
  - `W.instance("asset", loc, scale, rot_z)` places a Poly Haven model. Real sizes: `rock_09` is a 14 cm pebble, so scale it 4 to 10; `rock_moss_set_01` is an 8 m rock garden, so scale it 0.3; `grass_medium_01` is a 5.6 m row of grass clumps; `island_tree_01` and `tree_small_02` are 5 m trees; `garden_gnome` is 0.6 m.
  - `W.lining(name, profile, back, thick, mat, t=)` is a shell lying on a hole's walls: a sand bed, a liner, a concrete shell. `W.inset(profile, d)` shrinks a profile.
  - `W.liquid(name, profile, back, W.M("water"), [(t, surface_z), ...])` fills a container. The level moves between keys, and the cut face shows the water in section.
  - `W.overlay(name, (x0, x1, z0, z1), mat, t0, t1, how, cut=hole)` lays a tinted patch on the cut face: wet soil, groundwater, heat, cold layers. `cut=` keeps it off an open hole.
- **Materials.** `W.M(key)` has:
  - photo materials: soil, grass (with a SNOW factor), plaster, roof, concrete, gravel, pavers, wood, brick, mud, sand, rock, rust, steel;
  - water: water (depth-shaded, with moving caustics and ripples, and an ALGAE factor that turns it murky green), ice (frosted and cracked), flow (water droplets), falls, foam;
  - pipes and fabrics: drainpipe (black corrugated with holes), fabric, fabric_black;
  - plastics and paints: pvc, green_plastic, blue_plastic (textured), glass, trim, black_rubber, tar, copper, red, orange, white, leaf;
  - helpers: arrow, arrow_blue, arrow_red, groundwater, wet, air.

  Make your own with `W.plastic_mat(name, (r, g, b))` (tanks, boxes, pumps), `W.foam_mat(name, (r, g, b))` (sponges, insulation), `W.tex_mat(name, folder, size, tint=)` (any Poly Haven texture in assets/tex) or, for small parts only, `W.flat(name, (r, g, b), ...)`.
- **Gravel.** `W.gravel(name, ((x0, x1), (y0, y1), (z0, z1)), t=)` makes a gravel bed with hundreds of real 3D stones on its cut face and top. Never show gravel as a flat textured box.

### 5.2 Animation: every line gets an event that lands on its key word
- **Timing.**
  - `T["id"]["start"]` and `T["id"]["end"]` give a line's start and end.
  - `T.word("id", "word")` gives the moment that word is spoken. Key events to words: the liner drops on "sand", the fish arrive on "fish".
  - `T.end` is the video's end.
- **Arrivals.** `W.appear(obj, t, how)` with `pop | grow_z | rise | drop | slide_x | slide_y`. Nothing should just appear; `drop` adds a thud sound by itself. `W.vanish(obj, t, "pop" | "sink")` takes it away. `W.hide_from` / `W.show_from` toggle it.
- **Moves.**
  - `W.move(obj, t0, t1, loc=, rot=, scale=)` glides it.
  - `W.follow(obj, t0, t1, fn, face="xy")` drives it along any path you write as `fn(s) -> (x, y, z)`: swimming fish, a rolling ball, a truck. `face="xy"` keeps it level while it turns; `face=True` also pitches it up and down.
  - `W.level(obj, [(t, fraction)])` raises or lowers anything with its pivot at the bottom (fill, a coat of tar, ice).
- **Explaining forces.** These are the format's signature: white or blue block arrows that push, and water that streams through pipes.
  - `W.arrows(name, [starts], direction, t0, t1)`
  - `W.flow(name, points, t0, t1, n, size)` streams droplets stretched along their path. For a pour, use 10+ drops of size 0.025 to 0.04. For air, use `mat="air"`.
- **Effects.**
  - `W.bubbles`, `W.swarm` (insects, bacteria), `W.rain`, `W.chunks` (a cave-in).
  - `W.key_value(material_or_world, node, [(t, value)])` animates a factor: `W.M("water")` "ALGAE", `W.M("grass")` "SNOW", the world's "SKY" brightness.
- **Sound.** `W.sfx(kind, t, vol, dur)` with dig, thud, pop, splash, pour, bubble, whoosh, click, hum and chime. Use 5 to 15 cues; digging adds its own.

### 5.3 Camera: cut every 1.5 to 2.5 s, always moving
- `W.view(kind, F, t0, t1, push=0.1, slide=0.4)` is one shot around a focus point `F`, gliding in by `push` and sideways by `slide`. The kinds:
  - **wide:** the house, lawn and section, the classic frame;
  - **section:** the cut face head-on;
  - **close:** near the action;
  - **left / right:** three-quarter views;
  - **high:** looking down into the hole;
  - **house:** lawn level, looking at the house and sky.
- Return a list of shots that covers 0 to `T.end` with no gaps. Give each line 1 to 3 shots, new framing on each new action, and alternate the slide direction. Most shots should show the lawn edge with the section below and the house above. Close shots are for details.
- **The first shot** is `wide`, with the dig (`start=0.35`) already throwing dirt in frame 1. Put the dirt pile in frame (`pile=(x, y)` within about 4 m of the hole), so the clods fly out of the hole and onto it.
- **The last shot** starts on "Congratulations". Make it a push-in on the finished thing that ends within 1 to 2 s of the last word: the video ends 1.0 s after the voice.

### 5.4 Look rules: what blind raters called "cheap" in earlier runs (all are fixable)
1. **Anything bigger than a hand needs a real material:** a photo texture, `plastic_mat`, `foam_mat` or water. A flat colour on a tank, a box, a slab or a pipe is the most common reason a run failed.
2. **Water is always `W.M("water")`, inside `W.liquid` or `W.pit_liquid`** (they keep it inside its hole and behind the cut face). A free water plane pokes through the section, and raters count that as a fault. Puddles on the lawn are a darker, glossier patch of grass, not glass discs. Never show water as an opaque grey or white slab. Show muddy water with the ALGAE factor or a brown `W.tex_mat` on a liquid, not a flat colour.
3. **Streams are `W.flow` droplets, never white balls.** Bubbles stay small (`W.bubbles`, 2 to 4 cm).
4. **Don't tint the whole soil block** (blue for groundwater, dark for wet). Use `W.overlay` on a band, with a clear top edge (the water table) and arrows. Most of the photo soil stays visible.
5. **Debris and stones are irregular:** `W.instance("rock_09", ...)` at scale 3 to 8, `W.gravel`, or the dig's clods. No smooth pills, cubes or spheres standing in for leaves or droppings: if you can't make it look real, show it with arrows and a word instead.
6. **Animals and people only if they hold up at full size.**
   - Give each one its own lane, so no two ever touch, and keep them level with `face="xy"`.
   - Build fins and tails into the body mesh as shaped triangles, like the koi in the example. Never stick thin boxes or planes on as fins: they render as opaque squares, and raters count that as a fault.
7. **Keep the key detail out of the caption band.** Captions sit at 52% of the height, so frame each shot with the subject above or below that line.
8. **Natural things get natural shapes:** a pond is a `W.blob` pit with sloped shelves and stones on its edge, not a rectangle.
   - Lily pads and leaves get the notch, a leaf texture and a random turn each.
   - Water stays subtle: faint caustics, murk you can see into, and particles only inside the water volume. Keep a swarm's radius smaller than the water it sits in.
9. **Frame 1 is the thumbnail.** Start the dig well along (`start=0.5`), and scatter loose clods (small `W.sphere(..., "soil", noise=0.7)`) on the pit floor until the first lining goes in. A smooth, empty pit reads as a clay dish.
10. **Everything connects.** Every pipe ends in something: a tank wall (add a short collar, `W.cyl`, where it enters), a pump, a pit or the open air above the lawn. Never end a pipe in mid-soil. Every lid has a riser down to its tank. Raters take 2 points off for each floating or unconnected part.
11. **Rain and effects stay above ground and behind the cut face.** `W.rain` already does this; keep your own particles at y > 0.3 when they fall from the sky.

## 6. Look at stills before rendering anything long (loop until right)

```
BLENDER -b --factory-startup --python kit/build.py -- story --stills 0.5,4,9,15,22,30,38,46,55,63,70
```
Write a contact sheet (PIL, 6 per row) and **look at it**. Check every tile:
- [ ] The main subject is big enough to read on a phone, and the section (cut face) is visible in most frames.
- [ ] Nothing important is hidden inside the soil (y > 0.05 underground is invisible unless a hole is open there).
- [ ] No grey or pink untextured objects, nothing floating or sinking through something else, no flickering stripes where two surfaces overlap (move one by 1 to 2 cm).
- [ ] The water reads as water and the arrows point the right way.
- [ ] It looks as real as a game render: photo textures, soft light, contact shadows. A toy look fails.

Fix `scene.py`, render the stills again, and repeat. When it's right, run a fast half-size preview to check the motion. Use 5 to 10 stills at different times; a full-size still takes 2 to 5 s.

## 7. Render, sound, finish, check (about 1 h on an RTX 3070, mostly unattended)

```
BLENDER -b --factory-startup --python kit/build.py -- story --preview     # half size, 8 samples: ~20 min. Optional but worth it.
BLENDER -b --factory-startup --python kit/build.py -- story --final       # 1080x1920: ~1.5 s per frame, ~55 min for 73 s
PY kit/sound.py story          # music bed + sound effects + voice -> mix.wav at -14 LUFS
PY kit/finish.py story         # captions -> story/final.mp4 (1080x1920) and story/final_x78.mp4 (1008x1152 for X: the whole frame, black sides)
PY kit/check.py story          # PASS or a list of problems; also writes story/qa_sheet.jpg
```
- A stopped render resumes where it stopped: frames already on disk are skipped. If you change `scene.py` after a render, delete `story/frames/` first. After a crash, delete the last frame (it may be half-written).
- `--cuts` re-renders just the first two frames of every shot, if you only fixed something that shows at the cuts.
- To watch the preview: `PY kit/sound.py story`, then `FRAMES=story/preview_frames PY kit/finish.py story` (Windows PowerShell: `$env:FRAMES="story/preview_frames"; PY kit/finish.py story`). It writes `story/final.mp4` from the preview frames; run `check.py` on it and look at `qa_sheet.jpg` before the long final render.
- `check.py` must print PASS. Then open `qa_sheet.jpg` (a frame every 0.5 s) and look at every tile for broken frames, clipped captions and dead stretches. If anything is wrong, fix it, delete the affected frames and re-render only those frames: `--range START-END` (frame = seconds x 30 + 1).

## 8. Before you call it done: the rater

Score the video the way a harsh viewer would, each row 0 to 10. **Done means every row is 7 or more.**

1. **Hook:** frame 1 shows action in the yard (dirt flying), and the first word is on screen at 0 s.
2. **Premise:** 5+ real problem/fix rounds with named parts, plus one "huh" fact.
3. **Look:** as real as the reference: photo textures, soft light, no toy-like flat shapes on the main subject, no render faults.
4. **Motion:** the camera moves in every shot, and things arrive with animation.
5. **Captions:** one word at a time, 3 to 4% of the frame high, readable everywhere, in sync.
6. **Voice and sound:** Kokoro am_michael, from 0 s to within 3 s of the end, 190 to 260 wpm, -14 LUFS, no gaps.
7. **Pacing:** 4+ cuts per 10 s, no still over 1 s, 55 to 75 s long.

Any row under 7: fix the cause and re-render the affected seconds.

Deliver `story/final.mp4` and `story/final_x78.mp4`, with a one-line caption for the post: the title plus one hashtag line (#engineering #howitworks).

### 8.1 The worked example

`examples/pond/script.json` and `examples/pond/scene.py` make "How a Hole in Your Yard Becomes a Pond". Read `scene.py` fully before you write your own: it shows every technique above.
