# armor-test-studio: 3-tier blocky armor-test Shorts with Claude, v1, free

Available at https://theoardley.com/r/armor-test-studio/

## What you get
- **`guide.md`:** the studio guide. Open Claude Code in a copy of this folder and it builds **one** finished ~20 second vertical 3-tier armor-test Short (`1080x1920`, `30 fps`, Blender EEVEE, silent MP4 + exact frame-timed sound cue sheet):
  - **100% original blocky humanoids** (`Rory` on the left as the reactive armor tester with a 6-expression face atlas, `Grit` on the right as the range shooter in a tactical headset and safety goggles) with zero third-party game IP, zero real brands, and cartoon hit effects (dizzy stars + chest soot + impact burst) instead of blood;
  - **Seamless flat pastel-pink studio cyclorama** (`wall #C86A82`, `floor #DE8BA2`), static eye-level tripod camera (`heads ~36%`, `feet ~77%`), and studio softbox + reflection-card lighting;
  - **3-tier escalation arc (`19.73 s`, `592` frames):**
    - Tier 1 (`0.00 to 6.00 s`) **LEATHER ARMOR** vs generic Pump Shotgun -> FAIL (helmet drops in, shotgun blast rips the quilted tunic off to the floor, cartoon dizzy stars orbit overhead, red pixel `X` stamps over the chestplate icon);
    - Tier 2 (`6.00 to 10.25 s`) **IRON ARMOR** vs generic Assault Rifle -> PASS (closed-mask chrome knight helmet + articulated ribbed chestplate, 6-round burst ricochets bright white sparks, green pixel checkmark pops);
    - Tier 3 (`10.25 to 19.73 s`) **DIAMOND ARMOR** vs generic Long Sniper Rifle -> AMBIGUOUS (spiky reflective pale-teal/silver knight armor, massive dark smoke ring + warm hit core, slow-mo foreground shell flyby below the HUD, delayed crack dropping 7 chunks while most armor stays on, ending on `X [or] Check` to spark comments);
  - **Crisp pixel-art top HUD** rendered purely in Pillow: white 5x7 bitmap pixel title with dark outline, self-drawn 16x16 pixel chestplate icon, and pixel verdict stamps.
- **`kit/`:** pure Blender Python + Pillow kit (`setup.py`, `studio.py`, `characters.py`, `armors_weapons.py`, `fx.py`, `hud.py`, `render.py`, `place_sfx.py`, `finish.py`, `check.py`). No Node.js or external 3D downloads required.
- **`examples/pink_studio_armor/`:** the worked proof Short (`plan.json`, `scene.py`, `sound_plan.md`, `cues.json`, plus `mix_sfx_exact.py` and `mux_exact.sh` for 37-cue -14 LUFS mixing) ready to render straight out of the box.
- **`PROOF.md`:** measured render timings on an RTX 3070, 1-fps contact sheet verification, side-by-side frame match notes, and exact sound cue plan.

## Setup (free tools only)
You need a **Claude subscription** (for Claude Code), **Blender** (tested on **Blender 5.2.3 LTS**), and **Python 3.10+** (`pillow`, `numpy`, `imageio-ffmpeg`). No API keys, no paid accounts, no Node.js required.

1. Unzip `armor-test-studio` and open Claude Code in the folder containing `guide.md`.
2. Run the environment check once (writes `kit/env.json` with your local paths):
   ```bash
   python kit/setup.py
   ```
3. Tell Claude Code: *"Make one armor-test Short. You pick the 3 tiers and weapons."* (or give your own 3-tier armor ladder).
4. **Sound (free options, zero synthesized audio):** The kit outputs a **silent** MP4 plus `sound_plan.md` and `cues.json`. Grab real clips from **Pixabay Sound Effects** (free with no attribution required) or record **your own sound effects** on your phone (ElevenLabs works too if you already have it). Drop your clips into `STORY/sfx/`, mix onto the exact timeline with `kit/place_sfx.py`, and mux with `kit/finish.py --audio`:
   ```bash
   python kit/place_sfx.py examples/pink_studio_armor/cues.json --out examples/pink_studio_armor/sfx.wav
   python kit/finish.py examples/pink_studio_armor --audio examples/pink_studio_armor/sfx.wav --out examples/pink_studio_armor/final_with_sfx.mp4
   ```

## Exact commands a stranger runs (worked example)
```bash
# 1. Detect Blender and Python packages (writes kit/env.json)
python kit/setup.py

# 2. Render 8 keyframe stills first and inspect stills_hud/stills_grid.jpg
python kit/render.py examples/pink_studio_armor --stills 0.75,5.25,8.25,9.50,12.00,13.75,15.25,19.25

# 3. Run the full 592-frame EEVEE render (auto-checks no other blender.exe is running)
python kit/render.py examples/pink_studio_armor

# 4. Composite pixel top HUD and encode silent 1080x1920 30fps MP4
python kit/finish.py examples/pink_studio_armor

# 5. Run automated QC and build 1-fps contact sheet + 390px phone preview
python kit/check.py examples/pink_studio_armor

# 6. Optional: mix your own SFX clips from cues.json and mux onto the MP4
python kit/place_sfx.py examples/pink_studio_armor/cues.json --out examples/pink_studio_armor/sfx.wav
python kit/finish.py examples/pink_studio_armor --audio examples/pink_studio_armor/sfx.wav --out examples/pink_studio_armor/final_with_sfx.mp4
```

## Credits
Independent rebuild of vertical 3D pink-studio armor-test Shorts using free local tools: original blocky characters, original sculpted bmesh armors, unbranded generic weapons, cartoon hit effects, and original pixel HUD code. Zero third-party game IP, brand trademarks, or downloaded clips are included.
