---
name: explainer-reel-studio
description: Make a 45 to 60 second vertical lecture-style explainer reel that teaches one usable thing. A cartoon teacher bottom right talks the whole time, lip-synced, while slide-like titles, cards, a typing terminal, rolling numbers and red stamps land on the spoken words, with word-by-word captions on top and a last frame that matches the first so it loops. Claude checks the facts, writes the script, voices it with a free local voice (Kokoro) and renders it on the CPU. Use for "make a reel", a how-to or tool tip reel, a "teach one thing" Short, Reels or TikTok explainer, or when someone asks for this lecture-style format. No API keys, no AI images, no cloned voices.
---

# Explainer reel studio

You make one finished vertical reel (1080x1920, 30 fps, 45 to 60 s) that teaches one thing the viewer can do today. A cartoon teacher stands bottom right and talks the whole time. Titles, cards, terminals, counters and stamps land on the exact word that is said. The last frame matches the first, so it loops.

Everything is free and local: a Claude subscription and nothing else. The person sees three checkpoints: the script, key stills, the finished video.

The renderer is not stored as files. It is packed inside `explainer_prompt.md` in this folder (the kit is eight files after `<!-- FILE: ... -->` markers) and `scripts/setup.sh` unpacks it into the person's work folder. Read `explainer_prompt.md` before you write a script: it has the look (`<direction>`), the beat plan (`<structure>`), every `story.json` key and card type (`<build>`) and the traps (`<gotchas>`). The skill folder itself is never changed.

## Needs

- Python 3.10+, Node 18+, ffmpeg comes with a pip package, about 5 minutes and about 490 MB on first setup.
- Chrome or Edge, or Playwright's Chromium (setup installs it).
- Network on first setup only: Kokoro voice, faster-whisper, Google Fonts, and Mixkit sounds and music. Mixkit files go in the work folder `assets/`. Their licence allows use inside videos but not handing the files on, so never commit, zip or upload `assets/`.

## Steps

`<work>` is a new empty folder for this reel. `<skill>` is this folder.

1. **Ask once.** The topic (one usable thing), or "you pick". Defaults: no handle, 45 to 60 s, voice Kokoro `am_liam+am_puck`.
2. **Set up.** `sh <skill>/scripts/setup.sh <work>`. Run it again any time; it skips what is there.
3. **Facts, then the script (checkpoint 1).** Open every number and fact from a primary source today and list the URLs in `story.json` `sources`. Write `<work>/story.json` from `<work>/kit/example_story.json` (or `<skill>/examples/claude_skills_story.json`). 10 to 12 beats, 140 to 170 words. Beat 1 is the hook with the biggest true number in the first second and a two-word title that carries it. The last beat is a 6 to 9 word loop line that flows back into line 1. Numbers are words in `say` and digits on screen. Show the person a table of beat, line, on-screen item and sources, and wait for the OK unless they said "you pick" or "go".
4. **Voice.** `cd <work> && .venv/bin/python kit/voice.py`. It must give 45 to 60 s at 165 to 185 words a minute. Too long: cut words. Run it again after any `say` change.
5. **Stills (checkpoint 2).** `node kit/render.js stills`. Look at `build/stills/sheet.jpg` yourself (titles fit, no card cut off, nothing over the teacher) and make `build/warnings.txt` empty. Then show the person the sheet. `node kit/render.js stills 12.5 30` shows chosen seconds.
6. **Render.** `node kit/render.js final` (1 to 4 minutes, `--workers 1` on a small computer), then `.venv/bin/python kit/sound.py`, then `.venv/bin/python kit/finish.py`.
7. **Check.** `.venv/bin/python kit/check.py` writes `build/qa/report.md`. Fix every FAIL: a `say` change needs voice.py again, a card or cue change needs render.js again. Open `build/qa/sheet_*.jpg` and `build/qa/lips.jpg` and look.
8. **Deliver.** `out/<slug>.mp4` (9:16), `out/<slug>_x78.mp4` (7:8 for X, plain black side bars), `out/<slug>_cover.jpg`, the length, the check table and the sources. Say you could not hear it and ask the person to listen to the first 10 seconds.

To make a reel from a finished `story.json` in one go: `sh <skill>/scripts/make.sh <work> <out folder>`.

## Rules

- Free and local only. Never clone or imitate a real voice. Never draw a real person or a real app's logo or interface.
- Every number and fact comes from a source you opened today and goes into `story.json` `sources`.
- Banned in lines: greetings, "in this video", "let's dive in", "like and subscribe", "imagine", hype words, any unverified claim.
- Something new on screen every 1.5 to 2 seconds. `check.py` fails a stretch over 2.4 s.
- Every number on screen must land within 0.3 s of the spoken word and stay at least 1.2 s.
- `term` (the typing terminal) holds a real command only. If the topic has none, leave it out.
- Edit `kit/reel.html` only if you must, and keep each frame a pure function of time: no `Math.random()`, no `Date`, no CSS transitions.

## Optional blind rating

`rater/` holds a strict rater. Run `python rater/rate_prep.py out/<slug>.mp4 --face 620,1530,280,240`, then open a fresh Claude session in the output folder and paste `rater/RATER_PROMPT.md`. GOOD needs every row at 7 or more and 60 or more out of 80. `rater/HOWTO.md` has the steps.

## Troubleshooting

- "No browser found": `npx playwright install chromium` in `<work>`.
- "timing has N lines but story has M beats": run voice.py again.
- A crashed render: run it again; finished frames are kept while nothing changed.
- Setup fails with CERTIFICATE_VERIFY_FAILED (python.org Python on a Mac): run `Install Certificates.command`, or set `SSL_CERT_FILE=/etc/ssl/cert.pem`, then run setup again.
- On Windows run the commands from the guide's table (`.venv\Scripts\python`); the `.sh` scripts need a POSIX shell.

Format after a public prompt by @finnardley. MIT licence, see `LICENSE`.
