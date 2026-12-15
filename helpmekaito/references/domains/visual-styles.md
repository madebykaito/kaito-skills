# Visual styles and effects

Each skill here is one look or one effect. Route only when the user names the look or the effect. Do not add an effect nobody asked for.

| Skill | Use when |
|---|---|
| `visual-style-presets` | The user wants a complete style direction (dark glass, warm paper, editorial grid and so on) or has no direction yet. Start here when unsure. |
| [effects](../bundles/effects.md) | The user names one effect or look: shadows, borders, corners, guide lines, framed grids, blur, glass, skeuomorphic, mesh gradient, beam glow, AI orbs, hover and word reveals, laser or shader backgrounds. Open the index and pick one. Page types are in [pages.md](pages.md). |
| `minimal-zine-poster` | A theme or sentence becomes a minimal zine-style poster image. Needs `GEMINI_API_KEY`. Without it the user gets a prompt, not an image. |
| `banner-design` | A banner: social cover, ad, website hero or print, with several art directions. |
| `canvas-design` | A poster, art piece or other single static design as PNG or PDF, made in code from a written design philosophy. Has its own fonts in `canvas-fonts/`. |
| `algorithmic-art` | Generative art in p5.js: flow fields, particle systems, seeded randomness, an interactive viewer with parameter controls. |
| `theme-factory` | Applying a color and font theme to a finished artifact (slides, a doc, a report, a page): one of ten presets or a new one. |

Overlap rules:
- A poster from one sentence as a generated image is `minimal-zine-poster`. A poster drawn in code with full control is `canvas-design`. A banner with set sizes for ads or social is `banner-design`.
- `algorithmic-art` is art made in a browser sketch. A shader or 3D scene for a product page is `three`, `typegpu` or a shader effect from the effects index.
- `theme-factory` gives a palette and font pair to an existing artifact. A whole UI style direction for a site or app is `visual-style-presets`.
- A banner laid out with type and art direction is `banner-design`. A product photo used as a banner is `higgsfield-product-photoshoot`. A YouTube thumbnail is `higgsfield-youtube-thumbnail`.

For product shots, thumbnails and other generated media see [media.md](media.md).
