---
name: stickfit-reel
description: Make the viral "A vs B" gym study reel (Light vs heavy., Full vs half squat., Fast vs slow curls...) 100% with Claude for $0. Two faceless white mannequins do the exercise side by side under spotlights, each with its own depth, speed and plates, while "Week 1 of 8" ticks up, result bars grow, and the verdict lands with TIE / X WINS chips, glowing muscles and the study source. Claude writes a plan, Python poses every frame (IK keeps feet and hands planted), free Blender renders the figures, code draws every word. No AI image or video model, no API key. 1080x1920, 30 fps, sound, about 1 minute to render on a Mac. Use when asked for "a stick figure workout video", "the gym A vs B format", "light vs heavy video", "full vs half squat video", "mannequin gym reel", "the @appforthegym format", "a $0 Claude-made fitness reel", or "/stickfit-reel".
---

# StickFit reel

The format (Dec 2026: 4.9M, 5.6M, 2.8M views on one gym-app account): two pearl-white faceless mannequins on a
near-black stage, each under its own spotlight, doing the same lift two ways. A two-tone headline asks which is better
("**Light** vs **heavy**." / "Which builds more muscle?"). Then "Week 1 of 8" counts up while result bars grow under the
figures, the verdict lands ("Same muscle." / "Heavy: more strength.") with value labels, TIE / HEAVY WINS chips and the
study it came from, and it loops back to the headline. 15-17 seconds. The figures never stop repping, in sync, so the
difference (depth, speed, weight) is obvious without words.

Everything is made on your computer for $0:
- `scripts/rig.py`: the mannequin, 2-bone IK and the exercise library (pure Python)
- `scripts/render_blender.py`: free Blender (headless, Eevee) renders the figures, plates, beams and floor
- `scripts/compose.py`: the background and every word, bar, chip and dash, drawn in code (never AI)
- `scripts/music.py`: a beat + ticks/pops made in code (nothing to license)
- `scripts/make.py`: the one command

## What you need
- Blender 4.2+ (free, blender.org). Found automatically on a Mac (`/Applications/Blender.app`), else set `BLENDER=/path`.
- Python 3 with numpy and Pillow, and ffmpeg.
- Nothing else. No API keys, no credits. It never calls the internet.

## The one command
`S` = this skill's folder. One folder per video: `runs/<name>/plan.json` (copy `S/examples/light-vs-heavy/plan.json`).
```
python3 S/scripts/make.py runs/x/plan.json --stills 0.9,5,11,13.5   # 4 frames in ~5 s -> runs/x/stills.jpg, LOOK at it
python3 S/scripts/make.py runs/x/plan.json                           # the video -> video.mp4, cover.jpg, sheet.jpg
```
Render time on an M4 Mac: Light vs heavy (toon look, 16 s) about 1 minute; Full vs half squat (pearl look, 17 s,
real spot lights + shadows + see-through beams) about 8 minutes. `--stills` takes 2-8 seconds either way.
The Blender pass is cached: change only words, colors, numbers or timing and it re-composes in about 5 seconds.

## Make a new one

### 1. Pick the comparison and the real numbers
The format lives on a real study: "8 weeks", "+9.5%", "Schoenfeld et al., 2015". Find a real one (search the claim,
read the abstract) and use its numbers, rounded as the paper gives them. Never invent results. If there is no study,
drop `weeks`, `metrics` and `source` and use a plain verdict ("Go deep."), or show reps/tempo only.

Proven titles from the reference account: Light vs heavy. / Full vs half squat. / Half reps vs full reps. / Fast vs slow
curls. / Lift the weight vs squeeze the muscle. / Failure vs 2 in the tank. / Seated vs lying leg curls. / No days off
vs 6 weeks off.

### 2. Map the difference onto motion
Each side has its own motion. This is the whole video, so make the difference big and obvious:
| the difference | how to show it |
|---|---|
| depth / range (full vs half, top half vs bottom half) | `range`: `[0, 1]` full, `[0, 0.5]` top half, `[0.5, 1]` bottom half |
| speed / tempo (fast vs slow, light vs heavy) | `tempo`: `[down, pause_bottom, up, pause_top]` seconds. Light 25-35 reps `[0.26,0,0.26,0.04]`, heavy `[1.0,0.12,0.88,0.25]` |
| load | `params.plates`: `"light"`, `"medium"`, `"heavy"`, or your own `[[radius_m, thickness_m], ...]` |
| squeeze / pause | a longer `pause_bottom` or `pause_top` |
| the muscle that wins | `glow`: the muscle lights up in the side's color (+ `"spot": true` tints its spotlight) |

### 3. Write plan.json
```json
{
  "style": "toon",                       // "toon" = side view, outlined (Light vs heavy). "pearl" = 3/4 glossy mannequin
  "duration": 16.0, "fps": 30,
  "colors": {"a": "#85D3FA", "b": "#F2742F"},          // side A blue, side B orange (any hex)
  "title": "{a:Light} vs {b:heavy}.",                  // {color:words} paints words; the rest is white
  "subtitle": "Which builds more muscle?",
  "sides": [
    {"label": "Light", "sub": "25–35 reps", "color": "a", "exercise": "squat",
     "params": {"depth": 1.0, "plates": "light"}, "tempo": [0.26, 0.0, 0.26, 0.04]},
    {"label": "Heavy", "sub": "8–12 reps", "color": "b", "exercise": "squat", "plate_color": "#1b1d22",
     "params": {"depth": 1.0, "plates": "heavy"}, "tempo": [1.0, 0.12, 0.88, 0.25], "range": [0, 1], "offset": 0}
  ],
  "timeline": {"subtitle_at": 0.9, "title_out": 2.0, "labels_at": null, "verdict": 10.6, "outro": 15.0},
  "weeks": {"start": 2.0, "each": 1.0, "count": 8},
  "metrics": [{"name": "Muscle", "values": [9.5, 9.3], "chip": "Tie", "chip_color": "w", "at": 10.9}, ...],
  "verdict": {"title": "Same muscle.", "lines": [{"text": "Heavy: more strength.", "color": "b", "at": 11.8}]},
  "source": {"text": "Schoenfeld et al., 2015 · 8 weeks · trained men · every set to failure", "at": 13.4},
  "glow": [{"side": 0, "muscles": ["quads"], "from": 10.4, "to": 11.6, "spot": false}],
  "camera_moves": [{"t": 0, "dist": 5.0, "target_z": 0.48}, {"t": 2.75, "dur": 0.8, "dist": 6.0, "target_z": 0.62}],
  "cover_t": 1.4,
  "music": {"bpm": 100, "seed": 3}       // or {"file": "my_song.wav"}
}
```
(Comments are for you here only; JSON has none.) The two worked examples are complete and run as is.

Week counter: `"layout": {"week_style": "big"}` gives the "WEEK **3** OF 12" look some of the reference videos use
(default is "Week 3 of 8" with dashes).

Pacing that matches the reference: headline 0-2 s (subtitle at ~0.9 s), weeks 1 s each (0.7 s for 10 weeks), verdict
~0.5 s after the last week, then one new line + its chip about every second, the source with the last line, the
headline back at the end so it loops. Bars grow week by week to the final value; a negative value shows as a sliver.

### 4. Check, then render
Run `--stills` on the moments that matter (title, a mid week, each verdict line) and look at the sheet before the full
render. Check: the figures do the move with good form, the plates never hide the whole head, nothing covers the labels,
the bars and chips line up. Then the full render, then look at `sheet.jpg` (1 frame a second) and play the video.

### 5. Sound
`music.py` makes a calm beat with a tick on every new week and a pop on every verdict line and chip. $0, nothing to
license. The reference account posts with a trending sound: post with this bed, or mute it and add a trending sound in
TikTok / Instagram. `"music": {"file": "song.wav"}` uses your own track.

### 6. Proof video (optional)
```
python3 S/scripts/side_by_side.py original.mp4 runs/x/video.mp4 --out runs/x/side_by_side.mp4 \
  --left "Viral original" --left-note "5.6M views" --right "Made with Claude" --right-note '$0'
```
`--hide x0,y0,x1,y1` paints over a watermark or handle on the original. Use the post's real view count, rounded down.

## The exercise library (`scripts/rig.py`)
Every exercise is a function of `a` (0 = start/top, 1 = end of the range) and `params`. IK keeps planted feet and hands
from sliding. Check any exercise in one second without Blender:
```
python3 S/scripts/poses.py squat pushup lunge --style pearl --params '{"depth": 0.5}' --out /tmp/poses.jpg
```
| exercise | params | props |
|---|---|---|
| `squat` | `depth` 0-1, `stance`, `lean_top`/`lean_bottom`, `bar` (false = bodyweight, arms forward), `plates`, `bar_drop` | barbell |
| `pushup` | `depth`, `hands` (half width) | mat (pearl) |
| `plank` | `hips` (+ piked, - sagging) | mat (pearl) |
| `lunge` | `step`, `depth`, `front` ("L"/"R") | |
| `curl` | `elbow_top`, `elbow_bottom`, `dumbbell` (plate radius) | 2 dumbbells |
| `jumping_jack` | `wide`, `hop` | |
| `glute_bridge` | `top` (hip angle) | mat (pearl) |
| `stand` | (breathing idle) | |

Muscles that can glow: quads, hamstrings, glutes, calves, biceps, triceps, forearms, chest, back, abs, core, shoulders.
Floor moves (push-up, plank, bridge) are centred on their spotlight automatically (`rig.CENTER`). Moves that only read
from the front (jumping jacks, `rig.FRONT_VIEW`) turn to face the camera in the side-view toon look; any side can set
its own `"yaw"` (degrees) to turn the figure.

### Adding an exercise (e.g. RDL, bench press, leg curl)
Write `def rdl(a, p, B):` in rig.py returning a pose: `pelvis` [x,y,z], `lean` (trunk pitch, degrees, + = forward),
`nod`, `feet` {L,R: ankle targets}, `knee` (pole), `arms` {L,R: `{"ik": [x,y,z]}` or `{"fk": [flex, abd, elbow]}`},
`props` (e.g. `{"type": "barbell", "centre": [...]}` placed at the hands). Add it to `EXERCISES`, check it with
`poses.py` at 5 steps (side + front views), then `--stills`. Machines (leg curl, leg press, bench) need a new static prop
in `render_blender.py` (a few boxes/cylinders, the way `mat` is built).

## The two looks
| | toon (Light vs heavy) | pearl (Full vs half squat) |
|---|---|---|
| view | side, figures turned 4° | 3/4 front, camera can pull back after the title |
| figure | chunky pill limbs, grey outline, faceless | glossy mannequin with shoulders, chest, pelvis, feet |
| plates | flat black with a white hub, near side only, stack fanned so 3 plates read | colored (`plate_color`), both sides, sleeves |
| light | 2D cone + floor ring | real spot light, see-through beam, lit floor with contact shadows, tintable |
| speed | ~4 s per second of video | ~28 s per second of video |
Tune either in `make.py` `STYLES` (camera distance/height/pixels per metre, spacing, yaw) or per plan with `"camera"`,
`"stage"` and `"render"` (`spot_w`, `fill_w`, `beam_a`, `pool_k`, `outline`, `outline_m`). Layout numbers (every y
position and font size) are in `compose.py` `LAY` / `LAY_PEARL`, overridable per plan with `"layout"`.

## Matching a different reference
1. Download a few of its videos (`yt-dlp` is free), pull frames (`ffmpeg -vf fps=1,scale=270:480,tile=8x2`) and one
   full-size frame per state.
2. Measure: background colors, title/label sizes and y positions, font weight, bar rows, chip style, the figure's view
   and proportions. Put them in `"layout"` and `"colors"`, or a new `LAY_*` preset.
3. Pick the closer look (toon/pearl), then adjust `BODIES` in rig.py (limb radii, head size), the materials in
   render_blender.py, and the camera in `STYLES`. Render `--stills` next to a reference frame and iterate.

## Gotchas
- Blender must run headless with `--factory-startup` (done for you). The first frame compiles shaders (~1 s).
- A plate that hides the head: lower the bar (`params.bar_drop`), smaller plates, or less `lean_bottom`.
- Feet sliding: the move is out of reach for the legs. Lower `depth` or widen `step`; `rig.py --check <exercise>`
  prints the hip-to-ankle reach per step (must stay under the leg length).
- Text is Inter (OFL), tracked tight to look like the reference's SF Pro. Keep titles under ~16 characters at the
  default size, or set `"layout": {"title_size": 100}`.
- No logos, handles or watermarks are drawn. Keep it that way.

## Files
| file | what it does |
|---|---|
| `scripts/make.py` | plan -> anim.json -> Blender -> 2D layer -> sound -> video.mp4, cover.jpg, sheet.jpg; `--stills` |
| `scripts/rig.py` | bodies, IK, exercise library, tempo -> motion |
| `scripts/render_blender.py` | runs inside Blender: meshes, materials (toon / pearl), plates, beams, pools, camera |
| `scripts/compose.py` | background, cones, title, labels, weeks, bars, verdict, chips, source |
| `scripts/music.py` | the beat and the effects |
| `scripts/poses.py` | 2D pose check sheet, no Blender |
| `scripts/side_by_side.py` | the viral original next to yours, one black header (proof video for a post) |
| `examples/light-vs-heavy/` | toon example: plan.json, sheet.jpg, cover.jpg |
| `examples/full-vs-half/` | pearl example: plan.json, sheet.jpg, cover.jpg |

Font: Inter, SIL Open Font License (`assets/fonts`).
