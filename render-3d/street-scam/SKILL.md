---
name: street-scam
description: Makes viral 3D "street scam explainer" shorts in Blender, the 15–40 s vertical videos where realistic 3D people act out a tourist scam (friendship bracelet, petition clipboard, fake monk, gold ring, shell game…) on a clean blue-sky void stage with a glossy teal grid floor and a landmark behind them, with one-word captions and an over-the-top punchline at the end. Writes the script, casts free rigged realistic avatars, poses and animates them in Blender, plans every shot, renders, and cuts the short. Use for "scam explainer video", "tourist scam short", "3D scam video like zeckfelms", "how this scam works video", or /street-scam. Not for real footage or 2D cartoons.
---

# Street scam explainer shorts (Blender)

**The format.** A 15–40 s vertical short. A calm voice explains a street scam in second person ("If a stranger offers you a free friendship bracelet…"). Every 1–2 s the picture cuts to a new 3D shot of it happening:
- wide shots with the landmark behind
- over-the-shoulder shots
- face close-ups with shallow focus
- macro inserts on the object of the scam (the bracelet on a wrist, the cash in a palm)
- one white word of caption at a time
- the last shot is a silly over-the-top punchline (the tourist pulls out a rocket launcher, a giant "NO" sign, a bodyguard appears…)

**The look.**
- **Stage:** soft blue gradient sky, glossy teal floor with a white grid, one landmark far behind (Eiffel tower, clock tower, arch, obelisk).
- **People:** realistic, rigged, real faces that talk and react.
- **Branding:** the scammer wears a shirt printed with your channel name.

**Why Blender.** The same two people, the same shirt and the same bracelet in 10 shots, hands that actually touch the wrist, readable props, and it's free. AI video can't hold that together.

`K` = this skill's folder. Work in `scams/<slug>/` with `build.py`, `shots/`, `audio/`, `words.json`, `edit.json`.

## 0. Setup check (once)

1. **Blender 4.2+** (5.x fine) and the **Scales Blender MCP** add-on running. Call `blender_status`.
   - If the MCP isn't there, ask the user to install it (free drop: `uvx --from git+https://github.com/Ahmednadeem666/fuckscalesstyle#subdirectory=mcp scales-blender-mcp` + the add-on).
   - Fallback: write the build script and run `blender -b -P build.py` yourself.
2. **The cast library:** `python3 K/fetch_avatars.py list`.
   - It clones only the index of Microsoft Rocketbox (115 rigged, textured, realistic people with talking faces, MIT licence) into `~/rocketbox`.
   - Avatars download one by one later (about 90 MB each).
3. `ffmpeg -version` and `python3 -c "import numpy, scipy"`. Ask before installing anything.
   - `cut.py` needs an ffmpeg built with libass (the `subtitles` filter). A Homebrew ffmpeg may lack it. `cut.py` then uses the ffmpeg from `pip install imageio-ffmpeg`, or the one in `$FFMPEG`.

Load the library in Blender once per session (MCP `run_python`):
```python
import sys, importlib, os; os.environ["ROCKETBOX"] = os.path.expanduser("~/rocketbox")
sys.path.insert(0, r"K/blender"); import scamkit as sk; sk = importlib.reload(sk)
```
- API: `references/blender.md`.
- A complete working scene: `example/build_bracelet.py` (the demo short).
- Read both before the first build.

## 1. Script

Check the scam is real and how it works step by step (web search if unsure). Then write the script using the beats in `references/script.md`, which also has 20 scams that work well. The script needs:
- **Second person, present tense, plain words:** "If a stranger… he ties it… then he demands cash."
- **40–90 words** for 15–40 s. Every line describes something the viewer can SEE happen.
- **Beats:**
  1. the hook (who approaches and where)
  2. the bait (the free thing / the friendly ask)
  3. the trap (the move that makes you stuck)
  4. the squeeze (money, pressure, accomplices)
  5. the punchline (an absurd "only safe move")
- Keep the punchline silly and harmless-looking.

Show the script. **Wait for an OK before casting.**

## 2. Cast

- Pick 2–4 avatars (`python3 K/fetch_avatars.py --previews` gets the preview pictures; show the user a line-up).
- Typical cast: one scammer (older, casual), one tourist (contrasting colours), optional accomplice.
- Then `fetch_avatars.py Male_Adult_14 Female_Adult_05 …`.
- The scammer gets `shirt_text="<channel name>"`. Ask the user for their channel name if you don't know it.

## 3. Shot list

One row per caption phrase, **a new shot every 1–2 s**. Use the grammar in `references/shots.md`:

| Kind | When | scamkit |
|---|---|---|
| **establish** | first line: who, where | `close(scammer, "chest", dist=2.6, angle=-20)` lens 36, landmark behind |
| **over-the-shoulder** | the approach, the talk, the demand | `ots(tourist, scammer)` lens 35, dof |
| **medium** | showing the object, a gesture | `close(p, "chest", dist=1.3)` lens 35 |
| **insert** | the object of the scam, every time a line names it | `insert(point, dist=0.5)` lens 50, f/2 |
| **reaction** | the tourist realising | `close(p, "head", dist=0.85, angle=25)` lens 50, f/2 |
| **two-shot** | hands touching, the trap | `wide(a, b, dist=1.9)` lens 35 |
| **punchline** | the last line | `wide(a, b, dist=3)` lens 30, hold 2.5 s |

Rules:
- Alternate kinds, and never use the same kind twice in a row.
- Put an insert on every object the voice names.
- The camera always moves (`push=0.1–0.15`).
- Close-ups get depth of field.

## 4. Build

Write `build.py` (copy the structure of `example/build_bracelet.py`):
1. `sk.new_scene(fps=24)`, `sk.stage()`, `sk.landmark(...)`.
2. `sk.person(...)` for each actor, facing each other about 0.8 m apart for talking.
3. Animate on a timeline in seconds (`f = lambda t: int(round(t*24))+1`):
   - **Blocking:** `move`, `turn`.
   - **Arms:** `pose(frame, "offer" | "give" | "demand" | "stop" | "point" | "shrug" | "explain" | "hold" | …)`.
   - **Hands on targets:** `reach(side, point, f_in, f_out)`, e.g. grabbing a wrist.
   - **Fingers:** `grip`.
   - **Heads:** `look(frame, point)`.
   - **Faces:** `face(frame, "smile" | "smug" | "shock" | "worried" | "angry")`, `talk(f0, f1)` lip flap, `blink`, `breathe`.
   - **Props:** `bracelet`, `cash`, `phone`, `clipboard`, `launcher`. Glue them to bones with `attach(...)`, swap copies with `show(obj, frame, visible)`.
4. One camera per shot with `sk.shot(name, f0, f1, pos, look, lens, push, dof)` using the recipes.
5. `sk.check_cams([people])` must print `[]`.
6. Save the .blend.

## 5. Check before rendering

- Render 3 stills per shot (start, middle, end) at 33% with 8 samples, and look at every one.
- Fix the usual problems:
  - **Camera inside a shoulder:** move it back or to the side.
  - **Insert not seeing the object:** aim at the prop's world position at that frame.
  - **Arm through the body:** blend the pose with `amount=0.7`.
  - **Head turned too far:** turn the body with `turn`.
  - **Print sinking into or floating off the shirt:** adjust `shirt_print(depth=...)`.
- Show the user the contact sheet before the full render.

## 6. Render

```
blender -b scene.blend -P K/blender/render_shots.py -- --out shots --percent 50 --samples 16
```
- Each camera renders to `shots/<name>.mp4` and the run is resumable.
- Cycles on CPU takes roughly 3–8 s a frame at 50%. A 20 s short is about 30–60 min. Use `--percent 100 --samples 32` for the final if there's time.
- With a GPU, `--engine EEVEE` is much faster.

## 7. Voice + edit

- **Voice:** any TTS or the user's own recording, calm and slightly amused. Save it as `audio/vo.wav`.
- **Word timings:**
  - with a voice: get them from whisper (`words.json`: `[{"w","s","e"}]`);
  - without a voice yet: `python3 K/cut.py words script.txt --seconds 18 --out words.json`.
- **Timing the shots:** `python3 K/cut.py sync edit.json words.json` times each shot to its line.
- **Cut:** `python3 K/cut.py build edit.json --out final.mp4`.
- **Captions:** one word at a time, Inter Medium, white with a soft shadow, centred at 74% height. This is the look of the format.
- **Sound:** a tense synth bed, whooshes on cuts and a hit on the punchline, all built in.
- Show `python3 K/cut.py sheet final.mp4` and the video.

## Don'ts
- No real brand logos on people or props, and no real person's face. Your own channel name is fine.
- Don't teach how to run the scam. The video shows what the victim sees, so they recognise it and walk away.
- Keep the punchline cartoonish: no blood, nobody hurt.
