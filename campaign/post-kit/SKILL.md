---
name: post-kit
description: Makes the posts that are not video, with no image model: carousels, quote cards, story slides, text posts and threads, plus the caption and hashtags file for any post. Slides are HTML drawn by a headless browser at the channel's exact pixel size in the brand's colours and type. Checks slide length, the hook on slide one, the call to action, caption length per channel and hashtag count. Use when the user wants a carousel, a quote card, a story, a LinkedIn or X post, a thread, or captions for a batch of posts.
pillars: [entities, voice]
---

# post-kit

Posts made from words and layout. Text is exact, colours are the brand's, and a rerun gives the same file.

Input: one post folder, `<campaign>/posts/<id>/`, with `post.json` scripted (hook, caption, cta, format). Output: that post's `out/`. Layout: [campaign contract](../campaign/references/contract.md).

Script: `scripts/postkit.py` (Python 3, standard library). It needs a Chromium-family browser for slides (Chrome, Chromium, Brave or Edge, or `CHROME_BIN`). Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 4 browser not found, 5 checked and failed.

## Slides: carousel, quote card, story

1. Write `work/slides.json`:

```json
{
  "template": "carousel",
  "lang": "en",
  "slides": [
    {"kicker": "First flush", "title": "Your tea is not weak. You are rushing it.", "body": "", "note": ""},
    {"kicker": "Step 1", "title": "Water just off the boil", "body": "Wait a minute after the kettle clicks. Boiling water flattens a first flush.", "note": ""},
    {"kicker": "", "title": "Three minutes. Then pour.", "body": "", "note": "Join the launch list"}
  ]
}
```

2. `python3 scripts/postkit.py check --post <dir>/posts/<id>`, then `render --post <dir>/posts/<id>`.

It writes `out/slide-01.png` and so on, `out/caption.txt`, lists them in `post.json` and sets the status to `made`. A second render is refused until `--redo`, which moves the old `out/` aside.

| Template | Size | Slides |
|---|---|---|
| `carousel` | 1080 x 1350 | 2 to 10 |
| `quote` | 1080 x 1080 | 1 |
| `story` | 1080 x 1920 | 1 to 5 |

Colours and fonts come from `<campaign>/assets/brand/look.json` (`bg`, `ink`, `accent`, `muted`, `font`, `font_small`). Fill it from the owner's brand file before the first render. Without it the defaults are a warm paper, a near-black ink and one accent.

## Text and threads

- A text post is `post.json` `caption` alone. A thread is `script.md` with a line of `---` between parts.
- `python3 scripts/postkit.py text --post <dir>/posts/<id>` checks each part against the channel's limit and writes `out/thread.txt` and `out/caption.txt`.

## Writing rules the check enforces

- Slide 1 carries the post's hook word for word. The last carousel slide carries the call to action word for word.
- A title is 14 words at most, a body 40, a kicker 6. One idea per slide.
- The caption with hashtags fits the channel: X 280, Bluesky 300, Threads 500, Instagram and TikTok 2,200, LinkedIn 3,000.
- Five hashtags at most, each one word.

## Rules the check cannot enforce

- Write from `brief.md` and the post's script. Use the buyer's words from the brief. Run `stop-slop` on the slides and the caption before rendering.
- A carousel earns the swipe: slide 1 opens a question, each slide answers part of it, the last slide pays it off.
- Every fact on a slide is in the brief's proof list. Nothing unverified goes on a slide.
- Look at the rendered slides before reporting. Check for a word left alone on a last line and for text that touches an edge.
- A slide that needs a photo or an illustration gets it from `keyframes` or `higgsfield-generate` first. This skill does not draw pictures.
