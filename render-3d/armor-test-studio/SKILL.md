---
name: armor-test-studio
description: Make one 20 second vertical 3D armor-test Short in Blender. A blocky tester stands in a pink studio while a shooter tests three armor tiers (leather fails, iron holds, diamond ends on a debate), with a pixel HUD and verdict stamps. Silent video plus an exact sound cue sheet. Use when the user wants a game-style "which armor survives" Short, a tier ladder, or a weapon test. Free tools only.
---

# Armor Test Studio

One finished Short per run: `1080x1920`, `30 fps`, `19.73 s` (`592` frames), Blender EEVEE, H.264. The picture is silent. The kit writes a frame-timed sound cue sheet and mixes sound clips you supply. It never makes sound in code.

The look: a seamless pastel-pink studio (wall `#C86A82`, floor `#DE8BA2`), a locked eye-level camera, two original blocky people (`Rory` wears the armor, `Grit` shoots), cartoon hits (dizzy stars, soot, a shock ring) and a crisp pixel title, icon and stamp at the top.

Read `guide.md` once before you build. It has the full shot timeline and the pitfalls. `PROOF.md` has measured timings.

## When to use

- Use it for a three-step "armor test" Short: fail, pass, then an ambiguous end that sparks comments.
- Do not use it for a different number of tiers, a different set or a different cast. The three armor builds (leather, iron, diamond) and three weapons are fixed in `kit/armors_weapons.py`. Another ladder (wood, obsidian...) means writing a builder like `build_iron_armor`, which is code work, not a plan edit.

## Setup (once)

1. Copy this folder to a work folder. The kit writes `kit/env.json` and your story next to itself.
2. `python3 -m pip install pillow numpy imageio-ffmpeg`
3. `python3 kit/setup.py` finds Blender (a Blender 5.x works; tested on 5.2.3 on Windows and 5.3.1 on a Mac) and ffmpeg and writes `kit/env.json`. Set `BLENDER` to a path if it finds none.

## Make one video

Ask once: the three tiers (default leather, iron, diamond), the three weapons (default pump shotgun, assault rifle, long sniper rifle), and stills first or the full render. Then:

1. Copy `examples/pink_studio_armor/` to `examples/<slug>/`. The scene looks for the kit at `../../kit`, so keep the story folder inside `examples/`. Edit `plan.json` (titles, weapon names, verdict times, badge colours) and `scene.py`. `cues.json` and `sound_plan.md` hold the sound cues.
2. Stills gate (about 10 s each). Look at `examples/<slug>/stills_hud/stills_grid.jpg` before anything long:
   `python3 kit/render.py examples/<slug> --stills 0.75,5.25,8.25,9.50,12.00,13.75,15.25,19.25`
3. Render. `--preview` is half size and 12 samples, for a fast draft. `--start` and `--end` limit the frames. One Blender at a time: `render.py` refuses to start if another Blender runs.
   `python3 kit/render.py examples/<slug>` (full, 5 to 6 min on an RTX 3070)
4. Composite the HUD and encode: `python3 kit/finish.py examples/<slug>` writes `final_silent.mp4`.
5. Check: `python3 kit/check.py examples/<slug>` writes `check/contact_sheet_1fps.jpg`, `check/phone_390px.jpg` and `check/report.md`. Every line must say PASS. Open the sheets and look at every tile.
6. Sound (optional, clips you supply): put real clips in `examples/<slug>/sfx/`, then `python3 kit/place_sfx.py examples/<slug>/cues.json --out examples/<slug>/sfx.wav` and `python3 kit/finish.py examples/<slug> --audio examples/<slug>/sfx.wav --out examples/<slug>/final_with_sfx.mp4`. The example also has `mix_sfx_exact.py` and `mux_exact.sh` for a 37 cue mix at -14 LUFS. Free clip sources: Pixabay Sound Effects, your own recordings.

## Draft proof

`KIT_OUT=/some/folder sh kit/proof.sh` renders the first second of the example at half size and writes `$KIT_OUT/proof.mp4` (about 30 s).

## Rules that matter

1. Original characters only. No game skins, faces, names or logos.
2. No real brands. Tiers are materials, weapons are generic.
3. Cartoon hits, never blood or gore.
4. Keep the pink studio and the locked camera. Only a damped impact shake of 1 degree or less.
5. Keep the three-tier arc: fail at about 5 s, pass at about 9 s, an ambiguous ending that keeps most armor on with a few chunks falling.
6. Pixel HUD text is spelled exactly (`LEATHER ARMOR`, `IRON ARMOR`, `DIAMOND ARMOR`).
7. Free tools only. No keys, no accounts, no Node.js.

## Pitfalls

- Parent armor to Rory and weapons to Grit in the neutral bind pose before you move the rigs. Call `bpy.context.view_layer.update()` and set `child.matrix_parent_inverse = parent.matrix_world.inverted()`.
- In the Blender 5 compositor, `CompositorNodeGlare` takes `Type` = `Fog Glow`, `Quality` = `Medium`, `Threshold` = `9.0`, so only muzzle blasts bloom.
- Keep the diamond material reflective with `Emission Strength` 0, or surviving plates glow white at the end.
