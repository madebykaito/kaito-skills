# Verification for 2.1.0

Render checks for the render bundles and the render-flow run. All runs were on a 24 GB M4 Pro. The 48 GB M5 Max rerun is one command, at the end.

Engine kits rendered: 27 of 27. Cloud kits are not rendered because they need paid accounts.

## Engine kits

| Kit | Bundle | Engine | Command | Size | Frames | Wall s | Output | Result |
|---|---|---|---|---|---|---|---|---|
| 3d-science-shorts | render-3d | three Three.js (vendored r1xx) in headless Chrome for Testing 160, Python 3.12, Kokoro | `rm -rf "$KIT_OUT/turtle" && python scripts/new_story.py "$KIT_OUT/turtle" && python scripts/voice.py "$KIT_OUT/turtle" && python scripts/render.py "$KIT_OUT/turtle" frames && python scripts/encode.py "$KIT_OUT/turtle"` | 1080x1920 | 907 | 155.6 | turtle/out/short.mp4 | pass |
| armor-test-studio | render-3d | blender Blender 5.3.1 | `KIT_OUT=<out> sh kit/proof.sh` | 1080x1920 | 30 | 24 | proof.mp4 | pass |
| couple-story | render-3d | three three 0.180.0 + puppeteer-core 24.25.0, Chrome for Testing 160, node 26, macOS say | `node scripts/make.mjs --plan examples/vacuum.json --width 540 --fps 15 --limit 6 --out "$KIT_OUT/couple-story-proof.mp4"` | 540x960 | 90 | 15.5 | couple-story-proof.mp4 | pass |
| elsewhere-shorts | render-3d | three Three.js (vendored) in headless Chrome for Testing 160 via playwright-core, node 26, ffmpeg | `mkdir -p "$KIT_OUT/pool" && cp projects/pool/shotlist.json "$KIT_OUT/pool/" && node engine/render.mjs "$KIT_OUT/pool/shotlist.json" --workers 2` | 1080x1920 | 360 | 139.2 | pool/out/final.mp4 | pass |
| fake-game-ad-blender | render-3d | blender 5.3.1 | `bash scripts/make.sh WORK draft (sim in Playwright Chromium -> gen_tex -> scene_build -> audio -> frame.py 0 810 at 270x480 2spp -> post.py)` | 1080x1920 (frames rendered at 270x480, upscaled in post.py) | 810 | 700 | proof/ad.mp4 | pass |
| history-i-guess | render-3d | three Three.js (vendored) in headless Chrome for Testing 160, Python 3.12, Kokoro | `rm -rf "$KIT_OUT/coffee" && $PY scripts/new_video.py "$KIT_OUT/coffee" --topic coffee && cp examples/coffee/script.json examples/coffee/sounds.json examples/coffee/scenes.js examples/coffee/sources.md "$KIT_OUT/coffee/" && $PY scripts/textures.py crop redsea 2 36 24 52 && $PY scripts/narrate.py "$KIT_OUT/coffee" && $PY renderer/render.py "$KIT_OUT/coffee" frames --workers 4 && $PY scripts/sound.py "$KIT_OUT/coffee" && $PY scripts/encode.py "$KIT_OUT/coffee"` | 1080x1920 | 618 | 361.4 | coffee/out/coffee_9x16.mp4 | pass |
| in-this-town | render-3d | three three 0.180.0 + puppeteer-core 24.25.0, Chrome for Testing 160, node 26, macOS say | `node scripts/make.mjs --plan examples/payday.json --width 540 --fps 15 --limit 6 --out "$KIT_OUT/in-this-town-proof.mp4"` | 540x960 | 90 | 8.7 | in-this-town-proof.mp4 | pass |
| military-history-explainers | render-3d | blender 5.3.1 | `python3 kit/setup.py --no-kokoro; python3 kit/voice.py S; python3 kit/render.py S --preview; python3 kit/finish.py S (S = copy of examples/propeller_gun)` | 1080x1920 | 2019 | 575 | story/final.mp4 | pass |
| popup-book-studio | render-3d | three Three.js (vendored) in headless Chrome for Testing 160 via Playwright, Python 3.12 | `rm -rf "$KIT_OUT/book" && $PY scripts/new_book.py "$KIT_OUT/book" --starter && cd "$KIT_OUT/book" && $PY engine/make.py render --fmt 9x16 --frames 0-89 --workers 2 && $PY engine/make.py sound && $PY engine/make.py encode --fmt 9x16 && ffmpeg -y -loglevel error -i out/7_wonders_9x16.mp4 -t 3 -c copy out/proof.mp4` | 1080x1920 | 90 | 184.6 | book/out/proof.mp4 | pass |
| rule-world-studio | render-3d | blender Blender 5.3.1 | `KIT_OUT=<out> sh kit/proof.sh` | 1080x1920 | 30 | 219 | proof.mp4 | pass |
| stickfit-reel | render-3d | blender 5.3.1 | `python3 scripts/make.py <run>/plan.json --preview (plan = examples/light-vs-heavy/plan.json)` | 540x960 | 480 | 111 | light-vs-heavy/video_preview.mp4 | pass |
| stickman-advanced | render-3d | blender Blender 5.3.1 | `KIT_OUT=<out> sh kit/proof.sh` | 1080x1920 | 30 | 492 | proof.mp4 | pass |
| stickman-whatif-studio | render-3d | blender Blender 5.3.1 | `KIT_OUT=<out> sh kit/proof.sh` | 1080x1920 | 140 | 111 | proof.mp4 | pass |
| story-video-studio | render-3d | prompt three.js 0.160.0 in Chromium via Playwright 1.66 (software WebGL) | `bash scripts/make.sh $P/part1 $P/out (P has part1/ copied from examples/proof; TAIL=2.0)` | 1080x1920 | 208 | 60 | proof/out/video.mp4 | pass |
| street-scam | render-3d | blender 5.3.1 | `fetch_avatars.py Male_Adult_14 Female_Adult_05; blender -b -P example/build_bracelet.py -- --save X.blend; blender -b X.blend -P blender/render_shots.py -- --out shots --percent 25 --samples 8; python3 cut.py build edit.json --out bracelet.mp4` | 1080x1920 (shots rendered at 270x480, upscaled in cut.py) | 384 | 490 | bracelet.mp4 | pass |
| whatif-3d-studio | render-3d | blender Blender 5.3.1 | `KIT_OUT=<out> sh kit/proof.sh` | 1080x1920 | 139 | 286 | proof.mp4 | pass |
| anime-anatomy | render-2d | canvas (Chrome via playwright-core 1.66.0, Node, ffmpeg) Node 26.13.1, playwright-core 1.66.0, Chrome for Testing 1259 | `proof.cmd from render.json: node scripts/render.mjs --plan examples/shoulders.json --width 640 --silent --limit 6` | 640x360 | 180 | 14 | anime-anatomy-proof.mp4 | pass |
| dark-story-reels | render-2d | canvas (SVG drawn in headless Chrome, Python, Kokoro voice, ffmpeg) Chrome for Testing 1259, Python 3.12 venv from setup.py, kokoro-onnx 0.5.x/faster-whisper base.en | `sh scripts/proof.sh (draw 6 scenes, prep, voice, plan, music, render, encode on the first 3 lines of examples/smile)` | 1080x1920 | 355 | 63 | story/out/smile_proof_9x16.mp4 | pass |
| doodle-love-story | render-2d | canvas (headless Chrome over CDP, Python) Chrome for Testing 1259 (Playwright cache), Python 3.12 | `proof.cmd from render.json: plan.py + render.py frames + encode.py --crf 28 on examples/wrens-copier` | 1080x1920 | 834 | 14 | story/out/wrens_copier.mp4 | pass |
| explainer-reel-studio | render-2d | canvas (HTML + GSAP in Playwright Chromium, Python Kokoro voice, ffmpeg) Node 26.13.1, playwright 1.64.1 (chromium-1248), gsap 3.15.0, Python 3.13.9, kokoro-onnx, faster-whisper | `sh scripts/proof.sh (unpack from explainer_prompt.md, setup, voice.py, render.js final --workers 3, sound.py, finish.py, check.py on examples/claude_skills_story.json)` | 1080x1920 | 1570 | 359 | claude_skills.mp4 | pass |
| map-story-explainer | render-2d | canvas (headless Chrome over CDP, Python) Chrome for Testing 1259 (Playwright cache), Python 3.12 | `proof.cmd from render.json: voice.py --engine silent, plan.py, render.py frames, encode.py --silent --crf 28 on examples/berlin_wall` | 1920x1080 | 1744 | 193 | story/out/berlin_wall_16x9.mp4 | pass |
| mindset-race | render-2d | canvas (headless Chrome over CDP, Python) Chrome for Testing 1259 (Playwright cache), Python 3.12, numpy/pillow/websockets/imageio-ffmpeg latest | `plan.py + render.py frames --workers 3 + encode.py --crf 28 on examples/thin_ice` | 1080x1920 | 972 | 33 | story/out/thin_ice.mp4 | pass |
| moment-reel | render-2d | canvas headless Chrome for Testing (Playwright chromium 1259) + imageio-ffmpeg + Kokoro-82M + faster-whisper | `sh scripts/proof.sh (check_script, narrate, plan, cartoon render frames --workers 4, sound, encode)` | 1080x1920 | 1405 | 554 | hand_of_god/out/hand_of_god_9x16.mp4 | pass |
| motion-design-studio | render-2d | python python 3.12 + skia-python 144.1 + ffmpeg | `python3 scripts/render.py --size 360 --fps 30 --out $KIT_OUT/proof.mp4` | 640x360 | 300 | 2 | proof.mp4 | pass |
| perfect-loop | render-2d | canvas headless Chromium (Playwright chromium-headless-shell 1259) + bundled ffmpeg | `scripts/make.py --folder <copy of examples/blob>; scripts/seam_check.py` | 1080x1920 | 210 | 12 | blob/out/loop.mp4 | pass |
| riddle-studio | render-2d | canvas headless Chrome for Testing (Playwright chromium 1259) + imageio-ffmpeg + Kokoro-82M + faster-whisper | `sh scripts/proof.sh (prove, check_script, narrate, plan, render frames --workers 4, sound, encode)` | 1080x1920 | 1206 | 472 | moon_gem/out/moon_gem_9x16.mp4 | pass |
| science-shorts-studio | render-2d | canvas headless Chrome for Testing (Playwright chromium 1259) + imageio-ffmpeg + Kokoro-82M + faster-whisper | `sh scripts/proof.sh (check_script, narrate, plan, render frames --workers 4, sound, encode)` | 1080x1920 | 1676 | 763 | cloud_weight/out/cloud_weight_9x16.mp4 | pass |

## Blender

Blender Blender 5.3.1 from Homebrew, run headless with `blender -b`. Notes per kit:

- armor-test-studio: pass, 24 s, 1080x1920. First 30 of 592 frames, no kit code changed. CLAUDE.md moved to guide.md, SKILL.md rewritten, kit/proof.sh added.
- fake-game-ad-blender: pass, 700 s, 1080x1920 (frames rendered at 270x480, upscaled in post.py). Ran on Blender 5.3.1 with no bpy pip install (blender -b -P). three.js 0.187 from npm worked with the unpinned sim. Setup+sim+scene 100 s, frames 0.5 s each (about 8 min), post about 3.5 min. Game audio is made in code (audio.py).
- military-history-explainers: pass, 575 s, 1080x1920. Blender 5.3.1 ran the upstream code unchanged. Voice was macOS say (no Kokoro). Render 360 s at preview size, finish 166 s, voice 49 s, setup ~20 s. kit/check.py PASS.
- rule-world-studio: pass, 219 s, 1080x1920. First 30 of 2580 frames with the shipped words.json captions, silent. 219 s wall was under machine load 45 to 60 (an idle run took 60 s). No kit code changed. CLAUDE.md moved to guide.md, kit/proof.sh added; proof links kit/ into the story copy because scene.py looks for it beside itself.
- stickfit-reel: pass, 111 s, 540x960. Ran unchanged on Blender 5.3.1: 16 s toon video, 96 s figures + 10 s compose; the beat is made in code. Only numpy and Pillow needed.
- stickman-advanced: pass, 492 s, 1080x1920. Example 'The Shoemaker Who Robbed a Town Hall', first 30 of 1880 frames, --v3b art look, no dissolves; includes drawing 55 characters and Kokoro voice for the full 62 s script. Art pack kept whole: all 129 PNGs are referenced by name in kit code or the example, and the big textures are already palette PNGs. Folder 18.5 MB (18,531,441 bytes) before proof-only files.
- stickman-whatif-studio: pass, 111 s, 1080x1920. Smoke example end to end with Kokoro voice (4.67 s, 140 frames). No Blender 5 failures. Added kit/proof.sh.
- street-scam: pass, 490 s, 1080x1920 (shots rendered at 270x480, upscaled in cut.py). Example is silent (synth music and sfx in cut.py). Blender 5.3.1 ran build_bracelet.py unchanged, cams-inside-people check printed []. Needs numpy, scipy, imageio-ffmpeg (venv outside repo) and ~230 MB of Rocketbox avatars in ROCKETBOX dir.
- whatif-3d-studio: pass, 286 s, 1080x1920. Cold run from an empty WHATIF_ROOT: venv, 570 MB assets, Kokoro voice, 140 preview frames, sound, captions. 4.63 s. No Blender 5 failures.

## Notes for the other engine kits

- 3d-science-shorts: turtle example, full 30 s story from new_story.py through encode.py
- couple-story: vacuum example, first 6 s at 540x960 15 fps with the macOS say voice
- elsewhere-shorts: pool example, 2 shots, 12 s; the kit has no draft size, frames are always 1080x1920; room tone only, no voice file
- history-i-guess: coffee example, 20.6 s, 618 frames, 4 workers, machine under heavy load from other renders
- in-this-town: payday example, first 6 s at 540x960 15 fps with the macOS say voice
- popup-book-studio: draft: first 3 s (90 frames, 9:16 only) of the 36 s 7 Wonders book, sound and encode real, then trimmed; the full film is 25 to 60 min CPU
- story-video-studio: Prompt kit: the engine lives inside story_video_prompt.md. Proof is a 7 s scene (one room, door, stickman, HUD, rule sticker, captions, end card) voiced by macOS say via engine offline (no Kokoro), faster-whisper base.en for word times. Engine files ran unchanged. Voice 28 s incl. model download, render 38 s, encode and mix ~10 s. Chunk check 0 bad, dropout scan OK, -14.6 LUFS.
- anime-anatomy: Silent 6 s draft of examples/shoulders.json at half-HD; timing used macOS say (Daniel). Ran from a copy under scratchpad/env with CHROME_PATH set, since npm ci writes node_modules.
- dark-story-reels: Proof is 11.8 s with Kokoro voice, music bed and sfx (aac present); the full 62 s example was not rendered. Added scripts/proof.sh. Setup needed SSL_CERT_FILE=/etc/ssl/cert.pem for python.org Python; documented in SKILL.md.
- doodle-love-story: Silent proof; example keeps the @yourhandle placeholder (plan.py warns). A chromium wrapper on PATH stood in for Chrome.
- explainer-reel-studio: Full 52 s reel from an empty folder with voice, sfx and music; check.py all PASS. Added scripts/setup.sh, make.sh, proof.sh and wrote SKILL.md; kit stays packed in explainer_prompt.md. Mixkit assets are downloaded into the work folder, never the repo.
- map-story-explainer: Silent-voice proof (silent engine times to 150 wpm). Kokoro path not run here. sound.py fails on a silent voice.wav (loudnorm -inf), so the proof skips it.
- mindset-race: Silent proof; the kit's find_browser needs Chrome/Edge/Chromium on PATH or in /Applications, so a chromium wrapper on PATH was used here (no code change).
- moment-reel: 46.8 s Hand of God, h264+aac, full-size frames (the cartoon renderer has no draft size; encode.py assumes 1080x1920); also wrote the 7:8 X cut 9.04 MB; setup 38 s plus 100 s of installs
- motion-design-studio: 10 s 30 fps, h264+aac; audit.py passed; synthesized contact sounds only, no voice
- perfect-loop: 7.00 s h264+aac; seam check PASS; no draft form (14 s total)
- riddle-studio: moon_gem 40.2 s, riddle proof PASS, full-size frames (no draft size); 7:8 X cut 9.1 MB also written
- science-shorts-studio: cloud_weight 55.9 s, full-size frames (no draft size); 7:8 X cut 9.02 MB also written

## Cloud kits, not rendered

| Kit | Accounts needed |
|---|---|
| ai-history-shorts | ChatCut account with credits (sign in inside ChatCut Desktop) |
| ai-ugc | VIDLAB_API_KEY, ELEVENLABS_API_KEY |
| cinematic-ai-film | VIDLAB_API_KEY, ELEVENLABS_API_KEY |
| explainer3d-reel | VIDLAB_API_KEY, ELEVENLABS_API_KEY |
| self-install-reel | VIDLAB_API_KEY, or a Higgsfield login (higgsfield auth login) |

## render-flow run

A brief went through script, voice, storyboard, scene build, render, judge and finish with no video model.

- Kit: motion-design-studio (python), video model used: no
- Final: out/final.mp4, 1080x1920, 60 fps, 10 s, audio aac, sha256 7c708f5df73348b84d361aad37248a703a122b9f22e71cb4268c8ab1636f3342
- Wall time: 65.877 s over the measured commands
- Automated final check: ship. Human gate pending. The two rear cards briefly retain the kit's stock labels Form and Grid.

| Stage | Result | Wall s | Note |
|---|---|---|---|
| brief | ok | 0.022 | Fictional Lumen Tea gift card. Script, 15 hooks and shot list written for this test. No audience research or real claims. |
| validate | ok | 0.036 |  |
| hooks | ok | 0.034 |  |
| score | ok | 0.041 | Host ranking of the 15 candidates expanded into the ordered pair results. |
| lint | ok | 0.043 |  |
| lines | ok | 0.035 |  |
| voiceover | fallback | 0.062 | Svara mlx-audio Python missing. Used offline macOS say with Samantha instead. |
| narration | ok | 3.685 |  |
| timing | ok | 0.306 | Measured each local AIFF with ffprobe. Slowed the speech slightly, fitted pauses to the 10 s kit timeline, mixed with ffmpeg and wrote parts.json and measured_ms. |
| retime | ok | 0.041 |  |
| lint | ok | 0.045 |  |
| validate | ok | 0.04 |  |
| pick | ok | 0.033 |  |
| scene-build | ok | 0.022 | Wrote the storyboard and project.json using the documented template. After reviewing the draft, brightened the green accent from 147255 to 309471. |
| storyboard | ok | 0.031 |  |
| draft | ok | 2.55 |  |
| draft-judge | ok | 1.003 | 76 hold. Draft was 30 fps, colour shifted to the green end card, and the end card held still. mlx_vlm unavailable. |
| full | ok | 21.987 |  |
| judge | ok | 15.502 | 91 hold. The end card is static at 9.03 to 10.00 s. Four visual checks skipped because mlx_vlm is unavailable. |
| music | fallback | 0.061 | No local ComfyUI at 127.0.0.1:8188. Composed an original instrumental and used music --finish. |
| compose | ok | 0.538 |  |
| bed | ok | 0.938 |  |
| captions | ok | 1.806 | Headless Chrome rendered 4 line-timed PNGs using voice/parts.json. No forced word alignment. |
| finish | ok | 9.459 | reel-assemble used one clip, four captions, local voice and ducked bed. Original kit audio dropped. Two numbered renders verified. |
| final-judge | ok | 6.654 | 100 ship on automated final checks, no human decision recorded. |
| probe | ok | 0.096 |  |
| decode | ok | 0.716 |  |
| status | ok | 0.091 |  |
| human-gate | pending | 0 | Pending review. No approval recorded or publishing performed. |

## Rerun on the M5 Max

Install Blender, ffmpeg, Node and Python, run each kit's `setup` from its `render.json`, then:

```sh
node tools/render-kits.mjs proof --out /tmp/kaito-proof
```

It runs every kit that has a proof command, checks each output with ffprobe and writes `proof.json` with the wall time per kit. Pass kit names to run a subset.

## Second runs

The table above holds the first run of each kit, by the agent that prepared it, on a machine busy with other renders. These kits were run a second time with `node tools/render-kits.mjs proof` and passed the ffprobe check: armor-test-studio (7 s), doodle-love-story (19 s), mindset-race (40 s), motion-design-studio (7 s). The render-flow final video was also checked a second time with ffprobe. The other kits have one run each. Several Blender proofs are short drafts (30 frames) and popup-book-studio renders 3 s, because a full film takes too long for a check.
