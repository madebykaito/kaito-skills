# CLAUDE.md: build ONE ~20-second 3-tier pink-studio armor-test Short (`armor-test-studio`, v1, free tools only)

You are Claude Code, and this folder is a one-video 3D studio. Follow this file top to bottom to build **one** finished ~20 second vertical armor-test Short (`1080x1920`, `30 fps`, Blender EEVEE, tested on **Blender 5.2.3 LTS**, silent MP4 + exact SFX cue plan).

---

## 1. Hard Rules (Never Break These)

1. **Original blocky humanoids only.** Use our original blocky character rigs (`kit/characters.py`: Rory on the left with warm tan skin, tousled auburn hair, forest-sage utility shirt, slate trousers, and 6-expression face atlas; Grit on the right as a human range operator with a tactical headset and orange goggles). NEVER copy characters, faces, skins, textures or names from any existing game, show or brand.
2. **Zero real brands.** Never use real brands or trademarked logos as armor tiers or weapons. Use material tiers (Leather, Wood, Copper, Iron, Titanium, Diamond, Obsidian, Ceramic) and generic unbranded weapons (pump shotgun, carbine/assault rifle, long sniper rifle).
3. **Cartoon hit instead of blood.** Never show blood, gore, or red liquid. Failed hits show torn armor peeling/falling off, a dark chest soot patch, comic impact burst ring, wispy smoke, and cartoon spinning yellow dizzy stars orbiting overhead.
4. **Pink studio cyclorama & static eye-level camera.** Keep the seamless pastel-pink cyclorama (`wall #C86A82`, `floor #DE8BA2`) and locked eye-level camera framing both full-body characters (`heads ~36%`, `feet ~77%`, generous pink floor visible underneath) across all 3 tiers. Only allow subtle damped impact micro-shake (`<= 1.0 deg`).
5. **Strict 3-tier dramatic arc (`19.73 s`, `592` frames @ `30 fps`):**
   - **Tier 1 (`0.00 to 6.00 s`) -> FAIL:** Helmet drops in (`0.00 to 0.25 s`); shooter holds shotgun angled up-ready (`0.00 to 0.75 s`), levels aim (`1.08 s`), fires at `1.75 s`; quilted tunic rips off to floor, cartoon dizzy stars orbit overhead; red pixel `X` stamps at `5.00 s`.
   - **Tier 2 (`6.00 to 10.25 s`) -> PASS:** Hard cut. Closed-mask chrome knight helmet drops in (`6.00 to 6.25 s`); rapid 6-round rifle burst (`7.75 to 9.00 s`) throws crisp white ricochet sparks off spotless ribbed silver armor; green pixel checkmark pops at `9.25 s` as shooter lowers rifle.
   - **Tier 3 (`10.25 to 19.73 s`) -> AMBIGUOUS (`X [or] Check`):** Hard cut. Spiky reflective pale-teal/silver knight helmet drops in (`10.25 to 10.75 s`); shooter swings long sniper level (`11.55 s`) and fires at `13.00 s`; dark charcoal smoke ring + tight warm orange core flare (`13.00 to 14.60 s`); glossy metallic bullet rebounds past foreground strictly below the HUD (`14.75 to 15.55 s`) while shooter lowers sniper (`15.10 s`); brief calm beat; at `16.75 s`, **most of the armor stays on with visible cracks while only 6 to 8 broken chunks drop to the floor**, making the final `X [or] Check` stamp (`18.75 s`) a genuine debate.
6. **Pixel-art top HUD (original Pillow pixel grids).** Render crisp white 5x7 bitmap pixel titles (`LEATHER ARMOR`, `IRON ARMOR`, `DIAMOND ARMOR`, spelled accurately), chunky self-drawn 16x16 pixel chestplate icons underneath (`scale=17`), and crisp pixel red `X` / green `Check` / `X [or] Check` stamps.
7. **Free local tools only.** Runs 100% locally with Blender (headless `-b`, tested on **Blender 5.2.3 LTS**) and Python (`pillow`, `numpy`, `imageio-ffmpeg`). No Node.js, no paid APIs, no accounts, no keys.
8. **One Blender render at a time.** `kit/render.py` checks `tasklist` / `pgrep` and refuses to start if another `blender.exe` is running.
9. **Silent video + exact sound plan (zero code-generated audio).** Never synthesize sound with sine waves or noise. Encode a silent MP4 (`kit/finish.py`), write `STORY/sound_plan.md` + `STORY/cues.json`, and let the user drop real clips from Pixabay Sound Effects, personal phone recordings, or ElevenLabs into `STORY/sfx/`, mix with `kit/place_sfx.py`, and mux with `kit/finish.py --audio`.
10. **Inspect 8 keyframe stills before rendering all 592 frames.** Always run `kit/render.py STORY --stills ...` and inspect `STORY/stills_hud/stills_grid.jpg` before running the full render.

---

## 2. User Prompt Flow (Ask Once, Then Build)

When a user opens Claude Code in this folder, ask **one** short message with 3 quick choices, then wait:

1. **Armor ladder (3 tiers: FAIL -> PASS -> AMBIGUOUS):** Give 3 material tiers (default: Leather Armor -> Iron Armor -> Diamond Armor; or pick Wood -> Steel -> Obsidian, etc.). If they say **"you pick"**, state the 3 tiers and build.
2. **Weapons (3 unbranded generic weapons):** Default Pump Shotgun -> Assault Rifle -> Long Sniper Rifle, or pick 3 other generic studio weapons/launchers.
3. **Render mode:** `"stills"` (fast ~10 s check of 8 keyframes first, recommended) or `"full"` (stills check + full 592-frame `1080x1920` `30 fps` EEVEE silent MP4 + 1-fps contact sheet + `sound_plan.md` + `cues.json`).

---

## 3. Step-by-Step Build Workflow

1. **Environment check (once):** `python kit/setup.py`
2. **Create `STORY/`** modeled on `examples/pink_studio_armor/` (`plan.json`, `scene.py`, `sound_plan.md`, `cues.json`).
3. **Keyframe stills gate (~10 s):**
   ```bash
   python kit/render.py STORY --stills 0.75,5.25,8.25,9.50,12.00,13.75,15.25,19.25
   ```
   Inspect `STORY/stills_hud/stills_grid.jpg`. Confirm: pink cyclorama looks even, both bodies sit cleanly inside frame (`heads ~36%`, `feet ~77%`), armor & weapons align cleanly, 15.25 s shell stays below HUD, and 19.25 s keeps most diamond armor on with cracked plates + floor chunks and zero white bloom glow.
4. **Full 592-frame EEVEE render (~5 min on RTX 3070):** `python kit/render.py STORY`
5. **Composite HUD + silent encode + automated QC:**
   ```bash
   python kit/finish.py STORY
   python kit/check.py STORY
   ```
   Inspect `STORY/check/contact_sheet_1fps.jpg`, `STORY/check/phone_390px.jpg`, and `STORY/check/report.md` (all checks `PASS`).
6. **Optional SFX mix & mux (user-supplied clips only):**
   ```bash
   python kit/place_sfx.py STORY/cues.json --out STORY/sfx.wav
   python kit/finish.py STORY --audio STORY/sfx.wav --out STORY/final_with_sfx.mp4
   ```

---

## 4. Common Pitfalls & Fixes
- **Parenting order in Blender:** Attach all armor sets to Rory and weapons to Grit in clean neutral origin bind pose BEFORE moving character roots (`characters.place_rig(...)`), always calling `bpy.context.view_layer.update()` and setting `child.matrix_parent_inverse = parent.matrix_world.inverted()`.
- **Blender 5.2 Fog Glow enum:** In Blender 5.2 compositor, `CompositorNodeGlare` uses input `"Type"` with title-case `"Fog Glow"` and `"Quality"` `"Medium"`, with `Threshold = 9.0` so ONLY muzzle blasts bloom and metallic armor highlights stay clean.
- **No emission glow on diamond armor:** Keep `DiamondCrystalMat` purely reflective metallic/roughness (`Emission Strength = 0.0`) so surviving armor pieces never glow white at the ending.
