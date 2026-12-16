# Silent reaction clips (and motion transfer)

Short silent clips of your persona reacting: shock, confused, laugh, sad, tired, bored, annoyed, disgust, surprise, happy, excited. About 2.9 s, 1080x1920. They are the first seconds of a hook video (posts.md).
About $0.24 per clip: $0.03 for the start frame + $0.21 for 3 s of Motion Control (prices seen Dec 2026).

## The recipe (the one that looked "perfect")
1. **A real reaction clip drives it.** Pick a real viral reaction where the face does exactly what you want.
2. **Frame 0 of that clip, with your persona swapped in** (gpt-image-2, $0.03). Keep your persona's own hair, marks and clothes. The prompt adds "no glasses, no hat, none of the jewellery from image 1, nobody else in the frame". Prompt: `prompts/reaction-frame-swap.txt`.
3. **Kling 2.6 Motion Control, driven by the real clip** (720p, 3 s, $0.21). Prompt: `prompts/motion-control.txt`. Content-filter blocks are not charged: retry.
4. **QA by eye** on a frame sheet (`sheet.py`): the face is your persona (no drift toward the real person), clean hands, no second face, no heavy smear. One paid retry. A second fail means another driving clip.

```
python3 scripts/reactions/reaction.py --driver real.mp4 --start 1.2 --persona me.jpg --out shock.mp4 --quote
python3 scripts/reactions/reaction.py --driver real.mp4 --start 1.2 --persona me.jpg --out shock.mp4 --frame-only
#   look at shock_start.jpg at full size, then:
python3 scripts/reactions/reaction.py --driver real.mp4 --start 1.2 --persona me.jpg --out shock.mp4
python3 scripts/reactions/sheet.py shock_drive.mp4 shock.mp4 shock_qa.jpg --persona me.jpg
```
For a man add `--man`. Name the top he wears with `--outfit "a navy zip hoodie over a white tee"`, and what must stay with `--keep "his short messy dark hair and stubble"`.

## Picking driving clips
- One big face, looking at the lens, well lit. One person in the frame.
- The reaction peaks inside the 3 s cut. Start about 1 s before the peak (`--start`).
- No talking (most male hook clips talk, which is why good male drivers are rare), no hands over the mouth, no cut inside the 3 s, no text over the face.
- The clip must be at least 3.0 s. The model bills whole seconds and rejects 2.9 s: reaction.py cuts exactly 90 frames.
- The real clip only drives the motion. You post your persona, not the real clip.

## Known failures
- **Men need real male drivers.** A female driver on a man looks wrong. In one review only about 1 in 10 male clips that passed the automatic checks survived the eye check (52 of 544). The real fix is recording your own driver pack: one person films 20 to 30 reactions chest-up, face lit, hands away from the mouth.
- A ponytail hidden in a front-facing start frame "grows" mid-clip. Use hair worn down.
- Heavy blush reads as sunburn.
- The real person's outfit and jewellery carry over unless the prompt names your persona's own top.
- Faces can drift toward the real person when the camera pushes in.

## Batches
- Test 5 per persona first. Look. Fix the prompt. Then run the batch with a spend cap.
- Expect rejects: a 400-clip batch cost $98 for 296 kept (27% rejected at QA).
- Keep a log per clip (driver, start, cost, verdict), so a retry never repeats a failed driver.

## Motion transfer of a talking clip
The same path, longer, with the sound kept: the persona in the real clip's frame 0, Motion Control driven by the real clip, and the real audio voice-swapped into your persona's voice.
```
python3 scripts/reactions/reaction.py --driver creator.mp4 --start 0 --seconds 10 --persona me.jpg --out talk.mp4 --voice <ELEVENLABS_VOICE_ID>
```
Cadence is human and the lips match within a few ms, because both come from a real person. The catch: the words are whatever the real creator said. Kling 2.6 costs about $0.70 per 10 s. Kling 3.0 Motion Control looked best at $1.30 per 10 s (prices seen Dec 2026).
