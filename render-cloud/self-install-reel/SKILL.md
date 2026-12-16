---
name: self-install-reel
description: Make the viral "watch this job install itself" reel for any trade or local business, for about $2. Real step-by-step job photos (or one photo plus a list of steps, turned into step photos with a cheap image edit model that keeps the same room and angle), every pair of photos animated with a start frame + end frame video model so the parts move into place by themselves with nobody touching anything, stitched with no gaps, the black "How to install / A ___" hook box on top, a free music bed, 1080x1920. Prices every model first and prints the estimate before spending. Use when asked to "make a self-install reel", "make the job install itself", "animate my job photos", "make a reel like the electrician / bathroom fan one", "AI reel from my job site photos", "step by step install reel", or "/self-install-reel".
---

# Self-install reel

## Accounts (set up before the first run)

- `VIDLAB_API_KEY`: a VidLab account (vidlab.ai), used with `--backend vidlab`.
- Or a Higgsfield account, used with `--backend hf`: sign in once with `higgsfield auth login` (the CLI keeps its own login, there is no environment variable), or connect the Higgsfield MCP to Claude.
- One of the two is enough. Real job photos and the stitch step need no account.

This kit is not part of the engine-only render flow: `render-flow` never runs it, and it cannot make a video without the accounts above. Nothing here has been rendered on this repo's test machine.

The reference: an electrician's reel, "How to install / A bathroom fan" (Dec 1 2026, 405,704 likes, 4,071 comments).
He took photos on the job (old switch, opened box, new box, new switch, attic run, ceiling hole, fan housing, finished fan),
and an AI video model animated every pair of photos, so the switch pops out, the wire runs itself through the attic and the fan
climbs into the ceiling. Nobody touches a thing. The caption sells it: "Made with AI from my own job-site photos".

You give this skill one of two things:
- **A folder of real job photos**, in order. This is the best version: real photos read as real.
- **One starting photo (or a description of the place) plus a list of steps.** The skill makes the step photos by editing the
  photo one step at a time, so the room, the angle and the light stay the same.

You get back `reel.mp4` (1080x1920, 30 fps, music, hook box), a cover, `cost.json` (the receipt) and, if you want it, a side by
side with the reel you copied.

## What it costs

Measured Dec 8 2026. Prices change: check them again before a big batch (the Higgsfield MCP `estimate_video_cost` tool is free,
VidLab `POST /v1/generations/quote` is free).

Video, start frame + end frame, no sound, per second of video:

| model | where | price per second | what we saw |
|---|---|---|---|
| **Wan 3.0, 480p** (`wan3_0`) | Higgsfield | 0.75 credits (about $0.031) | **the pick.** Rigid parts stay rigid, real physics (the bracket rose out of its box, turned and bolted itself on, screws flew in), lands exactly on the end photo. 480p scaled up to 1080x1920 with a light sharpen looked as good as Kling at 720p |
| Gemini Omni Flash 1.2, 360p | Higgsfield | 0.75 credits | clean motion, but 360p is soft on a phone |
| Kling 3.0 Omni Frames, std 720p (`kling_o3_flf`) | Higgsfield | 1.0 credit | melted the metal bracket into bent black strips. Not for rigid parts |
| Wan 3.0, 720p | Higgsfield | 1.5 credits | the upgrade when 480p looks soft |
| Seedance 2.5 Flash 480p / Seedance 2.0 480p | Higgsfield | 2 / 3 credits | not needed for this format |
| Minimax Hailuo 2.3 | Higgsfield | | refuses an end frame. Skip it |
| Gemini Omni 1.2 Flash, 360p | VidLab | $0.019 | cheapest per second anywhere (quoted, $0.114 for 6 s) |
| Wan 4 preview, 480p | VidLab | $0.025 | quoted $0.15 for 6 s, but a ~20 minute queue. Untested here |
| Pixverse v6, 360p / 540p | VidLab | $0.02 / $0.03 | untested here |
| Seedance 2.0 mini, 480p | VidLab | $0.03 | untested here |

Images:

| model | where | price | use |
|---|---|---|---|
| **Seedream 5.0 Flash, 2k** (`seedream_5_0_flash`) | Higgsfield | 0.5 credits (about $0.02) | **the pick for every step edit.** Kept the room the closest of three models, cheapest, 2k out |
| **GPT Image 2.6, medium 1k** (`gpt_image_2_6`) | Higgsfield | 1 credit | **the pick for the first photo** when there is no real one. Looked the most like a real phone photo |
| Nano Banana 2, 1k | Higgsfield | 1.5 credits | fine, but drew brand logos and box text on the first photo |
| seedream-5.0-flash / gpt-image-2 | VidLab | $0.02 / $0.03 | same models, pay per image |

Credits to dollars: Higgsfield's 6,000-credit plan is $250 a month billed monthly, so 1 credit is about $0.0417 (billed yearly
it is about $0.0133). `cost.py` uses 0.0417. Pass `--usd-per-credit` for your plan.

**A 30 to 45 second reel: about $1.50 to $2.50.** The worked example (8 photos, 7 clips, 2 previews, 1 redo) cost $1.80.
Always print the estimate before you generate anything, and say it to the user:
```
python3 S/scripts/cost.py estimate --clips 7 --seconds 6 --previews 2 --rerolls 1 --photos 8
```
(`S` = this skill's folder.) Real photos: `--photos 0`. Target: under $3 a reel.

## What you need

- ffmpeg, Python 3 with Pillow and numpy
- One way to make images and video:
  - **the Higgsfield MCP** connected to Claude (what the worked example used), or
  - the Higgsfield CLI (`higgsfield`, signed in with `higgsfield auth login`), or
  - a VidLab key in the environment as `VIDLAB_API_KEY`
- Keys only in environment variables. Never write a key into the run folder.

## The steps

One folder per reel: `runs/<job>/`. Every paid call gets one line in `runs/<job>/ledger.jsonl`, so the receipt is real.

### 1. Look at the reel you are copying (if there is one)
Download it and make a sheet you can read, 4 frames a second:
```
ffmpeg -i ref.mp4 -vf "fps=4,scale=180:320,tile=12x6" ref_sheet_%02d.jpg
```
Write down: how long the hook box stays (the reference: exactly 3.0 s, then a hard cut off), where the camera moves (it walks in
to the work and back out), how long each step holds still before the next one starts, how it ends.

### 2. Get the step photos

**A. Real photos.** Put them in a folder in order (name them 01.jpg, 02.jpg... or use `--order time`):
```
python3 S/scripts/prep.py ~/Desktop/fan-job --out runs/fan-job
```
It turns them upright, crops to 9:16, saves `photos/01.png...`, writes `photos_sheet.jpg` and a starter `plan.json`.
Look at the sheet. One change per photo. If two photos in a row are the same, drop one. If a step is missing, make it in B style
from the photo before it.

**B. One photo (or none) plus the steps.** Copy `S/plan.example.json` to `runs/<job>/plan.json` and write the steps:
- step 1: a real photo, or a `prompt` for the first photo (see "Prompts that worked")
- every next step: `edit` = only what changed since the step before, in plain words, with where it is in the frame
- a close-up: add `"crop": {"cx": 0.5, "top": 0.255, "width": 0.46}`. The close-up is cut out of the step before (free,
  exact) and then edited. Asking a model for "the same room but closer" drifts, a crop never does.
- back out to the wide shot: add `"paste": "05 into 02"`. The edited close-up goes back into the wide photo at the same
  spot with a soft edge, then the edit runs on that. The wide shot matches the close-ups exactly.
- 7 to 10 photos for 30 to 45 seconds.

Make them through the Higgsfield MCP (see "Higgsfield MCP calls") or:
```
python3 S/scripts/gen.py photos runs/<job>/plan.json --backend hf      # or --backend vidlab
python3 S/scripts/sheet.py runs/<job>/photos/*.png --out runs/<job>/photos_sheet.jpg --height 480 --cols 8
```
Every edit uses the previous photo as its only reference, with this wrapper: "Edit this photo. Keep everything exactly the same:
same room, same camera position, angle and framing, same light, same objects in the same places, same colors and the same
phone-photo grain. Change only this: ... No people, no hands, no text, no logos."
Check every photo before you animate it. Redo a photo (0.5 credits) when a part sits somewhere impossible (the first take of
our drywall cut went through the outlet), a logo or text shows up, or the room shifted.

### 3. Write the clip prompts
One clip per pair in `plan["clips"]` (`from`, `to`, `seconds`, `prompt`). Describe the parts moving BY THEMSELVES between the
two photos, in the order they happen, and where the camera goes:
```
Handheld phone video of a wall, the camera stays on the wall with a little natural hand shake. The flaps of the small
cardboard box on the console fold open by themselves, a black steel TV wall mount bracket rises out of the box, floats up
and presses flat against the wall, and four silver bolts spin into it by themselves. The blue tape peels off the wall by
itself and drifts away. Nobody is in the shot, no hands, no people. Real materials, realistic physics, smooth motion.
```
- Name the end state the photo shows. Our first cord clip said "a cord snakes down" while the end photo had the cord plugged
  into the outlet: the model snapped the cord into place in the last half second. The redo said "its plug pushes itself into
  the white wall outlet right below it" and landed clean.
- Camera moves come from the framing: a wide photo then a close-up = "the camera walks slowly toward the wall and stops close
  to it". Close-up then wide = "the camera pulls back to show the whole room".
- 5 s for one small change, 6 s for a camera move plus a change.

### 4. Preview only the risky pairs
A preview is the same model at 3 s and 480p ($0.09). A final is a new roll, so previewing everything doubles the bill.
Preview the pairs where a lot changes at once (a camera move plus a part appearing, a whole object arriving, a part that has
to come from out of frame). Send simple pairs straight to the full render.
```
python3 S/scripts/gen.py clips runs/<job>/plan.json --backend hf --preview --only 2,5
python3 S/scripts/check.py runs/<job>/preview/02.mp4 --start runs/<job>/photos/02.png --end runs/<job>/photos/03.png --out runs/<job>/qa
```
If the preview melts or crossfades, fix the photo pair (add a step in between, move a part) or the prompt before the full run.

### 5. Full clips, then check every one
```
python3 S/scripts/gen.py clips runs/<job>/plan.json --backend hf
python3 S/scripts/check.py --plan runs/<job>/plan.json
```
Open every `qa/<clip>_sheet.jpg` and look at the moments `max_jump` points to. Pull full size frames where something moves
(`ffmpeg -ss 1.6 -i clips/04.mp4 -frames:v 1 f.png`). Redo a clip when:
- hands, arms or a person show up
- a solid part bends, melts or changes shape while it moves
- text or labels turn to garbage
- something pops in or out instead of moving, or snaps into the end photo in the last few frames (`end_match` is good but
  the last half second jumps: look at the sheet)
- the room warps during a camera move
Small things like a cord changing thickness for a few frames are fine. Nobody watches a reel at 4 frames a second.

### 6. Stitch
Fill in the edit in `plan.json`, then:
```
python3 S/scripts/stitch.py runs/<job>/plan.json
```
- per clip: `"trim": [0.3, 4.2]` cuts dead time, `"speed": 1.15` tightens a slow clip, `"hold": 1.0` on the last clip keeps the
  finished job on screen. `check.py` prints `still`: over 0.6 means trim or speed it up.
- It drops the last frame of every clip but the last (it is the same photo the next clip starts on), so the steps run
  straight into each other.
- `hook`: 2 lines, "How to install / A bathroom fan" style. Same box as the reference: white bold text on black rounded
  boxes, first box top at y=386, on screen for `hook_seconds` (3.0).
- `music`: a free track. Mixkit's free music license covers videos on social media
  (`curl -o music.mp3 https://assets.mixkit.co/music/738/738.mp3` is "Hip Hop 02", 96 BPM like the reference). Or make one:
  `python3 S/scripts/music.py --dur 40 --mood upbeat --out music.wav`. No voice. The reference is music only.

### 7. Check the finished reel frame by frame
Make a sheet of the whole reel at 3 frames a second and look at every step change. Then grab frames 0.1 s before and after each
clip boundary (`stitch.py` prints the length, the boundaries are the running sum of the clip lengths). They must match.
Redo anything that jumps. The hook must be readable and inside the Instagram safe zone (x 120 to 960, y 230 to 1480).

### 8. Side by side and receipt
```
python3 S/scripts/side_by_side.py ref.mp4 runs/<job>/reel.mp4 --layout row --canvas 1080x1350 \
  --orig-label "Original · 405K likes" --remake-label "Made with Claude · $1.80" --out runs/<job>/side_by_side.mp4
python3 S/scripts/cost.py receipt runs/<job>
```
1080x1350 (4:5) fills a phone screen on X and Instagram. Use `--canvas 1920x1080` for desktop and YouTube. The side by side
runs as long as the shorter video and plays your music, not the reference's song.
Use the real numbers from the post (Instagram hides views on most reels, so likes and comments), rounded down, and the real
spend from the receipt. The receipt splits `reel` (what this reel cost) from `research` (one-time model tests).

## Higgsfield MCP calls (what the worked example ran)

Load the tools with ToolSearch (`mcp__higgsfield__balance`, `estimate_video_cost`, `estimate_image_cost`, `media_upload`,
`media_confirm`, `generate_image`, `generate_video_batch`, `jobs_wait`).
1. `balance` first. Then `estimate_video_cost` with the exact params, to confirm the price.
2. Upload a local photo: `media_upload` with the file name, then PUT the bytes:
   `curl -X PUT -H "Content-Type: image/png" -H "If-None-Match: *" --data-binary @photo.png '<upload_url>'`, then
   `media_confirm` with the media id. A job id from an earlier generation works as an input too, no upload needed.
3. First photo: `generate_image` with `model: gpt_image_2_6`, `quality: medium`, `resolution: 1k`, `aspect_ratio: 9:16`.
   Step edits: `model: seedream_5_0_flash`, `resolution: 2k`, `medias: [{role: image_references, value: <previous job id>}]`.
4. Clips: `generate_video_batch`, each item `model: wan3_0`, `resolution: 480p`, `generate_audio: false`, `aspect_ratio: 9:16`,
   `duration: 5 or 6`, `medias: [{role: start_image, value: <id>}, {role: end_image, value: <id>}]`, `use_unlim: false`.
   At most 8 running at once.
5. `jobs_wait` (15 s per call) until done, download each `result_url`, and add a ledger line per job.
6. A false NSFW block happens on words like bedroom or girl: say it plainly ("the room", "the wall") and retry.

## Prompts that worked

First photo (when there is no real one):
```
A real, unedited iPhone photo, vertical, taken by a handyman before a job. An ordinary lived-in living room in a suburban
house. The camera faces a blank warm white painted drywall wall straight on, from standing height about 3 meters back...
[what is in the room, where]... Phone camera look: 1x lens, slight noise, natural slightly cool white balance, not staged,
not a render. No people, no text, no logos.
```
Step edits: the wrapper in step 2, then only the change, with position words ("centered left to right", "a hand width above
the console top", "to the right of the white outlet and not touching it").

## Gotchas

- Kling melts rigid metal parts. Wan 3.0 kept them solid. Hailuo 2.3 refuses an end frame.
- Seedream drifts the light a little on every edit (the last photos came out greyer). That reads as time passing. If it
  bothers you, edit from an earlier photo with the extra changes listed.
- A part that sits in the start photo but not in the end photo has to go somewhere: say where ("slides out of frame",
  "folds flat and slides away"). Otherwise it melts.
- 480p clips scaled to 1080x1920 need the light sharpen in `stitch.py`. Do not sharpen harder: wood grain turns crunchy.
- Keep everything you show the same model of phone photo: one generated photo in a set of real ones stands out.
- Credit the model honestly in the caption if you say how it was made ("animated with Wan 3.0 from my job photos").

## Worked example

`examples/tv-mount/`: mounting a 65 inch TV with an in-wall power kit. 8 step photos (1 generated, 7 edits, 2 of them through
crop and paste), 7 clips on Wan 3.0 480p, 2 previews, 1 redo (the cord), 32.9 s. `plan.json` is the full plan with every prompt,
`ledger.jsonl` and `cost.json` the receipt ($1.80 for the reel, $0.53 of one-time model tests).

## Files

| file | what it does |
|---|---|
| `scripts/cost.py` | the price table, `estimate` before you spend, `receipt` after |
| `scripts/prep.py` | real photos: order, upright, 9:16, 1080x1920, sheet, starter plan |
| `scripts/gen.py` | step photos and clips through the Higgsfield CLI or VidLab (`--preview`, `--quote`, `--only`) |
| `scripts/zoom.py` | close-ups that stay true to the wide shot: `crop` in, `paste` back out |
| `scripts/check.py` | clip QA: frame sheet, start/end match, jumps, dead time |
| `scripts/stitch.py` | trims, speed, no-gap joins, hook box, music, 1080x1920 export, cover |
| `scripts/hook.py` | the hook box alone (also for covers) |
| `scripts/music.py` | a free music bed made on your computer |
| `scripts/side_by_side.py` | the reference and yours, labeled, playing together |
| `scripts/sheet.py` | images side by side in one labeled sheet |
| `plan.example.json` | the plan format |

Font: TikTok Sans, SIL Open Font License (`assets/fonts`).
