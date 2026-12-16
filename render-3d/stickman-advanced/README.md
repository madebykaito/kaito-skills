# stickman-advanced: stick-figure story Shorts with Claude, the advanced kit v3, free

## What you get
- **`CLAUDE.md`:** the guide. Open Claude Code in this folder and it makes one finished 55 to 66 s vertical story Short, in the style of the stick-figure history and "what if" Shorts that pull millions of views per video:
  - flat cartoon people with drawn costumes and hands, inside full 3D sets;
  - walls, floors and roofs covered with hand-painted texture sheets, and drawn props, trees, windows, doors and animals;
  - a film camera built from a frame-by-frame study of top Shorts in the format: a very wide lens close to the people, moves that snap and then creep, and soft dissolves while the camera keeps moving;
  - a lively narrator, 1 to 3 words of caption at a time, and a finish grade.
- **`kit/`:** the Blender kit in Python, the free voice, the asset downloader, the render, finish and check scripts, and the art pack: 129 pictures in `kit/art_v3b/`, with `SOURCES.md` listing the prompt behind each one.
- **`examples/shoemaker/`:** the worked example, "The Shoemaker Who Robbed a Town Hall" (1906): the script, every fact with its source, the cast and its drawn costumes, the word timing and the full scene.
- **`rater/`:** a blind rater (`RATER_PROMPT.md` + `rate_prep.py`). It scores any Short on 8 rows (hook, story, sets, people, motion, captions, voice and sound, pacing) and says GOOD or WEAK. The same files are in `kit/rater/`, which the guide uses.

## What the art pack covers
The pack was drawn once, for the example's world: a European town around 1900. Streets and squares, a town hall, a market, a barracks, a shooting range, a steam train, a fair, an office, a shop and a palace hall, with soldiers, a kaiser, a mayor and townsfolk to wear.

A new story in this look works when it happens in that world. For anything the pack doesn't have (a ship, a jungle, Rome, a modern street, a new costume), Claude builds it from shapes in code, which looks different from the drawings next to it, or you draw it yourself with an image tool of your own. Claude Code can't make new drawings.

## Setup
1. Unzip it and open Claude Code in the `stickman-advanced` folder (the one with `CLAUDE.md` in it).
2. Say: *"Make one video. You pick the story."* (or name one that fits the pack).
3. Claude does the rest:
   - finds or installs the free tools: a Python venv, Blender, the Kokoro voice, a timing model, a caption font, and CC0 textures and models;
   - picks a true story and checks every fact on the web into `story/sources.md`;
   - draws the cast and writes the script, the voice and the 3D scene;
   - looks at stills, then renders, captions and checks the video.

You need a **Claude subscription** (for Claude Code) and nothing else: no API keys, no accounts, no paid tools. The art pack is in the zip.
- 3D: Blender (EEVEE), headless. Made and tested on Blender 5.2.
- Narrator: Kokoro-82M, which runs on your PC.
- Word timing: faster-whisper.
- Captions: Nunito (OFL).
- Textures, skies and small props: Poly Haven and Kenney, both CC0, downloaded without an account. Without them the kit falls back to its own painted sky and skips those props.
- Music: none is generated. Drop your own free track in as `story/music.mp3` and it's mixed in under the voice.

## How long one video takes (RTX 3070)
| step | time |
|---|---|
| setup | once, mostly downloads (Blender, the voice, about 165 MB of textures and models) |
| story, fact check, script, cast, voice | about 15 to 30 min |
| scene + still checks (Claude writes and looks) | the example's scene is about 1,800 lines. Not timed on a fresh run yet |
| final render, 1080x1920, 1,880 frames | 96.7 min for the example's frames (about 3.1 s a frame), unattended |
| dissolve handles (184 frames rendered a second time) | 16.4 min |
| dissolves, grade, captions, sound, encode | about 12 min |

## Proof
See `PROOF.md`. In short:
- the example video was made with this kit, from the files in `examples/shoemaker/`;
- its story, script and voice come from a fresh run of the first version of this guide, and its picture was rebuilt on this kit;
- a fresh critic scored the final video 7 out of 10 against the best channel in the format (10 = can't tell them apart): the same tier at its lower edge on a phone scroll, with four sets one tier below. Version 2 got 5;
- no fresh Claude Code run has made a video from this guide alone yet, and no new story has been made in the art look.

## Credits
The style comes from the stick-figure story Shorts on YouTube. This is an independent rebuild with free tools: the characters, stories, scripts and code are our own, and no other channel's videos, characters or assets are included. The drawings in `kit/art_v3b/` were made for this kit with ChatGPT's image model, from the prompts in `kit/art_v3b/SOURCES.md`.
