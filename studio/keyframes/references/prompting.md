# Prompting the still models

The `prompt` command writes these orders for you. Read this when you write a shot's `first_frame`, a look's `style_text`, or a prompt for `still`, `same-face` or `edit` by hand.

## For every model

- Describe one picture at rest: who or what, doing what, where, in what light, through what camera.
- Give the subject a task, not a pose. "She lifts the tea bag out to check the colour" beats "a woman smiling at the camera". If the face shows a feeling, give it a reason.
- Name the light by direction and quality: "hard side light from the left with a cast shadow on the wall". Soft, even, frontal light is part of the AI look.
- Ask for skin as skin: visible pores, faint freckles, fine peach fuzz. Never ask for smooth, glowing or porcelain skin.
- Put ordinary clutter in the scene: a steel tiffin, a charger cable, a creased receipt. Over-tidy rooms read as generated.
- One specific camera line: a lens and a film stock or a camera body. "35mm lens, Kodak Portra 400, natural grain." Not "cinematic, 8k".
- Leave text out of the picture. On-screen text is added in the edit. Ask for a plain area where the text will sit (`text_zone`).
- Skip perfection words: flawless, perfect, stunning, gorgeous, magazine quality, creamy bokeh, masterpiece, best quality, hyperrealistic, 8k. They pull towards the AI look. The script strips them.
- Write a new prompt per model. A prompt tuned for one model gives a worse picture on another.

## FLUX 3 Image Klein (`hero`, `same-face`, `product`, `edit`)

Order: framing, then subject and action, then background, then light direction and quality, then one style line. 40 to 140 words.

```
Medium shot in a vertical 9:16 frame, the subject on the left third, the top third left as plain wall.
A woman in a grey cardigan lifts a tea bag out of a white cup at her office desk at night.
Natural, unretouched skin with visible pores and fine peach fuzz.
Behind her a dim open-plan office, a steel tiffin and a tangle of charger cables on the desk.
Hard light from a desk lamp on the left, a sharp shadow of the cup on the desk.
Shot on a 35mm lens, Kodak Portra 400, natural grain; muted greens and warm paper tones.
Image 1 is the same person: keep the face, hair, skin tone and build.
```

- Write the full scene. A short instruction like "make it blue" reframes the whole shot.
- With references, describe the result you want, then say what each image is for: "Image 1 is the woman's face and hair. Image 2 is the pack: keep its label and colours." Up to 10 references.
- Earlier words weigh more. Put the subject before the style.
- No negative prompt; the CLI refuses one.
- Layout boxes are possible: append a JSON list of elements with `bbox` `[top, left, bottom, right]` on a 0 to 1000 grid. See the mflux FLUX 3 README.

## FLUX.2 klein (`same-face` command default)

Subject and action, then style, then context. 30 to 80 words. Early words weigh more. One specific camera or film stock. No negative prompt. Give each reference image a role.

## Z-Image Turbo (`people`)

Long and descriptive, 60 to 250 words: framing, the person and what they are doing, skin, place, clutter, light, camera, style. It renders people with the most realism. Guidance is fixed at 0 and negative prompts do nothing. It takes no reference image, so it cannot hold a face from a sheet; use a LoRA for that.

## Qwen-Image-2.1 (`layout`)

Long and detailed, 60 to 250 words, with the layout spelled out: where the subject sits, which area stays empty and how big it is. Strong at text and layout. Use its own aspect sizes (928x1664 for 9:16). Negative prompts work only with guidance above 1, which this table does not use.

## Krea 2 Turbo (`editorial`)

Short, 20 to 70 words: subject and action, place, light, a style note, palette and composition. Editorial and ad looks. Negative prompts do nothing at the default guidance 1.0.

## Takes and picking

Make several seeds at the draft size and keep the best. Keeping 5 to 25% is normal. Judge on the contact sheet first, then at full size: hands, teeth, eyes, text-like marks, the text zone, and whether the face matches the sheet. Do not pick by an aesthetic score; those scorers reward the AI look.
