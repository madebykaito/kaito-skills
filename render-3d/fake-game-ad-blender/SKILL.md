---
name: "fake-game-ad-blender"
description: "Make a fake mobile game ad video (pure gameplay, 9:16, Blender-quality 3D render with heavy hit effects) from a game concept or reference clip."
---

# Fake mobile game ad: Blender pipeline

Goal: a 20–30 s vertical (1080x1920, 30 fps) "fake gameplay" ad that looks like it was made in Blender. Smooth organic models, a textured atmosphere, cartoon explosions, and no overlay text. The only text is in-game UI: gate values, barrel numbers, a squad badge, boss HP, damage numbers and a VICTORY screen. Reference style: lane-defense / crowd-runner shooters (squad runs through +/x gates, shoots barrels and a zombie horde, fights a giant boss, VICTORY).

If the user has `dead_lane_blender_source.zip` (from the Dead Lane build), ask them to attach it and start from it. It holds every file named below. Otherwise rebuild from the architecture here.

## 0. Before building
- Agree on the beats with timestamps, e.g. 0–3 s start squad, gates, barrel countdowns, a weapon upgrade, a horde, the boss in at ~19 s, boss HP hitting 0, VICTORY at ~25 s, fades in and out for a loop.
- If a reference video is given, extract frames (`ffmpeg -ss T -i ref.mp4 -frames:v 1`) and match the camera, palette and density. Never copy the creator's captions or watermark.
- Set up a task list. One full render per request: check test frames first.

## 1. Architecture (three stages)
**Setup (once):**
- Blender 4.2 or newer (5.3.1 tested). Run the Blender scripts as `blender -b --factory-startup -P <script>`; pip `bpy` is not needed.
- `python3 -m pip install numpy scipy pillow opencv-python playwright`, then `python3 -m playwright install chromium`.
- node and npm (the sim loads three.js from `node_modules`; `make.sh` runs `npm i three`) and ffmpeg.
- Poppins Bold and ExtraBold (OFL) are in `assets/fonts`. The scripts find them there, in `$FGA_WORK/fonts`, or in `$FGA_FONTS`.

**Working folder:** copy the files from `scripts/blender/` and `scripts/sim/` into one working folder and run everything from there. Every script reads and writes in that folder: the current directory, or `FGA_WORK` if you set it (state/, frames/, test/, scene.blend, textures, audio.wav).

**One command:** `bash scripts/make.sh WORK draft` runs the whole pipeline below (it copies the scripts to WORK, starts the local server, and stops it) and writes `WORK/ad.mp4`. `draft` renders 270x480 at 2 samples; `full` renders 540x960 at 4 samples. The steps by hand, in order: `export_state.py`, `gen_tex.py`, `scene_build.py`, `audio.py`, `frame.py 0 810 frames SPP WxH`, `post.py render ad.mp4`.

1. **Game sim (JS, deterministic):** `main.js` + `fx.js`, run headless in Playwright Chromium (`--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`) behind `python3 -m http.server 8765`. Fixed DT=1/30 and a seeded PRNG. It owns all gameplay: squad formation, gates, barrel HP, zombie spawn/kill, rockets, boss walk/HP, and the particle sim (fire/smoke/glow billboards, streak tracers, debris, flat decals). `window.nextState()` returns per-frame JSON. `export_state.py` dumps `state/f0000.json…` plus `world.json` (barrel layout) and `events.json` (for audio). The whole dump takes about 5 s.
2. **Blender render (bpy from pip, `pip install --break-system-packages bpy`):** `scene_build.py` builds `scene.blend` once. `frame.py F0 F1 OUT [spp] [WxH]` opens it, applies each state JSON and renders PNGs. It skips frames that already exist, so a stopped render can resume.
3. **Post (Python):** `post.py` upscales, sharpens, does a light grade and vignette, then draws the HUD with PIL (Poppins Bold): squad badge pill, boss HP, damage numbers, white flash, VICTORY emblem (rays, golden triangle, gradient text), and fades. It pipes raw frames to ffmpeg together with `audio.wav` (libx264 veryfast crf 17, aac, `+faststart`), writes a temp name ending in `.mp4`, and renames it when ffmpeg exits 0.

The sim exports HUD positions as normalized screen coordinates from a three.js camera that matches Blender's camera (`sensor_fit='VERTICAL'`, `angle_y` = the three fov). So the HUD lines up without re-projecting.

## 2. Coordinate mapping
three (x,y,z) → Blender `(-x, z, y)`. Euler YXZ from three → Blender: build R = Ry·Rx·Rz, then `P R Pᵀ` with P=[[-1,0,0],[0,0,1],[0,1,0]], then extract XYZ euler (b=asin(-R20), a=atan2(R21,R22), g=atan2(R10,R00)). Vectorize this in numpy. Camera: `(look-pos).to_track_quat('-Z','Y')`.

## 3. Models (what made them stop looking sloppy)
- **Bodies = metaballs.** Make chains of balls along bone segments with interpolated radii, plus ellipsoid "muscle" blobs, then `bpy.data.meshes.new_from_object(evaluated)`. Calibrate: visible radius ≈ 0.70 × influence radius for chained balls and 0.574 for an isolated ball (threshold 0.6, stiffness 2). Resolution is 0.03 for humans and 0.07 for the boss, with an optional Displace (clouds) for lumpy flesh. The Skin modifier gave blobby, broken giants, so don't use it for big characters.
- Assign materials per face by nearest segment label (pants/shirt/skin/boot/glove).
- Accessories are built with bmesh (beveled boxes, cones, uv-spheres, tori) and joined: vest, pouches, helmet + rim, visor, backpack, a minigun with 6 chrome barrels and gold rings, or a rocket launcher (olive tube, gold tip).
- Walk cycles: 12 pre-baked pose meshes per character (leg FK: swing = sin θ·0.55, knee bend = max(0, sin(θ+1.3))·0.9). Zombies also get a "fall" pose (limbs spread) for flying and dead bodies. The boss gets 12 poses, swapped with `obj.data = pose[k]`.
- Crowds use a Geometry Nodes instancer: a point mesh rebuilt each frame with attributes `pidx` (INT), `rot`, `scl` (vector), `tint`, `flash`. Nodes: Collection Info (separate + reset children, objects named `name_00…`), Instance on Points with Pick Instance, Euler to Rotation. Shaders read per-instance attributes with an Attribute node of type INSTANCER. The boss uses OBJECT-type attributes (custom props `dmg`, `hitf`) for spreading glowing damage cracks and hit flash.

## 4. Materials and atmosphere
- Procedural noise is very costly on CPU Cycles. Bake big surfaces to images in numpy instead: a tileable asphalt (periodic FFT noise, cracks from |band-noise|<eps ridges, repair patches, stains, yellow double centre line, white edge and dashed lines) plus a height map for Bump, and a facade window-grid tile with an alpha mask for buildings. Cap all remaining Noise detail at 2. Keep Bump only on large or hero surfaces.
- City: thousands of boxes in one bmesh with face attributes `bcol` and `roof`, UVs in metres/4.2 for the window grid, setback tiers and roof units.
- Barrels are red coated metal with ribs and caps. The numbers are Blender text objects (Poppins Bold) tangent to the barrel at ~30° toward the camera, with a dark offset copy as a shadow. Update `text.data.body` only when HP changes.
- Gates: posts, neon strips, a translucent emissive glass panel (blue for +, red for −), and an extruded label with a dark bevelled copy behind it as an outline.
- Pickups get a green outline from a Solidify shell (offset 1, flip normals, material offset). Cycles has no backface culling, so the outline material is a Mix of Emission (front) and Transparent (Backfacing=1).
- World: a constant pale-blue background (no Nishita sky; it's too slow), a sun at ~42° elevation with angle 2.5° for soft shadows, and Standard view with the "Medium High Contrast" look at exposure −0.4. AgX washes out stylized fire.
- Compositor (5.x API: `bpy.data.node_groups.new(type='CompositorNodeTree')`, `scene.compositing_node_group`, a NodeGroupOutput socket, `ShaderNodeMix` for mixing): Mist pass^0.85 × 0.7 mixed toward fog colour (0.5,0.62,0.8), then a Glare node (Type 'Bloom', threshold 1.2, strength 0.55).

## 5. Hit effects (the "crazy" part)
- **No transparency on puffs.** Stochastic alpha at 4 spp became speckled grey fog. Render fire and smoke as **opaque displaced icospheres** and fade them by shrinking (radius ∝ sqrt(alpha)). Fire uses emission with a saturated ramp colour and a facing-based yellow-white core (strength 1 + 1.5·core). Smoke is grey diffuse with noise bump, capped at radius 2 m. The result is a cartoon Blender explosion.
- Glows are additive: Transparent + Emission×alpha×facing² via an Add shader, which is noise-free. Clamp the radius to 1.3 m or upgrade bursts blow out the squad.
- Tracers are capsule instances aligned to the velocity (`al=asin(dz)`, `γ=atan2(-dx,dy)`), with emission brightest at the head (Generated Y^1.5). White sim tracers are recoloured orange (1, 0.62, 0.22).
- Shockwave rings are a UV-mapped disc with a thin emissive band (1-((r-0.88)/0.07)²). Drop flat glow discs, which read as beige pancakes. Scorch decals are dark noise discs.
- Point-light pool (8): each frame, put lights on the biggest fire/glow particles (energy ≈ 700·size²·alpha, max 60k, orange) so explosions light up the deck and characters.
- In the sim, each kill adds a dark-red goo puff, blood droplet streaks with gravity, a short glow pop and a white hit flash on the instance (`flash` attribute, about 0.15 s). Barrel blasts fling zombies with velocities and spin. The camera shake is smooth (sums of sines × decaying shake), never random jitter.

## 6. Render settings and speed (2-core CPU, no GPU)
- Cycles CPU, 540x960, 4 spp adaptive, OIDN denoise quality FAST + prefilter FAST, max_bounces 0 (direct light + world only looks the same and is about 25% faster), transparent bounces 10, persistent data on. This runs at about 8 s/frame, so 810 frames take about 1.8 h. On an Apple-silicon Mac the draft (270x480, 2 samples) took 0.7 s a frame, 9 minutes for all 810; the whole `make.sh draft` run took about 15 minutes. Post upscales ×2 with Lanczos + unsharp (0.55 at σ 1.6).
- EEVEE does work headless via llvmpipe but was slower (37 s/frame at 1080p).
- Run the full render with Bash `run_in_background` (max 2 h timeout; the script resumes if re-run) and a Monitor that reports progress every 200 frames and stops on failure.
- Before the full render, profile by toggling components (FX, lights, characters, city, single materials → diffuse) at 360x640. Then render 4–6 test frames at the busiest moments (gate pass, barrel explosion, upgrade, boss walk, boss death, victory) and look at them.

## 7. Audio (numpy/scipy, from events.json + per-frame `gun` envelope)
Poisson gunshots (band-passed noise + low thump), booms (lowpassed noise body, crack, pitch-dropping sine thump, rumble), rocket whooshes, gate chimes (major arpeggio for +, falling notes for −), upgrade double chime, boss roar (wobbling saw/pulse through a lowpass) and footstep thumps, a victory fanfare (C-E-G-C + pad), a 128 bpm kick + sub bass bed until victory, and a noise riser through the boss fight. Then tanh-limit, normalize to −1 dB and fade.

## 8. Deliver
ffprobe to confirm 1080x1920 / 30 fps / correct duration / audio. Build a contact sheet of 8 frames across the beats and look at it. Send the MP4 and a source zip with SendUserFile. Be honest about compromises (render resolution, upscale) and offer the next variation (another game concept using the same pipeline).