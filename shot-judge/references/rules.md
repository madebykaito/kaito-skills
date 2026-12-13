# The judge rules in plain words

Rubric version 1. The source of truth is `rubric.json` next to this page. Each rule has an id that never changes, a type, a severity and a weight.

- **Type.** `mechanical` is measured with ffmpeg, ffprobe or OCR. `vision` is a yes or no question to the local vision model. `identity` is a face distance against the character sheet. `human` is for the person at the gate.
- **Severity.** A failed `critical` rule blocks the take whatever the score. `major` and `minor` only lower the score.
- **Evidence.** Why the rule exists: a published study, a platform policy, repeated practice by editors, or plain craft.

## Stills (IMG)

| Id | Rule | Type | Severity |
|---|---|---|---|
| IMG-1 | No generated text in the still. Text is added in the edit. On a product shot, words the OCR also reads on the product sheet are the real label and pass. | mechanical (OCR) | critical |
| IMG-2 | No colour cast the look did not ask for. Neutral areas stay neutral. A warm look allows a warmer ratio. | mechanical | major |
| IMG-3 | Mean saturation under `look.json` `saturation_max`. | mechanical | major |
| IMG-4 | The palette's dominant and accent colours appear. | mechanical | minor |
| IMG-5 | Not a black or blank frame. | mechanical | critical |
| IMG-6 | Size matches `shots.json` (1080x1920). A draft take at the model's generation size passes when its aspect matches; a finished `final-<k>.png` must be exact. | mechanical | critical |
| IMG-7 | No letterbox or pillarbox bars. | mechanical | minor |
| IMG-8 | The subject sits where the plan says. | vision | minor |
| IMG-9 | The text zone is clean. | vision | major |
| IMG-10 | One focal point. | vision | minor |
| IMG-11 | Hands look natural, five fingers. | vision | critical |
| IMG-12 | Eyes and teeth look natural. | vision | major |
| IMG-13 | Skin has texture, not wax. | vision | major |
| IMG-14 | One light direction; shadows agree. | vision | major |
| IMG-15 | No garbled writing or invented logos. | vision | critical |
| IMG-16 | The scene matches the planned first frame. | vision | major |
| IMG-17 | The background has believable clutter, not a showroom. | vision | minor |
| IMG-18 | Not a staged stock pose. | vision | minor |
| IMG-19 | No warped objects, repeating textures or impossible reflections. | vision | major |
| IMG-20 | The product matches the packshot (when a product sheet exists). | vision | critical |
| IMG-21 | The face matches the character sheet. | identity | critical |
| IMG-22 | No generated customer, reviewer or testimonial person. Read from the shot plan. | mechanical | critical |

## Clips (VID)

| Id | Rule | Type | Severity |
|---|---|---|---|
| VID-1 | The clip moves. A mean inter-frame difference under 1.2 (0 to 255) means the model made a still. | mechanical | critical |
| VID-2 | No flicker: no luma jumps that reverse within two frames. | mechanical | major |
| VID-3 | No drift in exposure or colour from the first frame to the last. | mechanical | major |
| VID-4 | No black frames. | mechanical | critical |
| VID-5 | No frozen stretch of half a second or more. | mechanical | major |
| VID-6 | Long enough for the planned shot (the trimmed window counts). | mechanical | major |
| VID-7 | Frame rate matches the project. | mechanical | major |
| VID-8 | Audio present when the shot keeps clip audio. | mechanical | minor |
| VID-9 | Aspect matches the project within 2%. A take at the backend's working size (H3 makes 480x864) passes; upscale or the edit scales it. | mechanical | critical |
| VID-10 | Hands and objects keep their shape across frames. | vision | critical |
| VID-11 | Camera motion looks operated, not a floating glide. | vision | major |
| VID-12 | Lip movement fits speech (when `visual.speaks` is true; without the key, guessed from the shot's words). | vision | major |
| VID-13 | The background stays stable. | vision | major |
| VID-14 | Identity, wardrobe and background hold from first frame to last. | vision | major |
| VID-15 | The face matches the character sheet. | identity | critical |

## Final cut (EDT, AUD)

| Id | Rule | Type | Severity |
|---|---|---|---|
| EDT-1 | Shot lengths vary. Equal lengths read as a template. | mechanical | major |
| EDT-2 | No black gaps. | mechanical | critical |
| EDT-3 | The first frame is not frozen. | mechanical | major |
| EDT-4 | 1080x1920. | mechanical | critical |
| EDT-5 | Frame rate as planned. | mechanical | major |
| EDT-6 | Captions present when `captions/captions.json` exists. | mechanical | major |
| EDT-7 | `ai_label` is true when any generated realistic shot exists. Shots with `visual.stylised: true` do not count. | mechanical | critical |
| EDT-8 | At least one real anchor shot when the brief lists packshot, footage or person. | mechanical | major |
| EDT-9 | No blocked shot in the cut. | mechanical | major |
| EDT-10 | Not a near copy of an earlier piece in the series (`--against`). | mechanical | minor |
| EDT-11 | Duration matches the plan. | mechanical | major |
| EDT-12 | B-roll fits the line; captions are not a stock preset. | human | minor |
| AUD-1 | Integrated loudness within 1 LU of -14 LUFS. | mechanical | major |
| AUD-2 | True peak under -1 dBTP. | mechanical | major |
| AUD-3 | The voice has breaths and varied cadence. | human | minor |
| AUD-4 | No model-invented music under the voice. | human | minor |

Script rules (`SCR-n`) belong to `video-script` and its lint.

## Tells the rules are built from

- Visual: morphing hands, backgrounds that change between cuts, flat lighting, an over-saturated video-game grade, camera motion that is too smooth, lip sync misses, broken reflections, gibberish text in the scene, repeating textures, waxy skin, a yellow or warm cast nobody asked for, dead-centre staged composition.
- Audio: flat TTS cadence, no breaths, music the model invented.
- Edit: every shot the same length, generic b-roll that does not match the line, preset captions.

Not every tell can be measured. The ones marked `human` are for the person at the gate.
