# render-3d authors

Each kit keeps the author and licence its upstream archive stated. Fixes are the changes made here so the kit runs.

| Kit | Author | Licence | Fixes |
|---|---|---|---|
| 3d-science-shorts | Portrait science and history kit contributors | MIT | scripts/encode.py: master() adds a gain and fast-limiter pass first, because a quiet voice with sharp peaks stalled loudnorm at -15.5 LUFS and the level check failed |
| armor-test-studio | theoardley.com (named on the README page link; no personal name in the kit) | MIT (LICENSE in kit, 'armor-test-studio contributors') | none |
| couple-story | unknown | none stated | none |
| elsewhere-shorts | Nico (@nicoovance) | MIT | none |
| fake-game-ad-blender | unknown (Dead Lane build, no name in the kit) | none stated (Poppins font OFL, added under assets/fonts) | post.py and world.py: Poppins was read from a Linux-only path (/usr/share/fonts/truetype/google-fonts). Now found in $FGA_FONTS, <work>/fonts or the kit's assets/fonts (Poppins Bold, ExtraBold and OFL.txt vendored from google/fonts).; audio.py: read events.json and wrote audio.wav in the current folder, while export_state.py writes state/events.json and post.py reads audio.wav from FGA_WORK. It now uses FGA_WORK and state/events.json.; scripts/make.sh added: runs the whole pipeline in one command (the upstream kit had none). |
| history-i-guess | history-i-guess contributors | MIT | scripts/common.py: numpy import is optional, so scripts/setup.py runs before the venv exists |
| in-this-town | unknown | none stated | none |
| military-history-explainers | theoardley.com (name not stated in the kit) | MIT (LICENSE in kit) | none |
| popup-book-studio | unknown | none stated | none |
| rule-world-studio | theoardley.com (named on the README page link; no personal name in the kit) | MIT (LICENSE in kit, 'rule-world-studio contributors') | none |
| stickfit-reel | unknown (no name in the kit; reference account @appforthegym is the format it copies) | none stated (Inter font is OFL, in assets/fonts) | none |
| stickman-advanced | unknown | MIT (LICENSE in kit, 'stickman-advanced contributors') | removed kit/rater (byte-for-byte the same as rater/ apart from line endings); no code edited |
| stickman-whatif-studio | unknown | MIT (LICENSE in kit, 'stickman-whatif-studio contributors') | Unpacked kit/ and examples/ from the embedded blocks of stickman_guide.md into real files (the guide's unpack snippet also had broken line breaks); no code edited; Moved the guide text to guide.md without the embedded code; removed the CLAUDE.md-style unpack steps; kit/rater duplicate not unpacked, rater/ kept |
| story-video-studio | unknown (no name in the kit) | MIT (LICENSE in kit) | No engine code was edited. Added scripts/extract_engine.py (writes the six engine files from story_video_prompt.md), scripts/make.sh, examples/proof/ and a real SKILL.md. |
| street-scam | @fuckscales (fuckscalesstyle) | none stated for the kit; avatars are Microsoft Rocketbox (MIT), Inter font OFL | cut.py: Homebrew ffmpeg 9.1 has no libass, so the subtitles filter failed. cut.py now uses $FFMPEG, then PATH ffmpeg, then imageio-ffmpeg's build when it has the subtitles filter. |
| whatif-3d-studio | theoardley.com (named on the README page link; no personal name in the kit) | MIT (LICENSE in kit, 'whatif-3d-studio contributors') | kit/fetch_assets.py, kit/finish.py and kit/voice.py now honor WHATIF_ROOT (world.py already did), so the 570 MB of assets and the venv live outside the kit folder; Unpacked kit/ and examples/pond from the embedded blocks of whatif_guide.md (its unpack snippet had broken line breaks); Added examples/smoke (4.6 s, first line of the pond), kit/setup.sh and kit/proof.sh |
