# Perfect loop: the rules

## 1. The story shape (7 seconds)
- **One character, one place, one action that undoes itself.** It must end in the exact pose, position and colours it starts in.
- **Beats:**
  - 0.0-0.3 s: already moving (a drop falling, a hand reaching, a blink).
  - The middle: something happens.
  - About 3.5 s: the big moment, with a pop.
  - The reset finishes exactly at 7.0 s.
- **Resets that look natural:**
  - a hand pushes it back;
  - it falls back into place;
  - it shrinks back;
  - petals or pieces float home;
  - a hiccup puts the object back.
- **Chains also work:** A turns into B, B into C, C back into A.
- **The 12-year-old test:** a viewer with the sound off gets it in one watch.
- **Good stories** (each is one sentence):
  - a blob drinks a potion, turns green, gets bonked by a block, pops back;
  - a raindrop makes a cactus bloom, it sneezes its petals off, they float back into the bud;
  - a toaster pops toast that does a flip and lands back in the slot;
  - a snowman's head rolls off and a dog brings it back;
  - a sleepy cat yawns so hard it turns inside out and snaps back;
  - a pencil draws a door, walks through it and erases it behind itself.

## 2. The look
- Chunky, toy-like shapes with soft shadows, like plastic toys on a table: rounded bodies, big eyes, a gloss highlight, a soft ellipse shadow under everything.
- One flat background colour and a floor band in a related tone. Warm, soft palettes read best.
- The character is BIG, about half the frame width, in the middle third. Small characters vanish on a phone.
- Blend colour changes in HSL (hue, saturation and lightness as separate tracks). Blending RGB hex values passes through mud (the blob test went brown before this rule).
- Keep text and logos off the screen.
- Keep the action inside x 80-1000 and y 300-1500, because the app's buttons cover the edges. Things may enter from outside that box. The X cut (`loop_x_7x8.mp4`) keeps only y 343-1577 of the frame, so anything that matters on X stays in that band.
- Face and eyes stay visible at the big moment: in the cactus test the flower covered the eyes until the face moved down.

## 3. Loop-safe animation tools
The template (`template/loop.html`, the blob) has `track`, `wrapEv`, `kick`, `hash` and an HSL colour blend. The cactus example (`examples/cactus/loop.html`) has `kf`, `win` and `hsl`. Copy whichever you need.
- **Keyframe tracks:** `track([[0,v],[t1,v1],...,[7,v]], t)` (template) or `kf(t, [[0,v],[t1,v1,'out'],...,[7,v]])` (cactus, with an ease per segment: smooth, out, in, lin). The first and last values must be equal.
- **Windows:** `win(t, a, b, f)` (cactus) is 1 inside [a, b] and fades to 0 over f seconds outside it. Multiply wiggles, glows and particles by it so they're exactly 0 at both ends.
- **Whole-cycle sines** for idle motion: `Math.sin(TAU * n * t / 7)` with a whole number n, so breathing and bobbing loop for free.
- **Seeded randomness:** `hash(i)` for stars, sparkles and splashes. Never Math.random.
- **Events across the seam:** `wrapEv(t, t0, dur, f)` (template) runs an event that starts before 7.0 and finishes after 0.0, so a hop or a fall is already moving in frame 1. The same idea by hand: `u = ((t - IMPACT + 7) % 7)`; the cactus raindrop falls on that wrapped clock, mid-fall at t = 0, re-entering at 6.85 s.
- **Springs:** `kick(A, d, w)` (template), a damped sine that is windowed to exactly 0 at its end. Never a simulated spring (simulations carry state between frames).
- **Colour:** blend in HSL (`blobColor` in the template, `hsl()` tracks in the cactus).
- **Match speeds at the join,** not just positions: a reset that slams into its final pose at 6.99 s and then stops looks like a jump. Ease into the start pose, or keep the motion going through 7.0 s on a wrapped clock.

## 4. Sound
- In `loop.json`: `tick` (a click when something lands), `pop` (the big moment), `whoosh` (the reset).
- **Two or three sounds is enough.** The first and last 0.2 s are silent, so the sound loops as cleanly as the picture.

## 5. What the two tests taught
- **The blob (test 1):**
  - The first render was too small for a phone. A 1.35x zoom fixed it.
  - The colour change went brown until it used HSL plus a white flash.
  - The live preview needs the `?render=1` switch, or it fights the frame capture.
  - A loop3 made by re-encoding the mp4 carried audio padding into every join. Loop the frames and the WAV instead (make.py does).
- **The cactus (test 2):**
  - A seam check against the biggest step is too loose when the loop has a big moment: the sneeze step was 25x the median. The check now compares against twice the median and against the steps right beside the seam.
  - Holding every decoded frame in memory froze the check. It now reads one frame at a time.
