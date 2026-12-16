# Explainer Reel Studio: one Claude prompt that makes a lecture-style explainer reel

Claude researches, writes, voices and renders a 45 to 60 second vertical explainer that teaches one usable thing. It's ready for Reels, Shorts, TikTok and X.

What you see:
- a cartoon teacher bottom right who talks the whole time, lip-synced, and points at each new step;
- slide-like titles, cards, a typing terminal, rolling numbers and red stamps, each landing on the word that's spoken;
- captions that build word by word at the top;
- a last frame that matches the first, so it loops.

Every frame is built in code. There are no AI images, no AI video and no cloned voices.

Format based on @finnardley's public prompt (x.com/finnardley/status/2116010421740007894), adjusted and tested.

Latest version: https://theoardley.com/r/explainer-reel-studio/

## What you need

A Claude subscription (Claude Code comes with Pro and Max). Nothing else: no other accounts, no API keys and no paid tools.

Claude installs the free tools itself, all inside the project folder:
- Python packages and a free voice model that runs on your own computer (Kokoro, about 490 MB with the word-timing model, downloaded once);
- Playwright and GSAP from npm;
- ffmpeg through a Python package;
- Google Fonts;
- sound effects and an instrumental music bed from Mixkit, downloaded to your computer under Mixkit's free licence.

It renders on the CPU, using the Edge or Chrome you already have.

## Make a video

1. Make an empty folder and save `explainer_prompt.md` in it as `CLAUDE.md`.
2. Open Claude Code in that folder and say **"make a reel"**.
3. Give it a topic, or say "you pick".
4. Claude checks the facts live and shows you the script and its sources. Then it shows key stills. Answer "go", or give notes.
5. Claude renders, mixes and runs its checks:
   - every number on screen lands when it's spoken;
   - nothing sits still for more than about 2 seconds;
   - loudness is about -14.5 LUFS.
6. **You get:**
   - `out/<name>.mp4` (9:16);
   - `out/<name>_x78.mp4` (7:8 for X, with plain black side bars);
   - a cover image;
   - the check report.

**How long it takes:** in our fresh-session tests, about 20 to 35 minutes from an empty folder, with Claude working on its own. Setup took about 2 minutes, research and script about 5, and the render 2 to 4 minutes.

## What's in this download

- `explainer_prompt.md`: the one-paste guide. The tested kit is inside it and unpacks itself.
- `rater/`: a blind rater that tells you plainly whether a reel is GOOD or ASS, on 8 rows from hook to pacing. See `rater/HOWTO.md`.
- `examples/claude_skills_story.json`: the story file of the reel this guide made on Claude skills, rated GOOD 65/80 by a fresh Claude session that hadn't seen how it was made. The video is on the page you downloaded this from.

## Tested

Fresh Claude sessions, each starting from an empty folder with only this file, picked their own topics:
- **Instagram Trial Reels:** rendered first try, then rated ASS on the hook alone. That's why the guide now makes the first line carry a number.
- **Claude's Message Batches API:** rendered first try and rated GOOD 68/80.

Four more reels made with it rated GOOD 65 to 71 out of 80.
