# CLAUDE.md: build ONE blocky 3D rule-world story Short (`rule-world-studio`, v1, free tools only)

You are Claude Code, and this folder is a one-video 3D studio. Follow this file top to bottom to write, voice, and render **one** finished ~80 to 90 second vertical blocky 3D rule-world story Short (`1080x1920`, `30 fps`, Blender EEVEE, tested on **Blender 5.2.3 LTS**, centered one-word lime-yellow captions, floating gold coin pops).

---

## 1. Hard Rules (Never Break These)

1. **100% original characters and world.** Build original low-poly toy-block figures (`kit/cast.py` + `kit/faces.py`: beveled cube heads, rosy-cheek vector expression PNGs, saturated solid-color outfits, distinct hats and handheld props). NEVER use third-party game names, logos, avatar silhouettes, UI bars, game sounds, or look-alike faces.
2. **100% original story.** Every Short gets a brand-new town rule, brand-new cast, brand-new comedic backfires, non-copied payoff event, and original callback ending.
3. **Strict 15-beat story structure (~260 to 290 words, ~46 short lines, ~86 s at ~190 wpm):**
   - Line 1 = the town rule ("In this town, every time ___, you get one dollar.").
   - Line 2 = the unfair catch ("Here's the catch. Someone else has to ___.").
   - 4 rich characters, one quick visual gag each (bank balcony/hot tub, shopping mall, gym, baby stroller).
   - "And me?" Broke hero with a sad funny lifetime total ("In twelve years, I made three dollars...").
   - Big night party: Plan 1 fails (`$0` silver coin fail pop); Plan 2 backfires and makes someone else `$200` (`+$200` gold coin shower).
   - Walking home alone at night -> gold starburst `$1` / `$3` / `$6` -> discovers an overlooked outsider in a quiet moonlit park (`$9` giant coin).
   - Next-day payoff event (`50 - 0` scoreboard) + calm comeback line.
   - Overnight town-wide flip montage cutting across all 4 rich characters; rich rival goes broke (`$0`).
   - Low-angle towering Bank win (`#1 ME $1,000,000` + falling 3D confetti) + generous gift for the outsider + zero-CTA callback last line.
4. **Busy, sunlit toy town (ZERO empty single-color backgrounds):**
   - Every daytime shot shows bright sky-blue with puffy white clouds, layered green mountains, palm and round trees, buildings, detailed ground (roads with lane marks, crosswalks, checkered tiles, grass), props (cars, benches, lamps, balloons, bunting), and background townsfolk (`5 to 24+`).
   - Interiors (mall, gym, party) are packed with shelves of colored boxes, indoor palm planters, big shop signs, windows showing outside hills, mirrors, racks, mats, string lights, and balcony crowds.
   - Night shots use deep purple sky (`#261B5E`), glowing white moon, dark purple clouds, silhouetted trees, and warm streetlamps.
   - Always use `srgb_to_linear` for hex/RGB materials and a `LightPath (Is Camera Ray)` World shader so daytime ambient illumination stays bright neutral warm instead of tinting characters blue.
5. **Wide & medium framing first:** Keep full-body characters around `25 to 45%` of frame height surrounded by their set (rare close-ups: at most 1 in 6 shots). Open with a high aerial establishing shot of the whole town (`0 to 3 s`) and finish the big Bank win (`~76 s`) with a low worm's-eye angle + falling 3D confetti.
6. **Fast cuts (`1.4 to 3.4 s`) snapped to `words.json` + simple motion ONLY:** Gentle idle bob, arm raises, head turns, expression swaps, prop reveals, slow camera creep, floating coin pops. Zero running, jumping, contact, or complex walk cycles.
7. **Captions & money pops (`kit/captions.py`):**
   - **Captions:** ONE spoken word at a time taken directly from `words.json` (including `$1`, `$3`, `$200`), rendered in a **lime-yellow top-to-bottom gradient (`#E6F24A` to `#F7E23A`)** with a thick black outline (`11 px` stroke), centered horizontally at `60%` of frame height.
   - **Money pops:** Floating gold `$` coins (`+$1`) kept clear of signs and faces, radiant gold/yellow starbursts (no white blobs, never duplicate the caption's dollar amount inside the starburst), silver `$0` fail pops, giant `$9` coin, and `+$200` / `$1,000,000` coin showers.
8. **Free tools only for strangers:** Voice uses free local TTS (`Kokoro` or `Piper`) or the user's own phone recording (`story/voice.wav`) aligned locally with `faster-whisper`. Never require ElevenLabs or paid APIs.
9. **Still gate + single GPU render:** Render 8 keyframe stills first (`kit/render.py story --stills ...`) and inspect `stills_hud/stills_grid.jpg` before running the full render. Check `tasklist` for any running `blender.exe` (one GPU render at a time).
10. **Zero code-generated music or SFX:** Never synthesize audio in code. Encode clean voice-only MP4s by default.

---

## 2. User Prompt Flow (Ask Once, Then Wait)

When a user opens Claude Code in this folder, ask **one** short message with 3 questions, then wait:
1. **The town rule:** Give one absurd rule (default: every time someone makes your assigned sound you get one dollar) or say **"you pick"** to pitch 3 original rules.
2. **The voice:** Free local TTS (`Kokoro` / `Piper`, default) or their own phone recording (`story/voice.wav`).
3. **Render mode:** `"stills"` (script + shot list + 8 set stills first, recommended) or `"full"` (full `1080x1920` `30 fps` EEVEE Short + 1-fps contact sheet).

Confirm everything is free and local with zero paid keys or accounts.

---

## 3. Step-by-Step Build Workflow

1. **Setup (`python kit/setup.py`):** Writes `kit/env.json` with local Blender (`5.2.3 LTS` tested), Python, ffmpeg, and local voice status.
2. **Script & shot list (`story/script.md`, `story/plan.json`):** Write the 15-beat script (~260-290 words) and ~36 wide/medium shots.
3. **Voice & word timings (`python kit/voice.py story`):** Generate local TTS or align `story/voice.wav` with `faster-whisper` -> `story/words.json`. Snap every shot window in `plan.json` to exact `words.json` timestamps.
4. **Inspect 8 set stills (`python kit/render.py story --stills 1.0,9.5,12.0,15.5,29.5,46.5,54.5,76.5`):** Verify framing (`25-45%` body height), zero empty backgrounds, sign legibility, coin placement, and lime-yellow captions before full render.
5. **Full headless EEVEE render (`python kit/render.py story`):** Single-GPU safe render to `story/frames/`.
6. **Burn captions + coin pops + voice encode (`python kit/finish.py story`):** Writes `story/final.mp4` (`libx264`, `yuv420p`, `30 fps`, `+faststart`).
7. **Automated QC + 1-fps contact sheet (`python kit/check.py story`):** Verifies resolution, fps, zero black frames, audio stream, and writes `story/check/contact_sheet_1fps.jpg` + `story/check/report.md`.
