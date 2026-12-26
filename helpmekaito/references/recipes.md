# Recipes

Ordered chains for goals that need more than one skill. Run the steps in order. Skip a step when its input does not exist or the user scoped it out, and say which you skipped.

In [God Mode](god-mode.md) the recipe is the build step: frame before step 1; review, test and fix before the first step that sends, publishes, merges or ships, or before the last approval, else after the last step.

Each step lists a tier for delegation. "Main" means keep it in the main session.

## Landing page from a brief

1. `landing-page` (or the matching page-type skill from [pages.md](domains/pages.md)): structure and sections. Main.
2. `copywriting`: the copy for each section. Main.
3. `frontend-design`: build it. Main.
4. `better-interface`: one ranked verdict, then fix the top findings. Hard tier if delegated.
5. `schema`: metadata and structured data. Standard tier.
6. `gstack` `/qa`: test it in a browser.

The Route line names these six in this order, `landing-page` first. Add one add-on at most, only when the brief calls for it, and drop step 5 to stay at six: `ogilvy` if the headline is the hard part, `visual-style-presets` if no visual direction was given, `seo-audit` in place of `schema` if the page already exists and ranks badly.

## Pricing page

1. `pricing-page`: plans, value metric, FAQ.
2. `copywriting`: plan names, feature lines, FAQ answers.
3. `frontend-design`: build it.
4. `better-interface`, then `schema` for FAQ and product schema.

## Polish an existing interface

1. `better-interface`: the ranked verdict across disciplines. Hard tier.
2. `impeccable`: the polish pass on the top findings. Main.
3. `break-ui`: worst-case data. Standard tier.
4. `mobile-native`: only if it is a web app used on phones.

## Motion pass on an existing app

1. `remove-animations`: cut what should not move. Do this first.
2. `find-animation-opportunities`: where motion would help. Read-only. Standard tier.
3. `improve-animations`: prioritized plans for what exists. Read-only. Hard tier.
4. `animate`, `choreograph` or `gestures`: execute the plans. Standard tier, one agent per plan.
5. `animation-performance`: only if something drops frames.

## Page that does not convert

1. `cro`: diagnose.
2. `copy-editing`: tighten the copy the diagnosis flagged.
3. `analytics`: make the change measurable.

## SEO page set

1. `content-strategy`: which pages and why. Main.
2. `programmatic-seo` or `competitors`: the template. Main.
3. Page fill from data. Light tier, in parallel.
4. `schema`, then `stop-slop` on a sample. Standard tier.

## Product video

1. `stageshow`: faux product UI, if the real UI cannot be shown.
2. `hyperframes`, plus one adapter from [video.md](domains/video.md).
3. `hyperframes-media`: voiceover and captions.
4. `hyperframes-cli`: lint, preview, render.

For a video of an existing site, replace steps 1 and 2 with `website-to-hyperframes`.

## Local Reel

A Reel, Short or vertical ad made on this Mac from one project folder ([contract](../../studio/video-script/references/contract.md)). Run it in three stages. Each stage is its own task, often its own session, so the six-skill cap counts per stage. For an owner, resolve it with `business` first in every stage. Heavy steps run one model at a time; run them in the background and wait.

Stage 1, plan:

1. `video-script`: brief, research, hooks, the script and its lint. Stop for the user's yes after the brief, the hooks (they pick 1 of 3), and the script. Main. Hook judging may go to subagents at standard tier.
2. `art-direction`: `look.json`, the look board and the character and product sheets. Show the board before any still. Main.
3. `video-script`: the shot list, then gate 4. Then `video-script lines` writes the voiceover lines. Main.
4. `voiceover --project`: the voice and word timings. Background.
5. `video-script retime`, then `video-script lint` on the measured audio. Main.

Stage 2, shots, per shot:

1. `keyframes takes`, then `shot-judge still --all`. Keep the best take; on no pass, `shot-judge retry-plan`, three rounds at most.
2. `keyframes finish` on the judged take.
3. For a shot that needs motion: `local-video takes`, then `shot-judge clip --all`. Offer a parallax or Ken Burns move on the still first (`local-video takes --backend parallax`, else `--backend kenburns`).
4. `local-video trim`, `local-video sound`, then `local-video upscale` on clips the judge marked ship.
5. The person looks at each shot and approves it with `shot-judge gate --shot <id> --verdict ship`. Main.

Stage 3, finish and publish:

1. `music --project`: bed takes; the person picks one with `--take`.
2. `captions render --project`: word-timed captions in the brand look.
3. `reel-assemble --project`: `out/final-N.mp4` and `out/edl.json`. It refuses while any shot is not approved.
4. `shot-judge final`, then the person's verdict with `shot-judge gate`. Do not record a verdict the person did not give.
5. Publish with the AI label: `instagram-publish` or `social-publish` with `--project <dir>`, which reads `ai_label` from `receipt.json` and sets the AI disclosure. The founder approves the exact payload first.

## Launch

A product launch or a campaign with several posts, run from one campaign folder ([contract](../../campaign/campaign/references/contract.md)). `campaign status` names the next stage, its skill, the one file it reads and the one it writes. Each stage is its own task, in a subagent or a fresh session, so the six-skill cap counts per stage and no stage carries another's context. For an owner, resolve it with `business` first in every stage.

1. `campaign init`. Main.
2. `pmf-research`: one collector per subagent, in parallel, each with web search. Standard tier. Then `audience`: the card. Main.
3. `marketing-brief`: `brief.md`. Stop for the person's yes on positioning (gate 1). Main.
4. `trend-scan`: sourced, dated rows. Standard tier, searches in one batch.
5. `launch` or `marketing-plan`: `plan.md` and `calendar.csv`, then `campaign post add` per row. Main.
6. Per post, in parallel: `format-pick`, then `video-script` for video or `copywriting` or `social` for the rest, then `stop-slop`. Standard tier. Stop for the person's yes on the plan and scripts (gate 2).
7. Per post: `render-flow` for an engine video (Engine video below), `post-kit` for carousels, quote cards, stories and text. Heavy renders run one at a time.
8. Stop for the person's yes on the final assets (gate 3). Publish each post through `business` with `instagram-publish` or `social-publish`; the founder approves the exact payload.
9. `marketing-retro`, with real numbers in `ledger.md`. Do not invent metrics.

## Engine video

A video drawn by a rendering engine, with no video model. `render-flow status` names the next stage.

1. `video-script`: brief, hooks, script, lint, lines. Main.
2. `voiceover`, then `video-script retime`: scenes are timed to the measured voice.
3. `render-flow pick` (or `format-pick` inside a campaign), then the storyboard. Main.
4. Scene build: write the kit's story file by that kit's own skill, one kit only.
5. `render-flow render --draft`, `shot-judge` on the draft, fix, then the full render. Background.
6. `music`, `captions`, `render-flow finish`, `shot-judge final`, then the person's verdict.

## Research project

1. `brainstorming-research`: question, method and scope into an approved design doc. Main.
2. `writing-research-plan`: the plan with hypothesis, tasks and checks. Main. Use `scaffold-research-project` first if there is no project folder yet.
3. `literature-review`: the graded source guide and BibTeX. Standard tier for the database searches.
4. `acquire-sources`, then `ingest-source` per source: PDFs on disk, then source pages. Standard tier, one agent per source. Run `wiki-lint` after the round.
5. `drafting-manuscript`: the argument first, then one section at a time. Main.
6. `requesting-peer-review`: constructive, then adversarial. Hard tier, fresh context per reviewer.

`executing-research-plan` can run steps 4 and 5 from the plan. Each step is its own task, often its own session, so the six-skill cap counts per step.

## Ship a change safely

1. `adversarial-review`: try to break the diff. Hard tier, with a second opinion from a different vendor when one is available.
2. `interface-review`: only if the change touches UI. User-invoked: suggest it.
3. `gstack` `/qa`, then `/gstack-ship`.

## Monday brief

Resolve the owner with `business` and run `kaito-today.mjs brief --owner <id>`. Review overdue follow-ups, invoice balances and approvals in the owner's timezone. See the [today queue](../../ops/business/references/today.md).

## Campaign

The [Lumen Tea sample](../../docs/samples/campaign-lumen-tea.md) shows the brief and channel drafts.

1. Resolve the owner and read its brand, audience, offers and channel context. Use `marketing-plan` to set the brief, goal, audience, message, channels, budget and measures. Record assumptions and evidence needed for claims.
2. Use `copywriting`, `ad-creative` and `social` to draft channel assets. If needed, use keyframes for stills and voiceover for audio when those studio skills are available. Check claims and fit against the brief.
3. Propose each exact payload through the business ledger. The founder approves the owner, account, action and exact content before the appropriate channel publisher sends it. Do not publish without approval; reconcile uncertain outcomes before retrying.
4. After the campaign, compare actual results with the brief and record what to keep, change and test next. Do not invent metrics.
