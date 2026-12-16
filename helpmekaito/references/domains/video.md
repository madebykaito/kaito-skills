# Video (HyperFrames) and voice

Write HTML, render video. These are for HyperFrames compositions, not product UI. A Reel made on this Mac (script, look, stills, clips, judging, assembly) is in [media.md](media.md) and the Local Reel recipe.

| Cluster | Default | By name |
|---|---|---|
| Composition | `hyperframes` (any composition: scenes, captions, voiceover, transitions) | `website-to-hyperframes` (a URL into a video), `remotion-to-hyperframes` (only when asked to port Remotion) |
| Tooling | `hyperframes-cli` (init, check, preview, render, doctor) | `hyperframes-media` (source media, TTS, transcripts, background removal), `hyperframes-registry` (`hyperframes add` blocks), `contribute-catalog` (only to contribute a block upstream) |

Drawn by a rendering engine, no video model:

| Skill | Use when |
|---|---|
| `render-flow` | A video made in stages on an engine kit: script, storyboard, build, render, judge, finish. |
| [render-2d](../bundles/render-2d.md), [render-3d](../bundles/render-3d.md) | One named look. 2D: canvas explainers, maps, loops, riddles. 3D: Blender and Three.js stickman, what-if, history, story. |
| [render-cloud](../bundles/render-cloud.md) | A kit that needs a paid model account. Say so. |

Voice and captions, local first:

| Skill | Use when |
|---|---|
| `voiceover` | A script must be spoken: rewrite for the ear, TTS per line, `voice.wav` at -16 LUFS with word timings. In a Reel project it reads `lines.json` from `video-script`. |
| `captions` | Caption PNGs that shape Bengali and other Indic scripts from word times, or a whisper.cpp transcript of existing video. |

Animation adapters, one per library in the composition:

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
- Load `hyperframes` first, then one adapter, more only when libraries mix.
- `tailwind` here is for compositions; a project uses `tailwind-v4`. GSAP in product UI is `animate` ([motion.md](motion.md)).
- A product demo video usually needs faux UI first: `stageshow`, then `hyperframes`.
- In a Reel project, `voiceover` and `captions` run after `video-script lines` and before `reel-assemble`.
- Which kit fits a post: `format-pick` ([go-to-market.md](go-to-market.md)).
