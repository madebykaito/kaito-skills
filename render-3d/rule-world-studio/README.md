# rule-world-studio: blocky 3D rule-world story Shorts with Claude, v1, free

Available at https://theoardley.com/r/rule-world-studio/

## What you get
- **`guide.md`:** the studio guide. Open Claude Code in a copy of this folder and it writes, voices, and renders **one** finished ~80 to 90 second vertical blocky 3D rule-world story Short (`1080x1920`, `30 fps`, Blender EEVEE):
  - **15-beat rule-world script (~260 to 290 words, ~46 short lines, ~190 wpm):** one absurd town rule in line 1, one unfair catch, 4 rich gags, broke hero with a sad funny total, two backfiring plans at a big night party, quiet accidental discovery of an overlooked outsider, next-day payoff event, overnight town-wide flip montage, rival goes broke, `$1,000,000` bank win + generous gift, and a zero-CTA callback last line;
  - **Original blocky toy cast** built procedurally in Blender Python (beveled cube heads, custom rosy-cheek flat vector expression PNGs, saturated solid-color outfits, handheld props) with zero third-party game IP, faces, logos, or skins;
  - **Packed, sunlit toy-town sets (9 reusable locations + day/night LightPath lighting):** high aerial town opener with green mountains, puffy clouds, roads, toy cars, `SOUND BANK`, and 24+ townsfolk; golden hot tub villa terrace; stocked 3-story pastel shopping mall with 60+ product boxes, indoor palms, bunting, and shoppers; bright windowed gym; sunny porch; multi-level night party with string lights and balcony crowd; moonlit park bench; outdoor quiz stage with `50 - 0` scoreboard; and grand library finale + falling 3D confetti;
  - **Wide and medium camera framing** (characters at `25 to 45%` of frame height with rich sets around them, hard cuts every `1.4 to 3.4 s` synced to `words.json`, simple motion only);
  - **One-word centered lime-yellow gradient captions** (`#E6F24A` to `#F7E23A` with thick black outline at `60%` height, synced directly to `words.json`) + **floating gold `$` coins, gold starbursts, silver `$0` fail pops, and `+$200` / `$1,000,000` showers**.
- **`kit/`:** headless Blender 5.2 Python kit (`setup.py`, `voice.py`, `faces.py`, `sets.py`, `cast.py`, `captions.py`, `render.py`, `place_sfx.py`, `finish.py`, `check.py`).
- **`examples/sound_town/`:** the worked proof Short ("Sound Town": every time someone makes your assigned sound you get one dollar; our hero's sound is a quiet page flip) with `script.md`, `plan.json`, `scene.py`, and word timing files.
- **`PROOF.md`:** measured render time on an RTX 3070, 1-fps contact sheet verification, and honest visual notes.

## Setup (free tools only)
You need a **Claude subscription** (for Claude Code), **Blender** (tested on **Blender 5.2.3 LTS**), and **Python 3.10+** (`pillow`, `numpy`, `imageio-ffmpeg`, `faster-whisper`). No API keys, no paid accounts, no ElevenLabs required.
- **Voice for strangers:** Free local TTS (`Kokoro` or `Piper`) set up locally by Claude Code, OR record the script on your own phone and drop it in as `story/voice.wav` (Claude aligns exact word timestamps locally with `faster-whisper`).
- **Sound effects (optional, zero synthesized audio):** Drop your own 7 sound clips (free clips from Pixabay Sound Effects, personal recordings, or ElevenLabs if you have it) into `STORY/sounds/` named `coin_pop`, `coin_shower`, `sparkle_burst`, `big_coin_clang`, `cash_register`, `fail_buzzer`, and `success_ding` (`.mp3`/`.wav`/`.ogg`), run `python kit/place_sfx.py STORY`, and mix onto `final.mp4` using `ffmpeg` (the only extra tool; bundled via `imageio-ffmpeg`). No sound files are shipped in this kit.

## Exact commands a stranger runs
```bash
# 1. Detect Blender, Python packages, ffmpeg, and local voice engine
python kit/setup.py

# 2. Generate free local narration + word timestamps (or supply your own voice.wav)
python kit/voice.py examples/sound_town

# 3. Render 8 keyframe stills first and inspect stills_hud/stills_grid.jpg
#    (optional: pass --compare-orig path/to/ref.mp4 only if you want a side-by-side grid; skipped when omitted)
python kit/render.py examples/sound_town --stills 1.0,9.5,12.0,15.5,29.5,46.5,54.5,76.5

# 4. Run full headless EEVEE render (1080x1920, 30 fps; auto-checks no other blender.exe)
python kit/render.py examples/sound_town

# 5. Burn 1-word lime-yellow captions + floating coin pops and encode MP4 with voice
python kit/finish.py examples/sound_town

# 6. Run automated QC + 1-fps contact sheet
python kit/check.py examples/sound_town

# 7. Optional: put your 7 sounds in examples/sound_town/sounds/, build sfx.wav, and mux with ffmpeg
python kit/place_sfx.py examples/sound_town
ffmpeg -y -i examples/sound_town/final.mp4 -i examples/sound_town/sfx.wav -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart examples/sound_town/final_sfx.mp4
```

## Credits
Inspired by blocky 3D rule-world story Shorts on short-form video platforms. This is a 100% independent rebuild using free local tools: original characters, original town rules, original scripts, and original Python code. Zero third-party game IP, brand trademarks, or downloaded clips are included.
