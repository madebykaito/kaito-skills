# street-scam · @fuckscales

A Claude skill for 3D "street scam explainer" shorts: realistic 3D people act out a tourist scam on a blue-sky void stage with a teal grid floor and a landmark behind, one-word captions, and a silly punchline at the end. Claude writes the script, casts free realistic avatars, poses and animates them in Blender, plans the shots, renders, and cuts the short.

## What's inside
- `SKILL.md`: the workflow: script → cast → shot list → build → checks → render → voice → edit.
- `blender/scamkit.py`: the Blender library Claude drives:
  - void stage, landmarks
  - realistic people: Microsoft Rocketbox avatars, with poses, IK hands, head looks, talking faces, expressions and a shirt print
  - props: bracelet, cash, phone, clipboard, launcher
  - cameras: wide, over-the-shoulder, close, insert, plus a camera-collision check
- `blender/render_shots.py`: background renderer: every shot camera to its own mp4. Resumable.
- `fetch_avatars.py`: downloads only the avatars you pick (MIT licensed, ~90 MB each).
- `cut.py`: the editor: 9:16 assembly, one-word captions, synth SFX and music, loudness.
- `references/`: the 5-beat script formula + 20 scams, the shot grammar, the scamkit API.
- `example/`: `build_bracelet.py` (the demo short), `edit.json`, `words.json`.

## Install
1. Put this folder at `~/.claude/skills/street-scam/`.
2. Install Blender 4.2+ and the Scales Blender MCP (free, from the same drop page).
3. ffmpeg (with libass), git, and Python with `numpy scipy`.
4. `python3 fetch_avatars.py Male_Adult_14 Female_Adult_05` (the demo cast).

## Try the example
Draft size, written outside the kit folder (about 10 minutes on an Apple-silicon Mac):
```
O=/tmp/bracelet; mkdir -p $O
blender -b --factory-startup -P example/build_bracelet.py -- --save $O/bracelet.blend
blender -b $O/bracelet.blend -P blender/render_shots.py -- --out $O/shots --percent 25 --samples 8
cp example/edit.json example/words.json $O/
python3 cut.py build $O/edit.json --out $O/bracelet.mp4
```

Avatars: Microsoft Rocketbox (MIT licence), https://github.com/microsoft/Microsoft-Rocketbox
