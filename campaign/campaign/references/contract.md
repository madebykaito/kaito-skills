# Campaign folder contract

One launch or campaign lives in one folder. Every script takes `--campaign <dir>`. `campaign`, `pmf-research`, `audience`, `trend-scan`, `format-pick`, `post-kit` and `render-flow` follow this file. Change a name here first, then in every skill.

| Path | Written by | Holds |
|---|---|---|
| `campaign.json` | `campaign` | Product, owner, goal, the collectors PMF must run, and the three gates |
| `brief.md` | the agent, checked by `campaign brief check` | The one-page card: product, buyer, problem, message, proof, action, never say. 2,000 bytes at most |
| `pmf/pmf-skill.yaml`, `pmf/pmf-<product>/` | `pmf-research` | The PMF config and the generated research skill |
| `pmf/findings/<collector>-<date>.json` | `pmf-research` | One finding per collector run, every claim with a source and date |
| `audience.md` | `audience` | The audience card, built only from the findings. 6,000 bytes at most |
| `trends/<date>.json` | `trend-scan` | Trend rows with sources and dates. Stale after 7 days |
| `plan.md`, `calendar.csv` | `launch`, `marketing-plan` | The plan, and one calendar row per post: `date,channel,kind,slug,goal` |
| `posts/<nn>-<channel>-<slug>/post.json` | `campaign post add`, then each stage | One post: kind, status, trend, format, hook, caption, cta, hashtags, out |
| `posts/<id>/script.md` | the agent | The script. A thread separates its parts with a line of `---` |
| `posts/<id>/work/` | `render-flow`, `post-kit` | Working files. For a video this is a Reel project folder ([contract](../../../studio/video-script/references/contract.md)) |
| `posts/<id>/out/` | `render-flow`, `post-kit` | The files to publish and `caption.txt` |
| `assets/brand/look.json` | the agent, from the owner's brand | `bg`, `ink`, `accent`, `muted` as hex colours, `font`, `font_small` |
| `ledger.md` | `campaign ledger add` | What shipped and what happened, each number with its source |

## Stages

`campaign status` prints the stage that is next, the skill that does it, the one file it reads and the one it writes.

| Stage | Skill | Reads | Writes |
|---|---|---|---|
| pmf | `pmf-research` | `pmf/pmf-skill.yaml` | `pmf/findings/` |
| audience | `audience` | `pmf/findings/` | `audience.md` |
| brief | `marketing-brief` | `audience.md` | `brief.md` |
| gate: positioning | the person | `brief.md`, `audience.md` | `campaign.json` |
| trends | `trend-scan` | `brief.md` | `trends/<date>.json` |
| plan | `launch` or `marketing-plan` | `brief.md`, the newest trends file | `plan.md`, `calendar.csv` |
| script | `format-pick`, then `video-script`, `copywriting` or `social` | `brief.md`, one `post.json` | that post's `post.json` and `script.md` |
| gate: plan | the person | `plan.md`, `calendar.csv`, the scripts | `campaign.json` |
| assets | `render-flow` for video, `post-kit` for the rest | one post folder | that post's `out/` |
| gate: assets | the person | every `out/` | `campaign.json` |
| publish | `business` and a channel publisher | one post's `out/` | `ledger.md` |
| retro | `marketing-retro` | `ledger.md` | `ledger.md` |

## Rules

- A stage reads `brief.md` and its one input. It does not read the files of earlier stages. Anything a later stage needs goes into `brief.md` or the stage's own output.
- Each stage is its own task. Run a stage in a fresh session or a subagent, and hand it the campaign path, not pasted content.
- A claim carries its source link and the date it was read, or it is marked `(unverified)` and is not used as proof.
- Customer language is quoted word for word. It is not rewritten into marketing language.
- A trending clip, song or post is a reference for structure, pacing and tempo. It is never copied into an output.
- Only a person passes a gate. An agent never records a verdict the person did not give in this conversation.
- Nothing is published from this folder without the founder's approval of the exact payload ([business](../../../ops/business/SKILL.md)).

## `post.json`

```json
{
  "version": 1,
  "id": "01-instagram-three-minute-steep",
  "channel": "instagram",
  "kind": "video",
  "date": "2026-01-12",
  "status": "scripted",
  "trend": "pov-desk-ritual",
  "format": {"kit": "perfect-loop", "engine": "canvas", "bundle": "render-2d", "why": "A calm loop matches the quiet-ritual message and the buyer watches with sound off."},
  "hook": "Your tea is not weak. You are rushing it.",
  "caption": "Three minutes. That is all a first flush asks for.",
  "cta": "Join the launch list",
  "hashtags": ["darjeeling", "looseleaf"],
  "out": ["out/final.mp4", "out/caption.txt"]
}
```

`kind` is `video`, `carousel`, `image`, `text` or `thread`. `status` moves through `planned`, `scripted`, `made`, `approved`, `published`.

## `trends/<date>.json`

```json
{
  "scanned": "2026-01-05",
  "rows": [
    {
      "id": "pov-desk-ritual",
      "kind": "format",
      "platform": "instagram",
      "what": "POV desk ritual: one fixed overhead shot, hands only, a 3-step routine, text on beat",
      "why_it_works": "The viewer finishes the routine in their head, so they watch to the last step.",
      "metric": {"value": 2400000, "what": "views on the top example"},
      "sources": [{"url": "https://example.com/a", "seen": "2026-01-05"}, {"url": "https://example.com/b", "seen": "2026-01-05"}],
      "evidence": "verified",
      "use": "reference"
    }
  ]
}
```

`kind` is `format`, `hook`, `sound`, `hashtag` or `topic`. `verified` needs two sources and a metric read from one of them. One source is `unverified`.
