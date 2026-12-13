# Visual styles and effects

Each skill here is one look or one effect. Route only when the user names the look or the effect. Do not add an effect nobody asked for.

Whole-direction skills:

| Skill | Use when |
|---|---|
| `visual-style-presets` | The user wants a complete style direction (dark glass, warm paper, editorial grid and so on) or has no direction yet. Start here when unsure. |
| `mesh-gradient-dark-blue-clean` | A dark navy, mesh-gradient design system across the whole page. |
| `glass-dark-ui` | Dark glassmorphism with readable contrast. |
| `skeuomorphic-ui` | Tactile, pressed, embossed surfaces. |

Single treatments:

| Skill | Effect |
|---|---|
| `beautiful-shadows` | Layered neutral elevation shadows in Tailwind. |
| `css-border-gradient` | Subtle gradient borders. |
| `corner-diagonals` | Chamfered, clipped corners. |
| `container-lines` | Vertical container guide lines with corner squares. |
| `framed-grid-layout` | Framed grid with visible boundary lines and corner brackets. |
| `progressive-blur` | Layered edge blur. |
| `liquid-metal-border` | Animated metallic WebGL borders (`metal-fx`). |
| `beam-glow-states` | Border-beam loading, active and focus states. |
| `thinking-orbs` | AI working and status orbs in place of a spinner. |
| `reveal-hover-effect` | Cursor-following reveal of a second image. |
| `staggered-word-reveal` | Word-by-word text reveal on scroll. |
| `webgl-laser` | Full-screen laser beam background. Laser only. |
| `shaders-cursor-ripples` | Cursor ripple distortion over an image. Needs a paid package: say so before using it. |

Image generation:

| Skill | Use when |
|---|---|
| `minimal-zine-poster` | A theme or sentence becomes a minimal zine-style poster image. Needs `GEMINI_API_KEY`. Without it the user gets a prompt, not an image. |
| `banner-design` | A banner: social cover, ad, website hero or print, with several art directions. |

## Static art, generative art and themes

| Skill | Use when |
|---|---|
| `canvas-design` | A poster, art piece or other single static design as PNG or PDF, made in code from a written design philosophy. Has its own fonts in `canvas-fonts/`. |
| `algorithmic-art` | Generative art in p5.js: flow fields, particle systems, seeded randomness, an interactive viewer with parameter controls. |
| `theme-factory` | Applying a color and font theme to a finished artifact (slides, a doc, a report, a page): one of ten presets or a new one. |

Overlap rules:
- A poster from one sentence as a generated image is `minimal-zine-poster`. A poster drawn in code with full control is `canvas-design`. A banner with set sizes for ads or social is `banner-design`.
- `algorithmic-art` is art made in a browser sketch. A shader or 3D scene for a product page is `three`, `typegpu` or `webgl-laser`.
- `theme-factory` gives a palette and font pair to an existing artifact. A whole UI style direction for a site or app is `visual-style-presets`.

For product shots, thumbnails and other generated media see [media.md](media.md).

Overlap rules:
- `container-lines` adds guides to an existing layout. `framed-grid-layout` is the whole layout.
- `css-border-gradient` is static and quiet. `liquid-metal-border` and `beam-glow-states` move.
- A banner laid out with type and art direction is `banner-design`. A product photo used as a banner is `higgsfield-product-photoshoot`. A YouTube thumbnail is `higgsfield-youtube-thumbnail`.
- A spotlight that reveals an image is `reveal-hover-effect`. A water-like distortion is `shaders-cursor-ripples`.
