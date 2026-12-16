---
name: elsewhere-shorts
description: Make a 30 to 60 second vertical 3D explainer Short in the Mildly Elsewhere / Zack D Films style ("How a Hole in a Hill Becomes a House", "What If You Dug a Hole in Your Backyard?"), drawn fully in code with Three.js and rendered in headless Chrome on the user's own computer. Bright daylight cutaway cross-sections, a calm narrator, a big yellow and white title word and 3-word captions. Use when the user asks for this style or gives a "how X becomes Y", "what if you..." or "why does X do Y" idea. No AI video credits or accounts.
---

# Elsewhere Shorts

One curious idea becomes one 1080x1920, 30 fps Short. Every scene is Three.js code. Frames are drawn in headless Chrome (software GL, no GPU needed) and joined by ffmpeg. Made by Nico (@nicoovance), MIT.

The kit ships one scene, `cutaway`: a ground cross-section with a hole that is dug (`depth`) and can fill with water (`fill`), a house and a walking mannequin. A new story usually needs new scenes, which you write in `engine/scenes.js` next to `cutaway`.

## Setup (once)

Needs Node 18+, ffmpeg and Google Chrome (or Chromium).

```sh
npm install --prefix engine --no-audit --no-fund
```

Set `CHROME` to the browser binary when Chrome is not at `/Applications/Google Chrome.app` or `/usr/bin/google-chrome`. You can also pass `--chrome "<path>"` to `render.mjs`. Windows: `winget install OpenJS.NodeJS.LTS; winget install Gyan.FFmpeg; winget install Google.Chrome`.

## Make one video

1. **Pick the title.** Patterns from the channel's top Shorts:
   - "How a [Hole / Pipe / Pole] [in a Place] Becomes a [Thing]"
   - "He [did a strange thing] Before [a disaster] Could"
   - "What If You [dug / drilled / filled] [a hole] [somewhere]?"
   - "Why [everyday object] [does a weird thing]"

   `prompts/ideas.md` lists 30 ideas. Check every fact in 2 sources. Use only real engineering, farming, weather and history.
2. **Write the script and show it to the user.** 70 to 120 words. Sentence 1 repeats the title as a question or a surprise. Then 4 to 6 steps of the process, each one visible on screen. One number every 2 lines (depth, weight, minutes, gallons). Last line: the payoff, what it looks like when done.
3. **Write the shotlist.** Copy `projects/pool/shotlist.json` to `projects/<slug>/shotlist.json`. One shot per 1 to 2 sentences, 3 to 6 s each. Shot 1 has `title`: two big words, the second one yellow ("ON PURPOSE", "SHIP IN A HOLE").
4. **Add scenes.** For each step the picture needs, write a scene in `engine/scenes.js` with the helpers `mannequin()` for people, `SUN()` for daylight, `mat()` for materials and `bigTitle()` for the title. Keep it bright, clean, slightly stylized, with the camera always moving.
5. **Check stills.** Look at them before rendering the film.

   ```sh
   node engine/render.mjs projects/<slug>/shotlist.json --stills 0:1,1:3
   ```

   Each `shot:second` pair writes `projects/<slug>/out/still_<shot>_<sec>.jpg`.
6. **Voice.** Record a calm narration (any recording, wav or mp3) and set `"audio"` in the shotlist to its path. Then time every shot to it:

   ```sh
   node engine/fit_vo.mjs projects/<slug>/shotlist.json
   ```

   It finds the pauses and writes each shot's `dur`, `voStart` and `voEndPad`, so cuts and captions follow the voice. Without a voice file the film gets only a quiet room tone, and shot lengths are the `dur` you wrote.
7. **Render.**

   ```sh
   node engine/render.mjs projects/<slug>/shotlist.json --workers 3
   ```

   The video is `projects/<slug>/out/final.mp4`. Shots render in parallel, one mp4 each, then are joined with the voice and a room-tone bed. Use `--only 2,3` to redo some shots and `--nocap` to leave captions off.

The proof run (the `pool` example, 2 shots, 12 s, 360 frames) takes about 40 s on a 12-core Mac. Output always lands in `out/` beside the shotlist, so for a throwaway run copy the shotlist to a scratch folder first.

## Shot fields

`scene`, `dur` (seconds), `vo` (the spoken line, used for captions), `title` (two words, shot 1), `fadeIn`, `fadeOut`. Scene options: `depth`, `radius`, `fill`, `house`. Optional overlays: `tags` (paper tags: `text`, `at` [x,y,z], `dx`, `dy`, `rot`, `t`, `size`) and `counter` (`from`, `to`, `by`, `prefix`, `suffix`, `label`, `y`). `words` as `[["word", startSec], ...]` sets caption timing exactly.

## Style rules

- Daylight, blue sky, green lawn, brown soil layers in the cut.
- Captions: 3 words at a time, white with a thick black outline, lower middle.
- Title words: huge, white and yellow, only in the first 2 seconds.
- Never gore. Show disasters as weather and water, never injuries.

## Check before delivering

Open 3 or 4 stills at phone size: the title reads, nothing is cut by the frame, the cut face shows the layers. Play the mp4 once and check that captions follow the voice. Deliver `final.mp4` and the shotlist.

Fonts Special Elite and Archivo Black are SIL OFL. Three.js is MIT.
