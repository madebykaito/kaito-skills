---
name: campaign
description: Runs a product launch or a marketing campaign from one folder, stage by stage, from product-market-fit research to published posts and a retro. Creates the folder, says which stage is next and which skill does it, checks each stage's output, and records the three approvals a person gives (positioning, plan and scripts, final assets). Use when the user wants to launch a product, plan and produce a campaign, make a batch of posts for a launch, or asks "what is next" on a campaign.
pillars: [entities, voice]
---

# campaign

One folder per launch. Each stage is a small task with one input and one output, so the work stays accurate and the context stays small. The layout and the stage table are in [references/contract.md](references/contract.md).

Script: `scripts/campaign.py` (Python 3, standard library). Every command takes `--campaign <dir>`. Exit codes: 0 ok, 1 error, 2 usage, 3 refused, 5 checked and failed.

## Start

For a brand the user runs, resolve the owner with `business` first and keep the folder under that owner's root. Then:

```bash
python3 scripts/campaign.py init --campaign <dir> --product "Lumen first flush" --owner lumen-tea --goal "launch list sign-ups"
```

## The loop

Repeat until the stage is `retro`:

1. `python3 scripts/campaign.py status --campaign <dir>`. It prints `stage`, `skill`, `reads`, `writes` and `why`.
2. Do that one stage with that skill. Give it the campaign path. It reads `brief.md` and the file in `reads`, and nothing from earlier stages.
3. Run the stage's check (below). Fix what it names. Then go back to step 1.

Run each stage as its own task: a subagent or a fresh session. Do not carry one stage's working notes into the next. A stage for several posts runs once per post, and independent posts can run in parallel.

| Stage | Skill | Check |
|---|---|---|
| pmf | `pmf-research`, one collector per task | its own `finding check` |
| audience | `audience` | `campaign.py audience check` |
| brief | `marketing-brief` | `campaign.py brief check` |
| trends | `trend-scan` | `campaign.py trends check` |
| plan | `launch` for a launch, `marketing-plan` for a campaign | `campaign.py calendar check` |
| script | `format-pick`, then `video-script` for video, `copywriting` or `social` for the rest, then `stop-slop` | `campaign.py post check <id>` |
| assets | `render-flow` for video, `post-kit` for carousels, images and text | `campaign.py post check <id>` |
| publish | `business`, then `instagram-publish` or `social-publish` | the publisher's own receipt |
| retro | `marketing-retro` | none |

After the plan stage, add one post per calendar row: `campaign.py post add --campaign <dir> --channel instagram --slug three-minute-steep --kind video --date 2026-01-12`.

A video may also use the cloud route (`higgsfield-generate`) or the Local Reel recipe when no render kit fits. Say which and why in `post.json` `format.why`.

## The three gates

The loop stops three times. Show the person exactly what they approve, then record their answer.

| Gate | Show | Record |
|---|---|---|
| positioning | `brief.md` and `audience.md` | `campaign.py gate positioning --verdict yes` |
| plan | `plan.md`, the calendar and every post's hook and script | `campaign.py gate plan --verdict yes` |
| assets | every file in each post's `out/` | `campaign.py gate assets --verdict yes` |

- Only the person passes a gate. Never record a verdict they did not give in this conversation.
- A `no` takes `--note "<what to change>"` and reopens the later gates. Fix the stage the note names and come back.
- A gate is refused (exit 3) until the stages before it pass their checks.
- Publishing is separate. Each post still needs the founder's approval of the exact payload through `business`.

## Quality rules

- One buyer, one message, one action per campaign. A second buyer is a second campaign.
- Every fact in `brief.md` has a source link, `(owner record)` or `(unverified)`. An unverified fact is never used as proof.
- Hooks and copy use the buyer's own words from `audience.md`. Run `stop-slop` on every script and caption.
- A post names the trend row and the format it uses, and says why that format fits this buyer.
- Record results in `ledger.md` with `campaign.py ledger add`, each number with the link it was read from. Never estimate a result.
