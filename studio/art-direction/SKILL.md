---
name: art-direction
description: "Set the look of a local Reel before any image is made: market codes and one deliberate break, local truth, palette in roles, one type family in two sizes, one camera line, one light, grade, caption style, safe zone, style text and banned words, written to look.json. Checks the look, prints each shot's art-direction block for still prompts, renders a look board with headless Chrome and registers character and product sheets from reference images. Use when a Reel, ad or series needs a consistent look, a mood board, a character or packshot sheet, or realism rules for generated stills."
pillars: [entities]
---

# art-direction

Sets `look.json` and the sheets in `sheets/` for a Reel project. The agent writes the look; `scripts/art_direction.py` (Python 3 standard library) checks it and builds the board. The file shapes are in [the contract](../video-script/references/contract.md).

Run it as `python3 <store>/art-direction/scripts/art_direction.py <command> --project <dir>`.

| Command | What it does |
|---|---|
| `validate` | Checks `look.json`: hex colours, two type sizes only, grain 0 to 1, `style_text` at most 900 characters, safe zone inside the 1080x1920 canvas, banned words not in `style_text`. Warns when the accent on the dominant colour is under 3:1 and when `caption.y` sits above `safe_zone.bottom`. Exit 1 on errors. |
| `prompts [--shot s01]` | Prints per shot the block a still prompt carries: camera line, light, style text, subject position, text zone. `keyframes` and the agent share this one source. |
| `board` | Renders `sheets/look-board.png` (palette swatches in their roles, type sample at both sizes, the look's facts and every image in `sheets/`). A later board becomes `look-board-2.png`. |
| `sheet --id c1 --images a.png b.png ... --traits "..." [--kind character\|product] [--roles front side ...]` | Registers reference images: copies them into `sheets/`, the first as `sheets/<id>.png`, and writes `sheets/<id>.json` with roles, SHA-256 hashes and the visible traits. Refuses an id that already exists (exit 3); pick a new id. |

`board` finds Chrome the same way `captions` does: `CHROME`, then the usual app paths, then `PATH`. Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 4 Chrome not found.

## Filling look.json

Read `brief.json` and `research.json` first. Then fill, in order:

1. **Market.** `category_codes`: what every brand in the category shows, collected in research (green hills, steam close-ups). `deliberate_break`: one code you break on purpose, and say why in your reply. `position`: tier (budget, mid, premium) and the promise in one line. `local_truth`: real places, objects and clothes of the target market. "A Kolkata office desk with a steel tiffin" is a place; "a modern kitchen" is not.
2. **Audience** (optional object `audience` with `who`, `feel`, `do`): who they are, what they should feel, what they should do.
3. **Palette in roles.** `dominant` covers about 60% of the frame, `secondary` about 30%, `accent` about 10%. Keep the accent for the thing to act on (the pack, the CTA). Check colour meaning against the category in research, not a generic colour chart. Skin tones stay natural; never grade them toward the palette.
4. **Type.** One `family`, two sizes only: `heading_px` and `support_px`. Pick a family that has the script of the language (Hind Siliguri or Noto Sans Bengali for Bengali).
5. **Camera.** `line` names one specific camera, lens or film stock ("35mm lens, Kodak Portra 400, natural grain").
6. **Light.** One `direction` and one `quality` ("soft window light with a cast shadow").
7. **Grade.** One LUT or `null`, `grain` 0 to 1, an optional reference still.
8. **Caption.** In the brand typeface, at most 42 characters a line and 2 lines, `y` below `safe_zone.bottom`.
9. **Safe zone.** `top` and `bottom` are y coordinates on 1080x1920. Faces and on-screen text sit between them; captions sit below `bottom` at `caption.y`. `side` is the side margin. The Reels, TikTok and Shorts clear band is 288 to 1248 px down ([vertical.md](../hyperframes/references/types/vertical.md), [short-form-video-specs.md](../../growth/ad-creative/references/short-form-video-specs.md)).
10. **`style_text`.** The text appended to still prompts, at most 900 characters. Concrete: light, materials, palette words, real clutter.
11. **`banned`.** Words the stills and script must avoid. Start with the perfection words below. `video-script lint` also checks the script against this list.

Run `validate`, then `board`, and show the board to the user before any still is made.

## Rules

Composition, realism and premium rules are in [references/composition.md](references/composition.md). In short:

- One focal point per frame. Subject off dead centre unless symmetry is the look. A clean zone for text in every shot. Gaze and motion lead to the message.
- Type and logos are never generated. The real product is composited from an approved packshot, with light and shadow matched.
- No perfection words in prompts. Give the expression a reason, an action instead of a pose, mundane clutter, a named real place, directional light with a cast shadow, skin texture.
- Premium is fewer elements, more space, one accent, named real materials, hard cuts and the same look across the series.

The file marks which rules come from research on AI-made ads and which are design craft the owner should confirm per brand.

## Sheets

- A character sheet needs real reference photos of a person who agreed to it, or one approved generated portrait reused for every shot. Write `--traits` as what a camera sees: hair, clothes, build, age range. The shot list names characters by these traits.
- A product sheet holds the approved packshot. Shots point at it in `visual.product`; the edit composites it.
- `keyframes same-face` takes `sheets/<id>.png` and the other images as references.
