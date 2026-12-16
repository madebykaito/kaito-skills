---
name: render-flow
description: Make a video in stages with local rendering engines only. Choose a Blender, Three.js, canvas or Python kit, time the storyboard to spoken lines, build and judge the scenes, then finish with voice, music and captions. Use for a Reel, ad or explainer without a video model.
pillars: [entities]
---

# Render flow

Engines only. No video model. Cloud kits, paid accounts and prompt guides are refused. Use a trusted local [kit manifest](references/manifest.md). Run the following commands from this skill folder. Keep one [Reel project](../video-script/references/contract.md) throughout.

1. **Script.** Use `video-script` for the brief, research, hooks, script and shot list. Keep its approval gates. Run `validate`, `lint` and `lines`. Check that the kit can deliver the required aspect and length before locking the script.
2. **Voice.** Use local `voiceover --project DIR`. Run `video-script retime` and `lint` again. Plan scenes against the measured clip bounds in `voice/parts.json`.
3. **Storyboard.** Pick a kit, then write `storyboard.json`. Cover each id from `lines.json` exactly once. Give each scene a unique id. Use an empty list for a silent beat and an empty string for no visible text. The total must match the measured voice within 100 ms.

```sh
python3 scripts/render_flow.py list --fits ad --engine python --json
python3 scripts/render_flow.py pick --kit motion-design-studio --project DIR
python3 scripts/render_flow.py storyboard check --project DIR
```

```json
{"scenes":[
  {"id":"s01","line_ids":["l01"],"duration_ms":2100,"visual":"A green gift card turns face up.","on_screen_text":"Tea for two?"},
  {"id":"s02","line_ids":["l02","l03"],"duration_ms":7900,"visual":"A tap sends the card. A receipt prints.","on_screen_text":"Sent!"}
]}
```

4. **Build scenes.** Read the chosen kit's `SKILL.md`. Check the setup printed by `pick`. A ready manifest describes a renderer whose dependencies may still need installing. Copy the template to the printed `story` path under `scene/`. Keep companion files there. Follow `voice_in` for external narration. For built-in speech, match the kit's spoken lines and timings before captioning.
5. **Render and judge.** Run the draft, then the printed `shot-judge clip` command on the one-shot project in `DIR/render`. Inspect the contact sheet and skipped checks. Fix the scene and repeat as needed. Render at full quality and judge that take too. Each render gets a new number. A kit with no draft command uses its full command.

```sh
python3 scripts/render_flow.py render --draft --project DIR
python3 ../shot-judge/scripts/shot_judge.py clip --project DIR/render --shot s01 --take 1
python3 scripts/render_flow.py render --project DIR
python3 ../shot-judge/scripts/shot_judge.py clip --project DIR/render --shot s01 --take 2
```

6. **Finish and review.** Use `music` to fit the chosen bed and `captions render --project DIR` for timed PNGs. Run `finish` on the latest full take. It uses `reel-assemble` in review mode with the whole picture as one clip. It discards kit audio except for `builtin`, which replaces the external voice. The bed ducks under narration. The original shot list stays intact. Review `out/final.mp4`, `out/contact.png` and every failed or skipped check with the person. Record only their actual verdict with `shot-judge gate`. A rendered file carries no approval.

```sh
python3 scripts/render_flow.py finish --project DIR
python3 ../shot-judge/scripts/shot_judge.py final --project DIR
```

Run `python3 scripts/render_flow.py status --project DIR` to resume. `list` accepts either filter, both or neither. It skips incomplete manifests with a reason on stderr. Set `RENDER_KITS_ROOT` to the parent of the render bundles for fixtures. `FFPROBE_BIN` and `FFMPEG_BIN` override the media tools.

Exits are 0 for success, 1 for bad data or a failed run, 2 for usage, 3 for refusal, 4 for a missing tool and 5 for a blocked take.
