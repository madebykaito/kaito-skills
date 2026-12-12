# Motion prompts

In image to video the approved still already fixes the subject, the scene and the style. The prompt adds what the still cannot hold: how the subject moves, one camera move, and how fast and how hard it all moves.

## What the builder writes

From one shot in `shots.json`:

1. `visual.motion`, without its `subject:` prefix, as the first sentence. `subject: none` becomes "only small natural ambient motion".
2. `visual.camera`, in model wording.
3. Speed and energy, from `--speed` and `--energy`. The speed words always say "real-time speed, not slow motion", because H3 drifts into slow motion when the prompt does not state speed.

It never repeats `visual.first_frame`, `visual.description` or the look, and never adds text.

| Camera in the contract | Wording |
|---|---|
| `locked` | static locked-off camera, no camera movement |
| `handheld` | handheld camera with a light natural sway |
| `push_in` | the camera (slowly, steadily, briskly, quickly) pushes in toward the subject |
| `pull_out` | the camera ... pulls back away from the subject |
| `pan_left`, `pan_right` | the camera ... pans left / right |
| `tilt_up`, `tilt_down` | the camera ... tilts up / down |
| `orbit` | the camera ... orbits around the subject |

Parallax and Ken Burns shots need no prompt. Their move comes from the same camera field: `push_in`, `pull_out`, pans and tilts map one to one; `locked`, `handheld` and `orbit` become a gentle drift.

## The lint

`prompt --check TEXT --shot s01` and `takes --prompt TEXT` refuse a prompt (exit 3) that:

- asks for on-screen text: words such as text, caption, title, subtitle, logo, "a sign that says", quoted words, or the shot's own `on_screen_text`. Negations such as "no text" pass.
- names more than one camera move (static, handheld, push, pull, pan, tilt, orbit, track or crane).
- re-describes the scene: more words from `visual.first_frame` and `visual.description` than from `visual.motion`, and more than three.

Text is never generated. Captions and titles go on in the edit.

## Writing motion yourself

- One subject action, said plainly: "she lifts the tea bag out and drops it on a saucer".
- Speed and energy in words: brisk, unhurried, sudden, gentle. Not "cinematic".
- One camera move. A locked camera is a choice, and often the right one for a Reel.
- No scene, light, lens or style words: the still has them.

## Shots and takes

- Generate about 5 s and keep the best 1.5 to 3 s window. The first frames settle; `trim --auto` skips 0.5 s.
- Make 2 to 3 takes and let `shot-judge` keep the best.
- Vary shot lengths across the Reel.
- First and last frame: make the last still slightly different from the first (a small change of pose or framing); identical anchors make colour drift. Do not chain shots by last frame in a short Reel; cut between independent shots that start from stills of the same character sheet.
