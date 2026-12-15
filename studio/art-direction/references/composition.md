# Composition, realism and premium rules

Two kinds of rule live here. **Research** rules come from studies and platform findings on AI-made ads: viewers and platforms punish content that looks generated, and disclosure is expected. **Craft** rules are established design practice. They are good defaults; the owner confirms them per brand.

## Composition (for the shot list)

| Rule | Kind |
|---|---|
| One focal point per frame. | Craft |
| Subject off dead centre (`left_third`, `right_third`) unless symmetry is the look. | Craft |
| Reserve a clean zone for text in each shot (`text_zone`), inside the safe zone. | Craft |
| Gaze and motion lead toward the message or the text zone, not out of frame. | Craft |
| Type and logos are never generated. They are overlaid in the edit. Image models misspell and warp marks. | Research |
| The real product is composited from an approved packshot with matched light direction and a cast shadow. A generated pack is not the product. | Research |

## Realism (for still prompts)

| Rule | Kind |
|---|---|
| No perfection words: flawless, perfect, stunning, magazine quality, creamy bokeh, masterpiece, 8k. They pull toward the glossy generated look. | Research |
| Give the expression a reason ("smiles at a message from her sister"), not "smiling". | Research |
| An action, not a pose ("pours the second cup"), not "posing with tea". | Research |
| Mundane clutter: a charger cable, a folded receipt, a chipped mug. Real rooms are not empty. | Research |
| A named real place from `local_truth`, not a generic room. | Research |
| Directional light with a cast shadow, from `look.light`. Flat even light reads as generated. | Research |
| Skin texture: pores, fine lines, uneven tone. Never smooth or airbrushed. | Research |
| Real anchors (packshot, footage, a real person, a real voice) carry the piece; generated shots support them. | Research |
| Set `ai_label` when a realistic generated person, place or event is shown. | Research |

## Premium (for the whole look)

| Rule | Kind |
|---|---|
| Fewer elements and more empty space in each frame. | Craft |
| One accent colour, used only on the thing to act on. | Craft |
| Named real materials: brushed steel, unglazed clay, linen, teak, not "luxury textures". | Craft |
| Hard cuts over effect transitions. | Craft |
| The same look across a series: palette, light, type and grade do not change between posts. | Craft |

## Where to read more

- Defaults that make a film look generated, banned by name: [spec.md](../../hyperframes/references/spec.md) ("BANNED by default") and [story.md](../../hyperframes/references/story.md) ("Tells of a generated film").
- Generative tools and their limits: [generative-tools.md](../../../growth/ad-creative/references/generative-tools.md).
- Safe zones on vertical video: [short-form-video-specs.md](../../../growth/ad-creative/references/short-form-video-specs.md).
