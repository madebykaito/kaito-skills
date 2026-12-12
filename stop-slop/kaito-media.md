# Spoken scripts and media

Kaito addition, not part of the upstream stop-slop skill.

The rules in `SKILL.md` are for text that is read. Spoken scripts and generated media have their own tells.

## Spoken scripts

- Run the `video-script` lint on a Reel script. It checks the script rules (`SCR-n`): hook, line length for the speech rate, claims with sources, banned phrases.
- The prose rules still apply to the words, with two changes. Say it the way a person says it out loud: short clauses, the main word last. Read every line aloud before you keep it.
- Write numbers and acronyms the way they are said in `vo.provider_text`, and keep the shown form in `vo.text`.

## Images and video

Use `shot-judge`: `still` after keyframes, `clip` after local-video, `final` after reel-assemble, then a person decides with `gate`.

Tells to look for:

- Visual: morphing hands, backgrounds that change between cuts, flat lighting, an over-saturated video-game grade, camera motion that is too smooth, lip sync misses, broken reflections, gibberish text in the scene, repeating textures, waxy skin, a yellow or warm cast nobody asked for, dead-centre staged composition.
- Audio: flat TTS cadence, no breaths, music the model invented.
- Edit: every shot the same length, generic b-roll that does not match the line, preset captions.

Two hard rules: never a generated customer, reviewer or testimonial person, and set `ai_label` when any realistic generated shot is in the piece.
