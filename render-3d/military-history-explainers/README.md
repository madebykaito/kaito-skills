# military-history-explainers: 3D "how this old machine worked" Shorts with Claude, v1, free

Available at https://theoardley.com/r/military-history-explainers/

## What you get
- **`SKILL.md`:** the guide Claude Code follows. Name a historic machine and it builds **one** finished 60-75 second vertical explainer Short (`1080x1920`, `30 fps`, Blender EEVEE):
  - a bright cloudy sky over patchwork fields for the story shots, and a wooden workshop with the machine on a test stand for the "how it works" shots;
  - the working parts in orange, slowed down, with a green/red ring that shows when the path is clear;
  - narration with every word timed, heavy white captions with key words in orange or green, name-and-date pills, fast whip cuts;
  - a script shape that holds attention: a "you" hook, the problem, a first fix that fails, the clever fix in slow motion, one striking number, a two-line kicker.
- **`kit/`:** `setup.py`, `bkit.py` (all the 3D parts, made in code: planes, propellers, rotary engines, guns, cams, rings, sheds, fields, smoke, sparks, a keyed camera), `voice.py` (free voice + word timing), `render.py`, `runner.py`, `finish.py` (captions, pills, whips, sound, MP4), `check.py` (QC).
- **`examples/propeller_gun/`:** "The Gun That Waited For Its Propeller" (the 1915 synchronised machine gun): script, sources, plan and scene, ready to render.
- **`examples/mark1_tank/`:** "The Machine That Carried Its Own Bridge" (the 1916 Mark I tank and its rhomboid tracks), made by a fresh Claude session that had only this guide: script, sources, plan and scene.
- **`PROOF.md`:** the measured proof runs.

## Setup (free tools only)
You need a **Claude subscription** (for Claude Code), **Blender** (free, blender.org; tested on 5.2.3 LTS) and **Python 3.10+**. No keys, no accounts, no paid steps.

1. Unzip and open Claude Code in this folder (or copy the folder to `.claude/skills/military-history-explainers/` in any project).
2. Run once: `python kit/setup.py` (downloads a CC0 sky, the Montserrat font (OFL) and the free Kokoro voice, about 350 MB in all; `--offline` skips them and uses your computer's own).
3. Tell Claude Code: *"Make a military history explainer about how a trebuchet's counterweight worked."* or *"you pick"*.

## The worked example, by hand
```bash
python kit/setup.py
python kit/voice.py examples/propeller_gun                      # free voice + word timing (or --align-only with your own voice.wav)
python kit/render.py examples/propeller_gun --stills auto --preview   # one still per shot, seconds
python kit/render.py examples/propeller_gun                     # all frames (one Blender at a time)
python kit/finish.py examples/propeller_gun                     # captions, pills, whips, sound -> final.mp4
python kit/check.py examples/propeller_gun                      # QC + contact sheet
```

## Rules it keeps
History only, at encyclopedia level: how a machine worked and why it mattered, never how to build, make or change a weapon. No current wars. Every number sourced. All 3D geometry made in code (or CC0 with the licence checked). One render at a time, headless, no sound made in code.

## Credits
Independent rebuild of the 3D engineering-explainer Short style using free local tools and original geometry. Sky: Poly Haven "Kloofendal 48d Partly Cloudy (Pure Sky)", CC0. Font: Montserrat, SIL Open Font License. Voice: Kokoro (Apache-2.0) through kokoro-onnx. Word timing: faster-whisper (MIT).
