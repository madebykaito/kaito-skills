# Guide: make ONE stick-figure story Short, advanced kit v3 (a drawn art pack, flat cartoon people in full 3D sets, a film camera, free tools only)

This folder is a one-video studio. Follow this file top to bottom. You'll make **one** finished vertical Short, 55 to 66 seconds, in a format that pulls tens of millions of views per video on YouTube Shorts right now:
- one true history story (or one "what if"), told fast by a lively male narrator;
- flat 2D cartoon people (round cream heads, small black faces, drawn costumes, thin limbs, hats) standing inside full 3D sets;
- a camera that never stops moving, a new framing about every 1.4 seconds, soft dissolves between shots, and 1 to 3 words of white caption at a time.

Version 3 adds **the art route**: walls, floors and roofs are covered with hand-painted texture sheets, and props, trees, windows, doors, animals, costumes and hands are drawn cut-outs. They come from the art pack in `kit/art_v3b/`. Everything from version 2 still works: the film camera (`Cam`), interiors, painted materials, props close to the lens, dissolves and the finish grade.

## What the art pack covers (read this before you pick a story)

- **The pack is fixed.** It holds 129 pictures in `kit/art_v3b/`. We made them once with an image model (ChatGPT's), from the text prompts listed in `kit/art_v3b/SOURCES.md`. You don't need an image model to use them: the kit lays them on walls, floors and props by itself.
- **It was drawn for one world:** a European town around 1900. Cobbled squares, brick and plaster houses, a town hall with a clock tower, a market, a barracks yard, a shooting range, a steam train and a fair. It also has the example's rooms: a mayor's office, a clothes shop and a palace hall with a throne.
- **The costume bodies are the example's people:** Prussian soldiers and a captain of 1906, a kaiser, a mayor, a poor cobbler, a clerk, a treasurer, a shopkeeper, a policeman, a newsboy, a photographer and 12 townsfolk.
- **A new story in this look works when it happens in that world.** Swindles, inventions, strikes, fires, races or duels in a town around 1900 fit. A story at sea, in a jungle, in space, in Rome or today does not.
- **What the pack doesn't have, it doesn't have.** Claude Code can't draw new pictures. For a new object, Claude builds it from shapes in code with the kit's builders. Those are painted and inked too, but they look different from the drawings next to them. The other way is an image tool of your own that draws it in the same style (section 6.0, "A new drawing").
- The pictures in this download are smaller than they were made, sized for the closest view of each one in the example's shots. A much closer shot than the example's can look soft.

**Hard rules**
1. **One video.** No series, no "part 2", no channel plan. One video that's as good as the best ones in the format.
2. **Free only.** Blender, Python packages, the Kokoro voice model, a free font, the art pack in this folder, and free CC0 textures and models from Poly Haven and Kenney. Nothing that needs an account, an API key, a card or a login. If something asks for one, stop and use the free path here.
3. **Original.** The style is free to use; other channels' characters, scripts, names and logos are not. Draw your own cast with `kit/chars.py` and write your own story.
4. **True facts only.** Every fact in the script is checked on the web, with the page written into `story/sources.md`. If a fact can't be backed, cut it.
5. **Never paint over problems.** If a frame looks broken, fix the scene and re-render it. Captions don't hide anything.
6. **Headless only, one render at a time.** Blender always runs with `-b` (no window). Nothing in this kit opens a window or plays a sound. Never run two Blender renders at once on one graphics card.
7. **Stay inside the pack.** Never promise a drawn thing the pack doesn't have. Check `kit/art_v3b/SOURCES.md` first.

Times below are from a PC with an RTX 3070 (8 GB) and Blender 5.2. Slower GPUs take longer; any GPU or Apple Silicon works.

---

## 1. Setup (once, mostly downloads)

1. This folder already holds everything: `guide.md` (this file), `kit/` (with the art pack in `kit/art_v3b/`), `examples/shoemaker/`, `rater/`, `README.md`, `PROOF.md` and `LICENSE`. Copy the whole folder to a work folder and work there: the kit writes `kit/env.json` and the drawn hands into `kit/art_v3b/`. Your video gets its own folder, `story/`.
2. Run `python kit/setup.py` (Mac / Linux: `python3`). It finds or installs everything and writes `kit/env.json`:
   - a Python with `kokoro-onnx soundfile numpy pillow faster-whisper imageio-ffmpeg` (it makes its own venv if needed);
   - Blender 4.2 or newer (it downloads the free portable Blender 5.2 if none is found; on a Mac, install Blender from blender.org first);
   - the Kokoro-82M voice model (Apache-2.0, about 350 MB), the faster-whisper `base.en` model for word times, and the Nunito caption font (OFL).

   **Use Blender 5.2 if you can.** The example was rendered on it. On Blender 4.x the kit still runs, but it skips the distance haze and the in-render colour grade. If `kit/env.json` points at a 4.x Blender, install Blender 5.2 from blender.org and run `python kit/setup.py` again with the `BLENDER` environment variable set to the new `blender` path.
3. Below, `PY` means the `python` path in `kit/env.json` and `BLENDER` means its `blender` path.
4. Fetch the free textures, skies and models (no account, no key):
   ```
   PY kit/assets.py fetch
   PY kit/assets.py kenney
   ```
   - `fetch` gets the Poly Haven starter set (23 textures, 5 skies, 7 small models, about 150 MB) into `~/.cache/stickman-studio/polyhaven/`.
   - `kenney` gets four Kenney model kits (train, nature, furniture and castle, 16 MB in all) into `~/.cache/stickman-studio/kenney/`.
   - Both are CC0 (public domain). `PY kit/assets.py list` shows what's cached, with authors and licences.

   Every download has a fallback: no font means a bold system font, no timing model means estimated word times, and no Kokoro means the computer's own voice (which `check.py` then fails, so fix it). Without the Poly Haven skies, each look is lit by the kit's own painted sky. Without the Kenney kits, `kit_model()` skips its prop and says so. The art pack is already in the folder and needs no download.
5. Smoke test: copy `examples/shoemaker` to `smoke/`, then run
   ```
   PY kit/chars.py smoke
   PY kit/chars_art2.py smoke
   BLENDER -b --factory-startup --python kit/render.py -- smoke --stills 4.0,52.6 --v3b
   ```
   The example builds two looks from one scene, and `--v3b` picks the art look (section 10). Building the scene takes about 1.5 minutes, then each full-size still takes 4 to 12 s. Open `smoke/cast/lineup.jpg` and the two JPGs in `smoke/stills/`. At 4.0 s you should see a red-brick town hall with two red banners and a carved shield, a man in a bowler hat, a grinning man in a flat cap and an apron pointing, a dog and pigeons on big painted cobbles, and soldiers marching behind. At 52.6 s you should see a row of blue soldiers with black shakos and muskets, a drum, a dog, a captain's blue coat on a stand, and a hill town with a castle behind. If you do, the kit works. Delete `smoke/` afterwards.

## 2. Pick the story (15 min)

Pitch **8** true stories (or what-ifs), then score each 1 to 5 on these six points:
- **A strange act with a reason.** Someone did something that looks crazy ("sawed gaps into a railroad", "put a ball in a dragon's mouth"), or a rule exists that sounds silly ("soldiers break step on bridges"). The reason is the payoff.
- **A turn.** People doubted, laughed, or ignored it, and then something happened that proved the point.
- **It can be shown with flat people and 3D sets:** streets, squares, rivers, bridges, rooms, halls, fields, walls, towers. Big physical moments (a crack, a fall, a splash, a crowd) beat abstract ones (money, laws, feelings).
- **It fits the art pack:** it happens in a town around 1900, in places like the ones listed at the top of this file. Score 1 if most of it needs things the pack doesn't have.
- **The facts are checkable** on Wikipedia or a museum, university or newspaper page.
- **It ends on a punch line** you can say in one sentence.

Pick the top one. Then check every fact you plan to use on the web and write `story/sources.md`: a table of each claim, the page, and what the page says. Anything you can't back goes. Don't make up dialogue that changes the facts; one short invented mocking line ("You're wrecking my railroad!") is fine if it's clearly the gist of what happened.

## 3. Write the script (15 min): `story/script.json`

The shape that works, in this order:
1. **Hook, 0 to 3 s, one sentence.** The strange act or the strange rule, said as plain fact. No "did you know", no question, no "in this video".
2. **"You see,"** and the setup: who, where, what's at stake.
3. **The turn starts:** people doubt or mock it, with one short quoted line (give it its own `"voice"` so a second Kokoro voice reads it).
4. **The middle:** short, time-marked steps that build ("Then...", "Weeks later...", "On the hottest day...").
5. **The payoff, the last 15 to 20 s:** what happened, then the mechanism in one plain sentence.
6. **The ending:** the last line is the punch, and the video stops on it. No call to action, no "follow for more".

Rules:
- **198 to 238 words** in total (55 to 66 s at the format's pace). Count them.
- Short, concrete, visual sentences. Lots of "And", "But", "Then", "So". Spell numbers as they're said ("seventy-four", "1831" is fine as a year).
- Every line should give the scene something to show. If a line can't be drawn, rewrite it.
- No dashes, no semicolons, no brackets. Commas and full stops only (Kokoro reads them as pauses).

```json
{"title": "The Shoemaker Who Robbed a Town Hall", "voice": "am_liam+am_puck", "speed": 1.22, "pause": 0.08,
 "lines": [{"text": "In 1906, a broke shoemaker robbed a town hall, and ten real soldiers helped him do it."},
           {"text": "Where is your warrant?", "voice": "bm_george", "speed": 1.1, "who": "mayor"}]}
```
- `voice` `am_liam+am_puck` (a 50/50 mix) is the narrator: a young, lively male storyteller. Don't change it without a reason.
- Quoted lines get their own voice (`bm_george`, `am_michael`, `am_fenrir`, `bm_lewis`; women: `af_heart`, `bf_emma`) and a `who` naming the character who says it.

## 4. Cast (5 min): `story/cast.json`, `story/cast_art2.json`, then two scripts

Every person is drawn by the kit as flat PNG parts (head, faces, body, arms, legs). Describe them in `story/cast.json`:
```json
{"chars": {"sergeant": {"outfit": "#2c4a30", "trim": "#d8d8d0", "hat": "shako", "hat_color": "#18181c", "plume": "#2c4a30",
                        "hair": "short", "hair_color": "#4a2f1b", "extras": ["cross_straps", "belt", "epaulettes"], "facial": "mustache"}},
 "groups": {"rifleman": {"count": 12, "seed": 4, "base": {"outfit": "#2c4a30", "hat": "shako", "extras": ["cross_straps", "belt"]},
                         "vary": {"hair_color": ["#3b2a1e", "#a8743c"], "facial": ["none", "mustache", "stubble"]}}},
 "crowd": {"count": 18, "seed": 9}}
```
- **Hats:** none flat_cap bowler top_hat shako crown hard_hat police_cap chef beret helmet tricorn straw_hat headscarf.
- **Hair:** none short side_part spiky curly bun long ponytail. **facial:** none mustache beard stubble. **glasses:** true.
- **extras:** buttons belt cross_straps vest tie bowtie apron lab_coat sash collar badge epaulettes dress stripes.
- **height:** 1.0 is an adult (1.6 m); 0.72 is a child.
- **groups** make `name_01` to `name_NN` with small differences (soldiers, workers). **crowd** makes `crowd_01` to `crowd_NN` in mixed bright clothes.
- Main characters must be told apart by hat and outfit colour at phone size. Give the hero the strongest colour.

**The drawn costumes (art round 2).** `story/cast_art2.json` gives characters a drawn costume body from the pack, drawn sleeves and legs with shoes:
```json
{"bodies": {"sergeant": "body_captain", "rifleman_*": ["body_soldier_a", "body_soldier_b", "body_soldier_c"], "crowd_01*": "body_folk_01"},
 "cuff": {"body_captain": "#b23228"},
 "legs": {"rifleman_*": "white_boots", "sergeant": "boots"},
 "body_h": 0.64}
```
- A name can end in `*` to match a group. A list is cycled over the group's members.
- **Pictures:** body_captain body_soldier_a body_soldier_b body_soldier_c body_soldier_d body_kaiser body_mayor body_cobbler body_treasurer body_shopkeeper body_photographer body_clerk body_newsboy body_police body_folk_01 body_folk_02 body_folk_03 body_folk_04 body_folk_05 body_folk_06 body_folk_07 body_folk_08 body_folk_09 body_folk_10 body_folk_11 body_folk_12
- `sleeve` and `cuff` set the colours per picture or per character (default: read off the picture). `legs` is `stick` (default), `boots` or `white_boots`. `body_h` is the body's height in metres.
- A character with no drawn body keeps the kit's own bean body. That's the only way to dress someone the pack has no costume for.

Then run `PY kit/chars.py story` and `PY kit/chars_art2.py story`. The second one writes `story/cast/meta_v3c.json` and the cream hands (`hand_mitten.png` and `hand_*_c.png`) into `kit/art_v3b/`. Open `story/cast/lineup.jpg` and check everyone reads clearly.

## 5. Voice (2 min): `PY kit/voice.py story`

It writes `story/voice.wav` and `story/timing.json` (the start and end of every word). It speeds the narrator up or down once by itself so the whole thing lands at 200 to 225 words a minute. Read its last line: it must say `engine kokoro` and a length of 55 to 66 s. If it's longer, cut words; never push the speed past 1.35.

## 6. Build the scene (the main work): `story/scene.py`

`story/scene.py` starts with `from studio import *` and builds the whole Short in code with `kit/studio.py`. Read the worked example (`examples/shoemaker/scene.py` and `examples/shoemaker/scene_v3b.py`, section 10) before you write a line, and copy its structure: the look at the top, settings and helpers, then the sets and their people, then the shots, and last the crowds, the props near the lens, the skylines, the ground litter and the line art. `scene.py` is about 1,800 lines. Most calls in `kit/studio.py` have a docstring: read them.

Every call from the first two versions of the kit still works the same way. The art route is opt-in: it starts with one call.

### 6.0 The look (version 3): put this at the top of the scene

```python
use_painted(True)
OPTS["toon"] = True
OPTS["house_extras"] = True
use_v3_look(patch=0.1)
ink_comp()
haze(0.3, start=14, depth=130, falloff="LINEAR"); haze_reach(400)
OPTS["paint_drawn"] = 0.5
OPTS["win_dress"] = 2
OPTS["head_warm"] = True
OPTS["paint_cobble"] = "stones"
OPTS["art_calm"] = {"brick": (0.62, 0.74), "cobble": (0.66, 0.85, 1.12)}
OPTS["art_swap"] = {"coat_stand": ("coat_stand_b", 0.9), "drum": "drum_b", "dog": "dog_b"}
OPTS["art_blob"] = 0.6
use_art(sheets={"brick": ("brick_wall", 2.9), "cobble": ("cobble_ground", 1.7)}, round=2)
```
This is the example's look, shortened. The example sets a few more `OPTS` for its own sets: copy them from the top of `examples/shoemaker/scene.py`.
- `use_v3_look()` and `ink_comp()` are the painted, inked look under the drawings: crisp mortar lines, matte cut-outs that take each shot's light, and ink lines inside the shapes, drawn from the render passes.
- `use_art(round=2)` switches the art route on. From then on:
  - every `M()` of kind brick, stone, cobble, tiles, planks, grass, dirt, sand or wood gets a painted sheet, and house walls get painted plaster. The sheets and how many metres one sheet covers: brick 4.2, stone 5.6, cobble 2.6, plaster 6.5, tiles 5.4, planks 2.6, grass 5.0, earth 4.0, parquet 3.2, marble 4.2, wallpaper 2.6, panel 2.4. `sheets=` changes them (the example draws brick at 2.9 m and cobbles at 1.7 m).
  - these builders put a drawing in the set instead of a 3D model: `window()`, `door()`, `tree()`, `bush()`, `lamp_post()`, `lantern()`, `bench()`, `barrel()`, `crate()`, `cart()`, `fence()`, `pigeon()`, `banner()`, `cloth_banner()`, `coat_on_stand()`, `drum()`, `arch_window()`, `bookcase()`, `fireplace()`, `chandelier()`, `sconce()`, `portrait()`, `shelf()`, `column()`, `strongbox()`, `bronze_monument()` and `ornate_throne()`. `tile_floor()` becomes one painted floor (`OPTS["art_floor"]` is `"parquet"` or `"marble"`).
  - every character gets drawn hands, a drawn costume when `story/cast_art2.json` gives one, and a soft shadow that falls away from the sun.
  - there is no focus blur, and the camera stays level with a lens shift, so towers and walls stand upright.
- `OPTS["art_calm"]` makes a sheet quieter (contrast, saturation, brightness). `OPTS["art_swap"]` puts another picture under a name. `OPTS["art_blob"]` sets how dark the contact shadows are.
- The looks of version 3 are `story_day`, `story_morning`, `story_late`, `story_gold`, `story_night` and `story_room` (interiors). The example adds its own on top, for example `LOOKS["v3_coat"] = dict(LOOKS["story_late"], azim=-62, elev=20)`.

**Placing drawings yourself.** Every name is a file in `kit/art_v3b/` without `.png`; `kit/art_v3b/SOURCES.md` lists them all with the prompt each was drawn from.
- `art_card(name, at, h=None, w=None, rot=0.0, billboard=False, shadow=True, sink=0.0, out=0.0)` stands one cut-out in the set. `at` is where its bottom centre stands. Give `h` or `w` in metres, and the other follows the picture. `billboard=True` turns it to the camera (free-standing props). Flat cards face the same way as a wall built at `rot`; give them `out=0.03` so they don't flicker on the wall. It returns an object you can move or `show_at()`.
- `art_scatter(names, center, size=(6, 4), n=20, h=(0.16, 0.3), seed=1, avoid=())` spreads small cut-outs (grass tufts, weeds, pigeons) over a patch of ground.
- `art_backdrop(name, center, yaw=90.0, dist=150.0, width=200.0)` stands one big far layer behind a set: `far_town` (a hill town with a castle), `far_trees` (a forest edge with farms) or `far_fair` (tents, a carousel, a small wheel).
- `art_mat(kind, color=None, scale=1.0)` gives you a painted sheet as a material for your own shapes, tinted to `color`.
- `p.hand("r", "hand_point")` swaps a character's drawn hand (`hand_open`, `hand_point`, `hand_fist`, `hand_grip`, `hand_salute`, `hand_thumb`). Gestures pick the right hand by themselves. `p.carry("musket")` puts the drawn musket in the left hand, upright at the shoulder.

What the example uses, by set:
- **Streets and squares:** `brick_wall`, `plaster_wall`, `stone_wall`, `roof_tiles`, `cobble_ground`, `earth_gravel`, `grass`, `window_a`, `window_b`, `door_arch`, `door_small`, `barred_window`, `ivy`, `window_box`, `stone_shield`, `shop_sign`, `wall_lantern`, `lamp_post`, `poster_pillar`, `banner_star`, `banner_stripes`, `banner_blue`, `tower_clock`, `market_stall`, `hand_cart`, `barrel`, `crate_apples`, `sack`, `bucket`, `flower_pot`, `bench`, `well`, `hay_bales`, `wheelbarrow`, `newspaper_stack`, `town_tree`, `pine_tree`, `bush_a`, `statue`, `sentry_box`, `target`.
- **Animals and small things:** `dog_b`, `cat`, `hen`, `goose`, `pigeon_stand`, `pigeon_peck`, `pigeon_walk`, `pigeon_look`, `bird_fly_a` to `bird_fly_d`, `tuft_a`, `tuft_flowers`, `tuft_daisies`, `weed`, `puff`.
- **Rooms:** `wallpaper_red`, `wood_panel`, `parquet`, `marble_floor`, `wood_planks`, `window_drapes`, `bookcase`, `fireplace`, `chandelier`, `sconce`, `portrait_frame`, `armchair`, `grandfather_clock`, `cashbox_shut`, `cashbox_open`, `throne`, `column`, `clothes_rail`, `clothes_shelf`, `coat_hanger`, `coat_folded`, `cap_flat`, `boots_pair`, `coat_stand_b`.
- **Train and fair:** `locomotive`, `photo_backdrop`, `camera_tripod`, `drum_b`, `musket`, `far_town`, `far_trees`, `far_fair`.

**A new drawing.** Claude Code can't draw. If the story needs an object the pack doesn't have, there are two ways:
1. Build it from shapes in code with the kit's builders (`box`, `cyl`, `ball`, `MeshBuilder` and friends) and the painted materials (`M()`, `art_mat()`). It takes the painted, inked look, but it reads as a 3D object next to the drawings. Keep it small in frame or far from the drawn props.
2. If you have an image tool of your own, draw it in the pack's style: copy the style lines of any prompt in `kit/art_v3b/SOURCES.md`, ask for one object on a flat magenta (#FF00FF) background, cut the background out to transparency (Pillow can do it), and save it as `kit/art_v3b/<name>.png`. Then `art_card("<name>", ...)` works. Write the prompt into `SOURCES.md`.

### 6.1 Sets

- **One set per story beat, far apart** (1000 m), so each shot sees only its own set and no set's mountains reach another: `A, B, C = V(0, 0, 0), V(1000, 0, 0), V(0, 1000, 0)`. The example uses 9 sets for 63 s. Sets come back 2 to 3 times.
- **Every outdoor set is a full place:** ground (`terrain`, or raised banks with `box`), something behind (`house_row`, trees, a wall), props in the foreground (`bench`, `barrel`, `crate`, `cart`, `fence`, `lamp_post`, `sign`), ground detail (`scatter` and `art_scatter()` for tufts and pigeons, `litter()` for leaves, straw, pebbles and paper scraps), and `mountains` plus `clouds` for the sky. `skyline(center)` adds a ring of distant town silhouettes, `hill_town()` a far painted town on a hill, and `art_backdrop()` a drawn far layer. An empty green plane is the fastest way to look cheap.
- **Fuller streets.** `OPTS["house_extras"] = True` at the top gives every `house` and `house_row` a fuller front: two roof shapes (a front gable, or eaves with dormers), pilasters and cornices, coloured shutters, flower boxes, and on some houses a shop awning and a hanging sign. Turn the camera 30 to 45 degrees off flat facades so streets recede.
- **Light.** Shoot outdoor shots with `look="story_day"`, `look="story_morning"` or `look="story_late"`, and the ending with `look="story_gold"`. The version 2 looks (`golden_hour`, `golden_low`, `interior`) still work. Make windows and lamps glow at dusk and night: `OPTS["win_lit_frac"] = 0.4` lights 40% of plain windows, and `OPTS["win_glow"]` and `OPTS["win_col"]` set how bright and warm they glow.
- **Interiors.** A room reads rich when every part of the frame holds something. The builders (search for `def masonry` in `kit/studio.py`): `masonry()`, `plaster()`, `moulding()`, `column()`, `arch()`, `arch_window()`, `rose_window()`, `light_shaft()`, `drapes()`, `curtain()`, `bookcase()`, `fireplace()` with a live `fire()`, `chandelier()`, `sconce()`, `portrait()`, `tile_floor()`, `carpet()`, `panelling()`, `beam_ceiling()`, `banner()`, `papers()`, `desk_set()`, and the hero prop `strongbox()` (a lid that opens with a bounce at `open_t`). With the art route, several of them are drawings (section 6.0).
  - `kit_model("pottedPlant", at, height=1.3)` places a Kenney prop; `interior_props(center, kinds)` sprinkles several.
  - `MeshBuilder` merges hundreds of small parts into one mesh, each part with its own colour, so a room of 30 to 60 props stays fast.
  - Rooms get their own lights (`light("AREA", ...)`, `light("POINT", ...)`, `fog()` for real volumetric haze), and their shots use `look="story_room"`.
- **Painted surfaces.** `use_painted(True)` at the top of the scene makes every `M()` of kind brick, stone, cobble, tiles, planks, wood, paint, grass, dirt, sand, rock, fabric or snow is hand-painted in code: each brick, stone, cobble, tile or plank gets one of three flat tones, with darker mortar lines, no photo texture and no download. With the art route on top, the kinds that have a sheet use the sheet instead. `OPTS["toon"] = True` gives the people matte two-band shading. Call `ink_outlines()` once at the very end of the scene: it draws thin dark line art on building and prop edges.
- **Props close to the lens.** In about 1 shot in 5, put a crate, barrels, sacks, a lamp post, a bush or a flower box 1 to 4 m in front of the camera, low in a bottom corner. `cam.point(t, dist, sx, sy)` gives the world point at screen position (sx, sy). Show the prop only during its own shot with `show_at(ob, t_on, t_off)`. The example's `fg_put()` and `fg_prop()` do this. With the art route there is no focus blur, so a prop near the lens is sharp: keep it small and in a corner, never across a face or a caption.
- **The hero object is the most detailed thing in the video.** In the example it's the red-brick town hall with its tower and its drawn clock face, and inside it the cash box. Build it from `box`, `cyl`, `ball`, `tube`, `chain` and friends, and group its moving parts (`group([...], at=pivot)`) so you can animate them.
- **Crowds react.** The top Shorts fill a square with 30 to 500 people. The example's `crowd_cluster()` stands townsfolk in small groups that talk, gesture and change faces on the story's key words.
- Colours: warm and clear outside, muted inside with small hot accents (gold, red, lamp light). Materials have a `kind`: `M("#8a6440", "planks")`, `"wood"`, `"brick"`, `"stone"`, `"cobble"`, `"tiles"`, `"grass"`, `"metal"`, `"gold"`, `"water"`, `"glow"` (with `emit=`).

### 6.2 People

- `p = char("name", at, face=1)` puts a cast member on the ground at `at` (feet), always turned to the camera. `face=1` looks right on screen, `-1` left. `shadow=False` turns off the shadow under the feet.
- Verbs (times in seconds): `p.walk(t0, t1, to, hz=1.3, phase=None)`, `p.march(t0, t1)` (steps on the spot), `p.move(t0, t1, to, kind="in")` (slides or falls), `p.bounce(t0, t1, amp, hz, axis)`, `p.turn(t, face)`, `p.expr(t, "shocked")`, `p.say(t0, t1)` (mouth flaps on the words), `p.gesture(t0, t1, "point")`, `p.tilt(t0, t1, deg)`, `p.gag(t0, t1, "steam")`, `p.hide(t)`, `p.show(t)`.
- **Expressions:** neutral happy grin smug angry shocked worried sad laugh sleep determined whistle dizzy. **Gestures:** point raise wave shrug hips hold scratch fist facepalm reach salute cover. **Gags:** steam sweat question exclaim zzz stars sparkle heart notes cross. Use gags sparingly: next to rich sets they can read as stickers.
- A walk covers about 1.2 m a second. People marching together get `phase=0.0` so they step as one; a crowd gets random `hz` and `phase`.
- **Every face changes on its key word.** Shock on the crack, a grin on the joke, anger on the mocking line. Static faces read as cheap.
- The same cast member can appear in two sets: call `char()` twice.
- **Hands don't close around things.** The drawn hands are fixed pictures at the end of a straight arm. A pen, a hanger or a newspaper can sit near a hand, but nothing is gripped except the musket (`p.carry()`). Frame it so that doesn't show, or keep the object out of the shot.

### 6.3 Timing: tie everything to the words

- `T.at("word")` is when a word starts, `T.end("word")` when it ends, `T.line(i)` the start and end of line i, `T.dur` the video length.
- **A word said more than once needs `after=`** (the first time it's said after that many seconds): `T.at("Every", after=37)`. The kit stops with an error rather than guess, because a wrong guess silently puts a shot 10 seconds early.
- The example's own helper is safer still: `W(i, "word")` is the start of a word inside script line i, and `W(i, "word", 2)` the second time it's said there. Copy it from `examples/shoemaker/scene.py`.
- Every line gets at least one event that lands on its key word: a face change, a gesture, a prop moving, a splash.
- Prop helpers: `key_move(ob, t0, t1, to=..., rot=(x, y, z), kind="in")`, `pop_in(ob, t)`, `show_at(ob, t_on, t_off)`, `wobble(...)`, `prop_bounce(ob, t0, t1, amp, hz, axis)` (give people standing on it the same numbers in `p.bounce`), `splash(at, t, size)`.

### 6.4 Camera: `Cam(...)`, always moving, soft dissolves

The camera is built from a frame-by-frame study of three top Shorts in this format. Every default is a named constant at the top of the camera section of `kit/studio.py` (search for `class Cam`), so you rarely pass numbers. What the study found, and what `Cam` does by default:
- **A very wide lens, close to the people.** 12 to 18 mm on the kit's 24 mm tall sensor (`LENS_FOR`: 15 mm for a medium shot), with the camera about 2 m from a person in a medium shot (`DIST_FOR`).
- **Snap, then creep.** A move starts fast and settles. Each beat lasts about 1.4 s (`BEAT`) with a bell-shaped speed, the next beat starts when 85% of the last has passed, and an always-on creep (a 7% a second push, `CREEP`) keeps the camera from ever parking.
- **Dissolves while the camera keeps moving.** 48 of 53 edits in the study were 8-frame cross-dissolves over cameras that were still moving. `Cam` starts with an 8-frame dissolve by default (`DISSOLVE`). Hard cuts only where the script punches.
- **Something in the foreground in about 1 shot in 5** (see "Props close to the lens" in 6.1).
- **Background blur that follows the distance,** in the version 2 look: close shots blur the background hard (36 px for a close-up, 46 for a macro), wides barely (7 px), set shots not at all (`BLUR_FOR`, `BLUR_BY_DIST`). The art route turns this blur off (`OPTS["art_sharp"]`), because a blurred drawing reads as a 3D camera.

**One shot:**
```python
c = Cam(t0, t1, at, yaw=0, size="medium", height="eye", look="story_day")
```
- `at`: a character (the camera aims at it; `height` picks where on the body) or a point.
- `size`: `macro` `cu` `mcu` `medium` `full` `wide` `set`. Sets the distance, the lens and the background blur.
- `height`: `low` `chest` `eye` `high` `top`. Sets the camera height and pitch.
- `yaw`: where the camera stands around the aim point. 0 puts it south of the target looking north, 90 east.
- `dist`, `pitch`, `lens`, `z` (aim height in metres) and `screen=(x, y)` (where the aim point sits in frame, default `(0.5, 0.45)`) override the presets.
- `blur` sets the background blur in px; `fstop` fixes the f-stop instead; `focus` is a character or a point.
- `into`: how this shot starts. `"dissolve"` (default, 8 frames), `"calm"` (11 frames), `"cut"`, or a number of frames.
- `creep`: `"auto"` (default), `None`, or `dict(orbit=3)`. Also `look`, `roll` and `name`.

**Beats.** Chain them: `Cam(...).push().arc(-14)`. Each takes `dur=`, `at=` and `shape=`.
- `push(amount)` / `pull(amount)`: dolly in / out.
- `orbit(deg)` / `arc(deg)`: circle the aim point, slow / faster.
- `crane(deg, rise=)`: swing up or down around the aim point; `rise` lifts the aim point too.
- `track(m)`: slide sideways with the aim point, like a camera on rails beside the action.
- `rise(m)`, `fly(m)`, `pan(deg)`, `tilt(deg)`, `roll_to(deg)`.
- `move(push=, pull=, x=, y=, z=, yaw=, pitch=, pan=, tilt=, roll=)`: any mix in one beat.
- `hook()`: the opening push of the video (the distance falls to about 1/2.3 in 0.7 s).
- `snap(**deltas)`: full speed after two frames, then a long settle.
- `whip(deg)`: a whip pan out of this shot. The cut to the next shot hides in the middle of the blur, and the next shot lands with a 0.4 s tail.
- `shake(at)`: an impact shake on a hit.
- `follow(char, lag=)`: keep aiming at a walking (or riding) character.
- `creep(push=, orbit=, ...)`: replace the always-on drift.
- `point(t, dist, sx, sy)`: a world point just in front of the lens, for a foreground prop.
- Shapes: `"bell"` (default), `"snap"`, `"build"`, `"ease"`, `"linear"`, and `"tail"` (fast in, slow out).

Two shots from the example (the hook, then shot 16: one shot, three beats):
```python
c1 = Cam(0.0, W(0, "town"), hv, size="full", height="chest", yaw=25, dist=2.8, pitch=-4, screen=(0.5, 0.52),
         look="story_day", name="hook").follow(hv).hook(0.9).arc(-12)
c16 = Cam(W(7, "Where"), W(9, "Then"), OF + V(0.3, 1.5, 1.35), size="mcu", height="chest", yaw=-10, dist=1.5,
          into="cut", look="story_room", name="warrant")
c16.move(at=W(8, "Voigt") - 0.45, dur=1.85, x=-1.9, y=-1.15, z=-0.05, yaw=55, pull=1.4)   # swing to Voigt and his soldiers
c16.move(at=W(8, "That") - 0.1, dur=1.0, x=0.3, y=-0.25, yaw=-15, push=0.9)              # push in on him
```

**Rules for dissolves.** A dissolve shows both shots for a few frames, so:
- A person who enters on a dissolve shows 6 frames early and leaves 6 frames late. The example's `window_vis()` does this.
- A jump in place (a teleport) only on a hard cut or a whip. Inside a dissolve the person walks instead. The example's `tele()` puts the jump exactly on a cut.
- Never dissolve between two framings of the same person: for 8 frames he shows twice. Hard-cut those, or change the angle by more than 30 degrees.
- Put hard cuts (`into="cut"`) where the script punches. The example has 23 dissolves, 6 hard cuts and 2 whips. Its video critic said that is too many dissolves: use more hard cuts than the example does.

**More rules from the example's fix rounds:**
- A low or high camera on a street wants `blur=6` or less, or the ground just under the lens smears.
- A camera that follows a walker stays at chest or eye height.
- Give each set one big move: a crane reveal or a 30 to 60 degree orbit, fast in and slow out (`shape="tail"`).
- Shots must cover 0 to `T.dur` with no gaps (the render warns about gaps). Cut on the words: `Cam(T.at("crack"), T.at("An"), ...)`.
- An insert that must be read (a clock, a letter) stays on screen for a full second or more, with hard cuts on both sides.
- The first version's `shot(t0, t1, target, yaw=(a, b), ...)` still works, and old and new shots can sit in one scene. Its edits are hard cuts unless you pass `into="dissolve"`.
- `look`: `story_day`, `story_morning`, `story_late`, `story_gold`, `story_night`, `story_room`, the version 2 looks `golden_hour`, `golden_low`, `interior`, `dusk2`, `sunny`, `sunny_gold`, and the first version's `day`, `golden`, `dusk`, `night`, `overcast`, `indoor`. Night shots need practical lights (`lamp_post(..., lit=True)`, glow bulbs, a `light("POINT", ...)`). A scene can add its own: `LOOKS["v3_coat"] = dict(LOOKS["story_late"], azim=-62, elev=20)`.

### 6.5 Look rules (each one cost a fix in our test runs)

- **Check where the camera is.** A camera inside a wall, a booth or a hill shows one flat colour. Look at the stills; if one is a single colour, move the camera or the prop.
- **Keep people out of props.** Feet go on the floor: on a deck, a road or a square, give `at` the floor's height (the example's squares sit at `Z = 0.06`).
- **Distances with the wide lens:** 0.6 to 1.2 m for a close-up, 1.6 to 2.5 m for a full-body medium, 3.5 to 5 m for a wide on a person, 8 to 30 m for a whole set. A face smaller than a caption letter doesn't read.
- **Keep heads in the frame.** In the art look everything is sharp, so a cropped head or a figure cut by the frame edge shows more than in the version 2 look. The example's critic noticed several.
- **Keep faces above the captions.** Captions sit about 70% down the frame. Tilt up or raise the camera when a face drifts into the bottom third.
- **Fill the ground.** A wide shot with half the frame of plain ground or lawn reads as cheap. Scatter tufts, pigeons, litter and props on it, or frame tighter.
- **Never leave the sky empty:** `mountains()`, `clouds()` or `toon_clouds()`, and `skyline()`, `hill_town()` or `art_backdrop()` in every outdoor set.
- **The first frame already moves:** the hook shot starts mid-action (people already walking, the camera already pushing in with `hook()`).
- **The finish grade is on by default.** `finish.py` grades every frame before the captions go on: a soft bloom on highlights, warm highlights and cool violet shadows, +10% saturation, a gentle S contrast and a 12% vignette. Stills and rendered frames are a little flatter than the final video. `--grade 0.6` softens the grade and `--no-grade` turns it off.

## 7. Look at stills before rendering anything long (loop until right)

```
BLENDER -b --factory-startup --python kit/render.py -- story --stills auto
```
It renders one half-size still from the middle of every shot into `story/stills/`. Building the example's scene takes about 1.5 minutes, then a half-size still takes 3 to 5 s. Add `--v3b` only for a scene that checks for it, like the example; a scene that calls `use_art()` itself needs no flag. Use `--out stills_2` to keep an older set of stills. Open every one and ask:
- Is the subject the line is about clearly in frame and in focus?
- Is anything inside anything else (a camera in a wall, a person in a prop)?
- Does each set look like a full place, with something behind and something in front?
- Do the faces show the right expression for the line, above the caption band?
- Is any head cut by the frame edge, or any drawing floating above the ground?

Fix the scene and run it again. Use `--stills 12.5,30.2` for exact moments (full size, 4 to 12 s each), and check a still just after each cut and in the middle of any fast move: the auto stills only show the middle of each shot. Stills show neither the dissolves nor the finish grade. Don't render the full video until every still is right.

## 8. Render, finish, check (about 2 hours for a full scene, mostly unattended)

1. `BLENDER -b --factory-startup --python kit/render.py -- story` renders every frame to `story/frames/`, each from the shot that owns it. The scene also writes `story/edit.json`: every edit, its kind (dissolve, cut or whip) and its frames. The render is resume-safe: run it again after a crash and it skips the frames already done. Use `--frames 1-300` to render a part, and `--frames-dir frames_b` to render into another folder and keep the old frames. Because done frames are skipped, **delete the old JPGs in `story/frames/` for a range before you re-render it**, or nothing changes. Look at a few rendered frames around the cuts while it runs: mid-shot stills miss fast pans and people walking through the frame.
2. `BLENDER -b --factory-startup --python kit/render.py -- story --handles` renders the other side of every dissolve into `story/frames_h/`: the incoming shot for the 4 frames before each edit and the outgoing shot for the 4 frames after it. Outside its own time each shot keeps moving at the speed it had at the edit, so both pictures move through the blend. It is resume-safe too: when you re-render a range, delete its handle frames in `story/frames_h/` as well, and if you move a cut, delete the handles around it.
3. `PY kit/finish.py story` cross-fades every dissolve (from `edit.json` and `frames_h/`), grades every frame, adds the captions (1 to 3 words, on the spoken word, 70% down the frame) and the voice, and writes `story/final.mp4` (H.264, 1080x1920, 30 fps, -14 LUFS). A dissolve with missing handle frames becomes a hard cut, and finish says so. Options: `--no-grade`, `--grade 0.6`, `--no-dissolves`, `--no-captions`, `--music-db -18`, `--frames-dir frames_b`, `--out final.mp4`.
   - **Music (optional):** put your own free music file in `story/` as `music.mp3` (for example from the YouTube Audio Library or Pixabay Music) and run finish again. It sits about 18 dB under the voice and fades at the end. Nothing is generated in code.
4. `PY kit/check.py story` checks size, length, voice engine, pace, loudness, cuts, frozen frames, black frames, flashes and captions. Every FAIL line names its fix. It counts colour changes as cuts, so dissolves show up in its "hard cuts" line. Open `story/check/sheet.jpg`, `hook.jpg` and `ending.jpg`.

**Times for the example on an RTX 3070 (8 GB), one render at a time, in the art look:**
- The 1,880 frames took 96.7 min (3.09 s a frame): streets 2.4 to 3.2 s a frame, the office 3.5 to 3.7 s, the palace 7.4 to 8 s. The same story in the version 2 look took 89.2 min, so the art look costs about 8% more.
- The 184 handle frames took 16.4 min, and `finish.py` 12.2 min. Budget about 2 hours.
- Each fix round re-renders only the frames you deleted, plus their handles, then finishes again (about 12 min).

## 9. Before you call it done: the rater

1. `PY rater/rate_prep.py story/final.mp4` writes a folder of frames, sheets and numbers.
2. Ask a fresh Claude (a new chat, or a subagent that hasn't seen your work) to rate that folder with `rater/RATER_PROMPT.md`. Don't tell it who made the video.
3. **GOOD** means every row is 7 or more and the total is 60 or more out of 80. If it says WEAK, do its top fix (in `scene.py`, never by painting over), delete those frames from `story/frames/` and `story/frames_h/`, re-render them (`--frames a-b`, then `--handles`), finish, check and rate again. Up to 3 rounds.

## 10. The worked example: "The Shoemaker Who Robbed a Town Hall"

In 1906 Wilhelm Voigt, a broke shoemaker just out of prison, put on a secondhand captain's uniform, took command of ten real soldiers, arrested the mayor of Köpenick and walked off with the town's cash. The files in `examples/shoemaker/` make the example video:
- `script.json`, `cast.json`, `cast_art2.json`, `sources.md` (every fact and the page that backs it) and `pitches.md` (the eight pitches and their scores);
- `timing.json` and `captions.json` from the voice take the video used;
- `scene.py`, the whole picture, and `scene_v3b.py`, the extra drawings for two shots (4.0 s and 52.6 s).

**One scene, two looks.** `scene.py` builds the code-painted look when it renders without `--v3b`, and the art look (version 3) with `--v3b`: it reads that flag and then calls `use_art()`, swaps its props for drawings and runs `scene_v3b.py` at the end. Your own scene doesn't need the flag: put the block from section 6.0 at its top.

To make it, copy the folder to `story/`, run `PY kit/chars.py story`, `PY kit/chars_art2.py story` and section 5, then section 7 and section 8 with `--v3b` on every `kit/render.py` line. Section 5 makes a new `voice.wav` and rewrites `timing.json`. That's fine: every time in the scene is tied to a word with `W(line, "word")`, so the cuts follow the new take.

Read `scene.py` before you write your own. It shows:
- nine sets 1,000 m apart: the town hall square (the hero object: red brick, a tower, a clock), the mayor's office, a secondhand shop, a barracks street, a shooting range, a train line and station, a Berlin street, the Kaiser's palace room and a fair with a photographer;
- the art route on every set: painted sheets on walls and ground, drawn props, drawn costumes, drawn backdrops;
- 32 shots: 23 dissolves, 6 hard cuts (where the script punches, or where the same person is framed twice) and 2 whips;
- people who enter on a dissolve 6 frames early (`window_vis()`), and jumps hidden by hard cuts (`tele()`);
- props near the lens (`fg_put()`, `fg_prop()`) and crowds that react on the words (`crowd_cluster()`).

## 11. What this still can't do

- **It's close to the top channel's tier, at its lower edge.** A fresh critic watched the example next to the best channel in this format and gave it 7 out of 10 overall, where 10 means you can't tell them apart. Version 2 got 5. Its words: a viewer scrolling past would take it for the same tier, and a viewer who watches all 63 seconds would place the prison, range, train and shop shots one tier below. The critic saw small frames, so read it as 6 to 7 at full size (`PROOF.md`).
- **The pack is one world.** Everything at the top of this file applies: new places, eras, costumes and objects need shapes in code or an image tool of your own.
- **Hands don't close on things.** A pen writes with no hand, a hanger floats in front of the hands.
- **The light is mostly even daylight.** Only the office lamp and the sunset ending have a mood in the example. Pick a look per set that changes with the story.
- **Some sets are plainer than others.** In the example the prison yard, the range lawn, the train and the shop floor read as computer-made next to the town square and the office.
- **Framing isn't checked in code.** Nothing stops a speaking person from sliding out of frame, the camera from skimming a wall, or a head from being cropped. Check stills and frames around every fast move yourself.
- **Continuity is yours.** In the example the coat on the stand and the statue don't wear the captain's own cap and coat.
- **It was tested on one setup:** Windows, an RTX 3070 and Blender 5.2. No fresh Claude Code run has made a video from this guide alone yet (see `PROOF.md`).

## 12. The kit

| file | what it does |
|---|---|
| `kit/setup.py` | finds or installs the free tools and writes `kit/env.json` |
| `kit/assets.py` | fetches and checks the CC0 textures, skies and models (`fetch`, `kenney`, `list`, `verify`, `add`) |
| `kit/chars.py` | draws the cast from `story/cast.json` into `story/cast/` |
| `kit/chars_art2.py` | the drawn costumes, sleeves, legs and cream hands from `story/cast_art2.json` |
| `kit/art_v3b/` | the art pack: 129 pictures and `SOURCES.md` (every picture, its prompt and what is not in this download) |
| `kit/voice.py` | the Kokoro narrator and the word times: `story/voice.wav` and `story/timing.json` |
| `kit/studio.py` | the Blender side: looks, materials, the art route, sets, interiors, people, `Cam` and `shot` |
| `kit/render.py` | the headless render: `--stills`, `--frames`, `--frames-dir`, `--handles`, `--out`, `--v3b`, `--preview`, `--save` |
| `kit/finish.py` | dissolves, grade, captions, voice, music and the encode |
| `kit/check.py` | the final check and the contact sheets |
| `examples/shoemaker/` | the worked example (section 10) |
| `rater/RATER_PROMPT.md`, `rater/rate_prep.py` | the blind rater (section 9); it also rates any Short without the kit |
