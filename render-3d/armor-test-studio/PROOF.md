# PROOF.md: Measured Proof Render (`armor-test-studio`, v1 — Pink Studio 1:1)

Built and verified locally on Windows with free tools only (**Blender 5.2.3 LTS**, Python 3.13, `pillow`, `numpy`, `imageio-ffmpeg`, RTX 3070 8 GB, single-GPU safe runner, zero Node.js required).

## Proof Run Summary
- **Worked example:** `examples/pink_studio_armor/` (`LEATHER ARMOR` vs Pump Shotgun -> `IRON ARMOR` vs Assault Rifle -> `DIAMOND ARMOR` vs Long Sniper Rifle)
- **Output file:** `output/sauce/armor_test/proof_run/final_silent.mp4`
- **Format:** `1080x1920`, `30.00 fps`, `19.733 s` (`592` frames), H.264 `yuv420p`, `4.81 MB`, `audio_stream=False` (silent; zero code-generated audio)
- **EEVEE render time (24 samples, 1080x1920):** `316.2 s` (`5 min 16 s`, **`0.53 s/frame`**)
- **HUD composite + H.264 encode:** `13.64 s`
- **Automated QC (`kit/check.py`):** **PASS** (`0` black frames, `0` single-frame glitches, luma min `136.3` / median `143.8` / max `196.2`)

## Visual Verification
- `proof_run/check/contact_sheet_1fps.jpg` (20-frame 1-fps contact sheet)
- `proof_run/check/phone_390px.jpg` (390 px mobile legibility sheet)
- `proof_run/check/compare_vs_orig_final.jpg` (8-frame top/bottom side-by-side comparison vs reference at exact timestamps `0.75, 5.25, 8.25, 9.50, 12.00, 13.75, 15.25, 19.25 s`)

## Safety & Originality Verification
1. **100% original blocky characters:** Rory (warm tan skin, auburn tousled hair, forest-sage utility shirt, slate trousers, 6-expression reactive face atlas) and Grit (human range shooter with tactical headset and orange goggles). No characters, skins or textures copied from any game.
2. **Zero real brands:** All 3 weapons and 3 armor tiers are generic unbranded sculpted `bmesh` meshes.
3. **Cartoon hit instead of blood:** Tier 1 failure uses torn quilted leather peeling to the floor, a comic shockwave ring, chest soot, wispy smoke, and orbiting cartoon yellow dizzy stars.
4. **Genuine cliffhanger ending:** At `16.75 s`, 7 metallic dark-teal chunks crack off and clatter onto the floor while Rory's helmet, pauldrons, and cracked upper breastplate stay on, making the final `X [or] Check` stamp (`18.75 s`) an actual debate.

## Sound Plan
Frame-exact 20-cue sound sheet is shipped in `examples/pink_studio_armor/sound_plan.md` and `examples/pink_studio_armor/cues.json` for external real audio clips (Pixabay Sound Effects, personal recordings, or ElevenLabs) mixed with `kit/place_sfx.py`.
