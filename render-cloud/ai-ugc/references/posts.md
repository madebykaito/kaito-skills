# Posts: real vs AI side by sides, and reaction hook videos for an app

## Real vs AI side by side (`scripts/side_by_side.py`)
The real clip on the left, your AI version on the right, no gap, a label pill on each: "REAL · 922K views" (white) and "AI · $0.24" (yellow).
```
python3 scripts/side_by_side.py real.mp4 ai.mp4 out.mp4 --left "REAL · 922K views" --right "AI · $0.24" --loop 2
```
- Use the real view count, rounded down. Put the real cost of your version on it.
- Both sides the same length, the same moment. A reaction made from that real clip (reactions.md) lines up frame for frame.
- Only show real clips you are allowed to show.

## Reaction hook video for an app (`scripts/hook_video.py`)
The format from viral app posts: a 2.9 s silent reaction with a caption hook, then a hard cut to the real app for about 6 to 7 s with one short line under it ("it's called <app>").
```
python3 scripts/hook_video.py --reaction shock.mp4 --hook "I could literally KISS whoever showed me this app" \
  --demo app_recording.mp4 --demo-start 2.5 --caption "it's called <your app>" --out hook01.mp4
```
- 1080x1920, 30 fps. The hook sits in a caption bar: white text on a see-through black full-width bar.
- **Safe zone:** text inside x 120 to 960, the bar between y 230 and 1500. The platform's own header, buttons and caption cover the rest. Never put it over the face: look at the frame and move it with `--hook-y`.
- The app is drawn at 94% height, top-aligned, with a blurred copy in the side margins (`--fit-black` for apps with a black background). Keep the line under the app clear of the app's own text.
- **The demo is the real app**, recorded from the released build, never a mock and never recoloured. A different recording per video where you can.
- Check every video by its frames: the caption is readable, spelled right, capitals as written, inside the safe zone, not over the face, a clean cut, a sharp demo. A cover jpg is written next to each video.

## Hooks that work (from 644 reaction-hook posts)
- Shock is the safest face. Confused is second.
- Short wins: 6 to 10 words.
- One capitalised punch word helps ("I could literally KISS whoever showed me this app"). ALL CAPS and "POV:" do not.
- "<N> YEARS and nobody told me" is the biggest shape.
- Say the mechanism of the app out loud when it is surprising.
- Calm testimony lines flop.
- Loud, funny, real-person voice: "marry the man who sends you this app", "EXCUSE ME since when can your phone do this".
- Women's lines on women, men's lines on men. Match the face to the line. Only claim what the app really does.

## Music
- Clean tracks only when the audience or the product needs it (no explicit lyrics if the product is family-friendly).
- The drop lands on the cut. -14 LUFS, true peak under -1.5 dB, 0.3 s fade out. No song more than twice in a set.
- A baked-in commercial song can get muted. Also deliver the silent version, plus the song name and start point, so it can be added in the app's sound picker.
