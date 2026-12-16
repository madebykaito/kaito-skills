# Render kit manifest

Every render kit (a skill in `render-3d`, `render-2d` or `render-cloud`) has a `render.json` beside its `SKILL.md`. `render-flow` and `format-pick` read only this file, so a kit needs no change to either. `node tools/render-kits.mjs sync` checks every manifest and writes each bundle's `bundle.json` from it.

All commands run from the kit folder. Paths are relative to it.

| Field | Holds |
|---|---|
| `version` | `1` |
| `use` | The routing line: what the user wants, one line, 60 characters at most, unique across the repo. |
| `engine` | `blender`, `three`, `canvas`, `python`, `cloud` (needs a paid model account) or `prompt` (a guide with no renderer of its own). |
| `needs` | Programs the kit runs, such as `blender`, `node`, `python3`, `ffmpeg`, `playwright`. |
| `accounts` | Paid accounts or API keys it needs. Empty for an engine kit, never empty for `cloud`. |
| `setup` | The one-time install command, or `null`. |
| `story` | The file the agent writes for one video, and the template or example to copy it from. |
| `story_dir` | Optional. `true` when `{story}` is the folder that holds the story files, not one file. |
| `render` | The command that makes the video. It reads `{story}` and leaves one mp4 under `{out}`. Copy the video there when the kit writes it elsewhere. |
| `draft` | The same command in its fastest low-resolution form, or `null` when the kit has none. |
| `proof` | `{"cmd": ..., "out": ...}`: renders the shipped example in draft form and names the mp4 it writes. `null` only for `cloud` and `prompt`. |
| `voice` | `none` (silent picture), `builtin` (the kit times scenes to its own TTS) or `external` (it takes a finished voice file). |
| `voice_in` | How to hand the kit `voice/voice.wav` and `voice/words.json` from `voiceover`, or `null`. |
| `aspect` | Such as `9:16`. |
| `fits` | What the format suits, as short tags: `explainer`, `story`, `ad`, `loop`, `history`, `science`, `comedy`, `product-demo` and the like. |
| `look` | The visual style in one line. |

Rules:

- The kit's upstream code is not edited to fit the flow. `render-flow` swaps voice, music and captions at its finish stage. Fix upstream code only when it does not run, and note the fix in `AUTHORS.md`.
- `proof.out` is written under the folder named by the `KIT_OUT` environment variable when the kit lets the output path be set. Rendered files are never committed.
- A kit that needs a paid account is `cloud`, lives in `render-cloud`, and is never run by `render-flow`.
