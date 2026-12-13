# Video (HyperFrames)

Write HTML, render video. The entry points, tooling and adapters are for HyperFrames compositions, not product UI. The studio and Local Reel tables are for voice, captions and Reels made on this Mac.

Entry points:

| Skill | Use when |
|---|---|
| `hyperframes` | Authoring any composition: scenes, captions, voiceover, audio-reactive visuals, transitions. The default. |
| `website-to-hyperframes` | The user gives a URL and wants a video, promo or social ad from that site. |
| `remotion-to-hyperframes` | The user explicitly asks to port an existing Remotion project. Only then. |

Tooling:

| Skill | Use when |
|---|---|
| `hyperframes-cli` | Running the pinned HyperFrames CLI: init, check, inspect, preview, render, doctor. |
| `hyperframes-media` | Sourcing and making media, including voiceover, transcription, and background removal. |
| `hyperframes-registry` | Installing registry blocks and components with `hyperframes add`. |
| `contribute-catalog` | Contributing a new block upstream to the public catalog. Only then. |

Studio (make a voice and captions for a Reel, Short or ad, local first):

| Skill | Use when |
|---|---|
| `voiceover` | A script must be spoken: rewrite for the ear, TTS per line (svara, Maya2, rumik-oss, Chatterbox, Indic Parler, Sarvam), `voice.wav` at 48 kHz and -16 LUFS, timed parts and word timings. In a Reel project it reads `lines.json` from `video-script`. |
| `captions` | A video needs caption PNGs that shape Bengali and other Indic scripts: phrase captions from word times in the brand look, with an optional active-word highlight, or timed from the voiceover parts; or a whisper.cpp transcript of existing video. |

Local Reel (a Reel made on this Mac from one project folder; the chain is the Local Reel recipe in [recipes.md](../recipes.md); stills and clips are in [media.md](media.md)):

| Skill | Use when |
|---|---|
| `video-script` | The Reel needs its brief, hooks, script, script lint or shot list, the voiceover lines file, or shot times set from the real voice. |
| `art-direction` | The Reel needs its look, a look board or a character or product sheet. |
| `shot-judge` | Takes or the final cut need judging, or a person needs to approve a shot or the final. |
| `reel-assemble` | The approved shots, voice, captions and music must become one video, or a file needs a delivery spec check. |

Animation adapters, picked by the library in use:

| Skill | Library |
|---|---|
| `gsap` | GSAP |
| `animejs` | Anime.js |
| `waapi` | Web Animations API |
| `css-animations` | CSS keyframes |
| `lottie` | Lottie and dotLottie |
| `three` | Three.js and WebGL |
| `typegpu` | TypeGPU and WebGPU |
| `tailwind` | Tailwind v4 browser runtime inside a composition |

Rules:
- Load `hyperframes` first, then one adapter. Do not load several adapters unless the composition mixes libraries.
- `tailwind` here is for compositions only. A normal project uses `tailwind-v4`.
- `gsap` here is the HyperFrames reference. For GSAP in product UI, use `animate` in [motion.md](motion.md).
- A product demo video usually needs faux UI first: `stageshow`, then `hyperframes`.
- A Reel script and shot list for the local chain is `video-script`. Story files for an HTML composition are `hyperframes`. A finished narrated video in the cloud is `higgsfield-faceless-video` in [media.md](media.md).
- Script lint is `video-script`. Prose tells are `stop-slop`. Review of stills, clips and the final cut is `shot-judge`.
- In a Reel project, `voiceover` and `captions` run in project mode after `video-script lines` and before `reel-assemble`.
