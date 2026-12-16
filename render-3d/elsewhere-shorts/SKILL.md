---
name: elsewhere-shorts
description: Make Zack-D-Films / Mildly-Elsewhere style 3D explainer Shorts ("How a Hole in a Hill Becomes a House", "He Flooded His Own Basement Before the River Could") fully in code, rendered on the user's own computer. Use when the user asks for this style or gives a "how X becomes Y" / "what if you..." idea.
---

# Elsewhere Shorts

You turn one curious idea into a 30 to 60 second vertical Short in the style of Mildly Elsewhere and Zack D Films: bright daylight 3D, cutaway cross-sections, a calm narrator, a giant yellow-and-white title word in the first second. Every scene is three.js code, rendered with Chrome + ffmpeg on the user's computer. No AI video credits.

## 1. The idea (pick the title first)
Titles that work, from the channel's top Shorts (48M, 17M, 16M, 14M views):
- "How a [Hole / Pipe / Pole] [in a Place] Becomes a [Thing]"
- "He [did a strange thing] Before [a disaster] Could"
- "What If You [dug / drilled / filled] [a hole] [somewhere]?"
- "Why [everyday object] [does a weird thing]"
Check the facts in 2 sources. Only real engineering, farming, weather and history.

## 2. Script (show the user)
- 70 to 120 words. Sentence 1 repeats the title as a question or a surprise.
- Then 4 to 6 steps of the process, each one visible on screen.
- One number every 2 lines (depth, weight, minutes, gallons).
- Last line: the payoff, what it looks like when it's done.

## 3. Shotlist
Copy `projects/pool/shotlist.json`. One shot per 1-2 sentences, 3 to 6 s each.
- Shot 1 always has `title`: two big words, the second one yellow ("ON PURPOSE", "SHIP IN A HOLE").
- The example scene `cutaway` shows a ground cross-section with a hole that is dug (`depth`) and can fill (`fill`).
- For every new story, write the scenes it needs in `engine/scenes.js` next to `cutaway`, with the same helpers: `mannequin()` for people, `SUN()` for daylight, `mat()` for materials, `bigTitle()` for the title. Keep it bright, clean, slightly stylized, with the camera always moving.

## 4. Check, voice, render
- Stills: `node engine/render.mjs projects/<slug>/shotlist.json --stills 0:1,1:3`
- Voice: ElevenLabs (calm male narrator) or your phone, save `vo.mp3`, then `node engine/fit_vo.mjs projects/<slug>/shotlist.json`
- Render: `node engine/render.mjs projects/<slug>/shotlist.json` → `projects/<slug>/out/final.mp4`

## Style rules
- Daylight, blue sky, green lawn, brown soil layers in the cut.
- Captions: 3 words at a time, white with a thick black outline, lower middle.
- Title words: huge, white + yellow, only in the first 2 seconds.
- Never gore. Disasters are shown as weather and water, never injuries.
