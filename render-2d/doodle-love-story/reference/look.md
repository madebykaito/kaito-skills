# The look, and how to plan shots so it holds

The renderer already draws the fixed parts. This page says what they are, so a story never fights them.

## The frame (fixed)

- 1080x1920, black. The picture is a wide strip from y = 590 to y = 1330 (1080 x 740, about 3:2).
- **Series card**, top left on the black, the whole video: `<number>. <Word1><Word2>` in a hand-lettered marker
  face (Patrick Hand), 58 px, starting at x = 118, baseline y = 560. Number and first word white, second word in one
  colour per episode (`series.color2`: pink `#f3a6b8`, yellow `#f6dc4a`, mint `#a8e6da`). It never moves. Make up your
  own two words for your series ("Coffee" + "Break", "Desk" + "Notes", "Lift" + "Talk").
- **Handle**, bottom right on the black: your handle, slanted marker face, 40 px, right edge x = 962, baseline 1390.
  No platform logos.
- **Speech bubbles** are the only thing allowed over the strip's top edge into the black. They keep off the card.

## Characters (built in, drawn in code)

| type | who | how they look | faces |
|---|---|---|---|
| `lead` | the shy one | plain white doodle person, round head, two eye dashes, no mouth, hair tuft, blue tie, teal lanyard | normal, glance, look_up, wide, happy, shut, heart, dizzy, sleepy, sad |
| `crush` | the deadpan one | chibi: big head, lavender bob with a star clip, solid black half-lidded eyes, mustard cardigan, lanyard | stare, side, soft, wide, shut, sleepy, sad, heart |
| `rival` | the pushy one | one flat colour (coral), black pompadour, smug half-lids, toothy grin | smug, grin, shock, dizzy, sad, normal |
| `extra` | coworkers | one flat colour (blue by default), eye dashes | normal, glance, wide, happy, heart, dizzy, shut, sad |

Add-ons for any face, joined with `+`: `blush`, `nervous`, `sweat`, `smile`, `gasp`, `frown` (`"heart+blush"`).
Everyone blinks now and then on open eyes. Recolour with cast overrides (`reference/story_format.md`).

Acting is small. The crush barely moves her face: her softening is the lid dropping (`soft`), a blush and a tiny
`smile`, never a big grin. The lead shows nerves with `nervous`, `sweat`, a hand at his mouth (`hand_mouth`), a
glance away. The rival is all confidence (`finger_guns`, `lean`, `smug`) until the hit (`shock`, then `dizzy`).

## Shot sizes (the camera grammar)

- `wide`: the room. Framed on the people in it by itself (the tallest about two thirds of the strip), floor low in
  frame. Add `include: [x0, x1]` to keep a prop in, or give `zoom`, `x`, `y` yourself.
- `full`: one person head to toe. `medium`: one person from the head to the hips. `close`: head and shoulders.
  `xclose`: the face fills the width and the top of the head is cut (the stare).
- `two`: two people's heads. For an over-the-shoulder, use a `wide` with `zoom` about 2.6 and put the near person
  lower and bigger (`y` 700, `s` 1.2, `back: true`).
- Medium, close, xclose and two shots sit on a plain wall: the set's props drop out by themselves.
- A slow `push` (1.05 to 1.1) on a stare. A camera `shake` on a hit. Nothing else moves the camera.
- Cut wide -> close on the same person for a reaction. Hard cuts only: no fades, no wipes, no titles.

## Timing

- 24 to 30 s. 16 to 20 shots. Most shots 1 to 2 s; the two-shot with two bubbles about 3 s; the end hold 2 to 3 s.
- A bubble pops on in 0.17 s and stays to the end of its shot. Give every bubble 0.8 s or more on screen.
- 4 to 7 bubbles in the whole episode. Bubbles are what people say out loud; there's no narration.

## The spine (what the popular episodes in this format share)

1. In the first 3 s: one wide shot that shows the place and the crush, with coworkers making heart eyes.
2. By 8 s: the rival's pushy line (a close-up and a bubble in his colour), her stare, and a hard slapstick turn-down
   that shows in one clear pose who does what: she shoves a stack of paper into his face, flicks him, lifts and
   throws him. He flies out of frame with speed lines, then lies flat with stars circling. A cartoon hit, no blood.
3. The shy one's small ask, a medium shot with a short bubble. Her close stare (push in). He gives up and turns away.
4. She stops him: the two-shot, two bubbles that overlap. She hands something over; an insert shows the small sweet
   detail (a tiny heart drawn on the copy, a sticky note, a flower).
5. "hey" from off screen as he leaves. She softens. His heart eyes.
6. The payoff at 85 to 90% of the runtime: he faints flat on his back (heart eyes, hearts rising); a calm end hold.

The episodes that do worst in this format skip the romance spine, have no word bubbles, or spread the slapstick
across many small gags. Keep one clear story.

## Sets

`office`, `copy_room` (door, sign, clock, copier, plant), `hallway` (1800 wide), `break_room`, `lobby`, `elevator`,
`street`, `desk_top` (for inserts: a desk surface filling the strip), `plain` (wall and floor only), and `lift` (inside a
lift: doors, a floor-button panel, a handrail; `elevator` is the lift doors seen from the hall).
Warm grey-taupe walls, a thin floor line, a soft vignette. Props are drawn softer than people (thinner, lighter lines
and a soft shade); people keep the heavy black outline. A long `counter` with `front: true` in front of the people
grounds a service-desk scene the way a shop counter does.

## Sound

A light, cute music bed under everything (about 17 dB under the effects), a cartoon effect on every action, a
couple of small wordless voice noises, about -16 LUFS overall, never silent. The kit only mixes files you bring.
