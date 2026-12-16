# The riddle format

This is how the big animated riddle lessons work, cut down to a 45-60 second Short. Two of the most-watched long ones were studied frame by frame: a night-time bridge escape (230 s, 49 hard cuts) and a three-way wizard duel (326 s, 6 cuts, long camera moves). The format is free to use. Their drawings, characters and riddles are not: everything you make here is new.

## 1. What a riddle Short is
- **One riddle, one "aha".** A setting with stakes, a few characters, a rule, the clues, a pause to think, then the solution in 3-6 clear steps and a wry last line.
- **The viewer is the hero.** The voice says "you": *you* are trapped, *you* must choose. The video asks a question and gives the viewer time to answer it.
- **It invites replies.** People post their answer before the reveal. A good riddle has one tempting wrong answer (the trap), so the replies argue.
- **It is fair.** Everything needed is said and shown before the pause. There is no trick wording, no outside knowledge, no "the guard was colour-blind" twist after the pause.

## 2. The shape (55 s)
| beat | time | what happens |
|---|---|---|
| hook | 0-4 s | The title card from frame 0 ("Can you solve the ___ riddle?") over the most striking wide shot. Line 1 is the stakes in 12 words or fewer ("You have one minute before this temple fills with water."). A clock appears in the corner. |
| setup | 4-12 s | The place and the choice ("Three doors. Only one leads outside."), then the rule ("Exactly one tells the truth."). |
| clues | 12-22 s | One shot per clue, close on whoever gives it, the clue lettered on screen as it's said. Keep every clue under 10 words. |
| the board | 22-24 s | All the clues on one screen with the rule and the question. This is the frame people pause on, so it must hold the whole riddle. |
| pause | 24-29 s | "Pause now and solve it yourself." Then 3-4.5 s with no voice: ANSWER IN 3, 2, 1, the board still visible. |
| solution | 29-48 s | The reasoning in steps, each step a picture: tick and cross marks, a line joining two clues, a brace, a stamp. Never just "the answer is". |
| payoff | 48-52 s | The answer acted out (the door opens, the light floods in), the clock stops. |
| punchline | 52-55 s | A short wry line about a character ("Bronze just likes calling people liars."), then the end card. |

## 3. The look
- **Bright by default (`window.THEME = "bright"`, the kit default).** Daylight and colour, like the coloured editions of the old storybooks: sunny garden greens, sky blues, warm creams, rosy reds, painted doors. Sunlight comes through windows; water is clear and sparkling. Dark ink lettering (`#2b1d14`) with a cream outline reads on any of it. A red (`#b8302c`) only for lies and danger, a green (`#3d7a33`) only for truth. The user's verdict on the dark version: "too dark and gloomy". Keep the tension with the clock, the countdown and the music, never with darkness.
- **Focus without darkness.** Whoever matters gets a soft warm glow while the rest of the frame dims a little (`Paint.darkness()` at about a quarter strength, a warm colour, holes on the speakers).
- **The night look is an option** (`window.THEME = "dark"`: the temple and moon gem examples): blue-black backgrounds, bone lettering, light pools in darkness. Use it only when the user asks for a night or horror mood.
- **One real-looking element per scene.** Water that reflects the room, metal that catches the light, stone with texture, god rays through a door. Flat shapes are only for lettering and marks.
- **A cast everyone knows.** Three famous public-domain characters with readable silhouettes (a top hat, a grin, a crown), drawn from the original book's illustrations (`reference/casts.md`). They speak with a moving mouth or glowing eyes, each in their own pool of light.
- **Lettering.** Every word on screen is in capitals with a slight boil (it redraws its wobble 7-8 times a second): hand-lettered Amatic SC by default, or old storybook print (IM Fell English SC) in the Wonderland world. Clues appear on the word they're spoken.
- **The clock.** A countdown in the top-right corner keeps the stakes on screen. It stops when the riddle is solved.
- **Vignette and film grain** on every frame.
- **Motion.** Every shot drifts or pushes in. Cuts on the spoken word, dips (through cream in the bright look, through black in the dark one) between big sections, a punch-in zoom into a close-up, a slide between speakers. Never blend two busy pictures: crossfades and whips read as double exposures on a still frame, and a zoom *out* is a plain cut.

## 4. The sound
- **The voice:** calm, clear and a little wry, about 130-155 words a minute counting the pause beat. Free default: Kokoro `am_liam+am_puck` at speed 0.8 (0.95 ran 163 words a minute on a 102-word script and 0.85 ran 172 on a 141-word one, both too fast to follow a riddle). Your own recording works too (`import_voice.py`).
- **The bed:** the `tense` mood in `sound.py` (low pads, a slow pulse), ducked under the voice.
- **Ambience:** what the place sounds like (rain for pouring water, wind for a cliff, a hum for a machine room).
- **Beats:** a soft pop when a clue or mark appears, a click on the emphasised word, a blip on each countdown number, a thud for a reveal ("LYING"), a rumble and a shimmer when the way out opens.

## 5. Captions
Small white captions with a dark outline at 78 % down, 2-4 words each, are burned in for muted autoplay. Keep faces, marks and clue lettering above that line.

## 6. What makes a good new riddle
- **3 characters or objects, 3-5 clues.** More than that doesn't fit in 55 s.
- **One clean insight** that turns the riddle around ("Silver and Bronze always disagree, so one of them must be the honest one").
- **Checkable by code.** Every unknown (where the exit is, who lies, which box holds what) goes into `riddle/model.py`, and `prove.py` must show exactly one answer.
- **A trap.** Name the wrong answer people will give and why (`TRAPS` in the model). If there's no tempting wrong answer, the riddle is too easy.
- **New.** Not a re-skin of a famous riddle (no river crossings, three gods, prisoner hats, bridges and torches, green eyes, locker doors). Change the mechanism, not just the costumes.
- **Families that work:** truth-tellers and liars with claims about each other; signs on doors where some signs lie; a lock code from clues; who did it from statements; weighing or ordering with one hidden constraint; a route that must cross every bridge once.
