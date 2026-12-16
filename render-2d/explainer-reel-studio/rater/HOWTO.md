# Explainer reel rater: how to use it

The rater tells you plainly whether a short vertical explainer is GOOD or ASS. It scores 8 rows and gives the 3 fixes that would raise the score most. It costs nothing beyond the Claude subscription.

1. **Prepare the reel.** Run `python rate_prep.py my_reel.mp4`.
   - For a reel made with `explainer_prompt.md`, add `--face 620,1530,280,240` so it also cuts the presenter's mouth area for the lip-sync check.
   - It writes a `rate_my_reel/` folder with:
     - the first frame and a feed-size thumbnail;
     - the first 3 seconds;
     - contact sheets with a frame every 0.5 s;
     - the last 4 seconds;
     - the lip strips;
     - `metrics.md`: length, pace, cuts, still stretches, loudness, voice clarity and every word with its time.
   - It needs `pip install numpy imageio-ffmpeg faster-whisper`. Claude Code can install them for you.
2. **Listen to the first 10 seconds yourself.** Claude can't hear audio. Answer the voice check at the top of `RATER_PROMPT.md`: A for a person explaining, B for a robot.
3. **Rate it blind.** Open a fresh Claude Code session in that folder and paste `RATER_PROMPT.md`.

You get a score from 0 to 10 on each row:
- hook;
- lesson;
- look;
- motion;
- presenter and lip-sync;
- captions;
- voice and sound;
- pacing and structure.

You also get a total out of 80, the verdict, and the top 3 fixes. **GOOD** needs every row at 7 or more and a total of 60 or more.

**How we checked it** (2026-10-30). Fresh Claude sessions rated these reels from `rate_prep.py` output only, without knowing what they were:

| reel | total | verdict |
|---|---|---|
| a deliberately weak render (one title card, no presenter, no captions, a quiet voice that starts late) | 17 | ASS |
| four popular explainer shorts from other channels (0.9M to 5.2M views, and the reel this format is based on) | 42 to 60 | ASS (each missed on one or two rows: hook, captions, presenter or a usable lesson) |
| the four reels made with this guide | 65 to 71 | GOOD |
| fresh-session replications of the guide | 64 (ASS on the hook only), 68 GOOD | |

- The rater is strict on purpose. It rewards what this format needs: a number in the hook, a lesson you can use today, a presenter on screen and small synced captions. Big entertainment explainers lose points for trivia and for missing captions or a presenter, and the weak render scores near the floor.
