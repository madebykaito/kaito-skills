---
name: format-pick
description: Picks how one post gets made: the proven format it borrows its structure from, and the render kit, template or engine that produces it on this machine. Chooses among Blender, Three.js, canvas and Python render kits, slide and text templates, and cloud models, and records the choice with its reason. Use when the user asks which video style, format or engine fits a post, which render kit to use, or before scripting any post in a campaign.
pillars: [entities]
---

# format-pick

One post, one format, one reason. The format is chosen for the buyer and the message, not for what is easiest to render.

Input: `<campaign>/brief.md` and one `posts/<id>/post.json`. Output: the `format` and `trend` fields of that `post.json`. Layout: [campaign contract](../campaign/references/contract.md).

Script: `scripts/pick.py` (Python 3, standard library).

## Steps

1. Read `brief.md` and the post's `post.json` (channel, kind, date).
2. Pick the trend row this post rides, from the newest file in `trends/`. If none fits, the post stands on its own: leave `trend` empty.
3. Find a proven structure: `python3 scripts/pick.py seeds --q "<what the post shows>" --platform <channel>`. It prints a few matching formats with view counts. It never prints the whole list.
4. List what can make it here: `python3 scripts/pick.py kits --fits <tag>`. Tags are the `fits` words in the kit manifests, such as `explainer`, `story`, `ad`, `loop`, `history`, `science`, `comedy`.
5. Choose by the table below, then record it:

```bash
python3 scripts/pick.py record --post <dir>/posts/<id> --kit perfect-loop --trend pov-desk-ritual \
  --seed "Headspace" --why "A calm loop matches the quiet-ritual message and the buyer watches with sound off."
```

A post that is not a video records a template instead: `--template carousel`, `quote`, `story`, `text` or `thread`.

## Choosing

| The post needs | Use |
|---|---|
| An idea explained with diagrams, maps, numbers or a process | A `render-2d` kit |
| A world, a character story or a physical thing shown in depth | A `render-3d` kit |
| Real product screens | `stageshow`, then `hyperframes` (the Product video recipe) |
| A real person, a talking face or photoreal footage | A `render-cloud` kit or `higgsfield-generate`. Needs the owner's `cloud_ok` and an account: `pick.py kits --cloud`, then `record --cloud-ok` |
| A photoreal still or a short generated clip, made on this Mac | The Local Reel recipe (`keyframes`, `local-video`) |
| Steps, a list or a comparison that people save | `--template carousel` |
| One line worth sharing | `--template quote` |
| An argument in text | `--template thread` or `text` |

- Prefer an engine kit over a model. It is repeatable, free to rerun and has no AI look.
- Match the kit's `look` to the brand. A stickman kit does not suit a luxury brand, however well the format performs.
- Borrow the structure of a proven format: its opening beat, its pacing, its payoff. Never its characters, footage, name or sound.
- `--why` must name the buyer or the message. "It is trending" is not a reason.
- If no kit fits, say so and name the closest two. Do not force one.
