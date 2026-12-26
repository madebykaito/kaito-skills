# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [semver](https://semver.org).

## [Unreleased]

## [2.2.1] - 2026-12-27

God Mode for hard tasks. Run `./setup` again after upgrading.

### Added

- God Mode in helpmekaito: a workflow for work that has to be right. It frames the task with 3 to 5 pass/fail checks, compares three approaches, builds, has a stranger, an attacker and a fact-checker review the result, fixes what a judge accepts in up to three rounds, and reports what was caught, what could not be checked and how confident it is. Ask for God Mode and it always runs. It also starts on a complex task, even one with a single part. Simple tasks stay direct.
- It uses about four extra agents when the host has subagents, more when fixes need another review. Say "keep it simple" to skip it for a task.

### Changed

- The helpmekaito description fits the 1024 character limit of the Agent Skills specification.

## [2.2.0] - 2026-12-26

New engineering skills, and questions now get routed too. Run `./setup` again after upgrading.

### Added

- Two bundles adapted from pstack by Lauren Tan (`cursor/plugins`, MIT), converted from Cursor to Claude Code and Codex. `pstack` has `how`, `why`, `teach`, `architect`, `refactoring`, `typescript-best-practices`, `principles`, `figure-it-out`, `show-me-your-work`, `arena`, `swarm`, `ketchup`, `technical-writing`, `sharpen` and `reframe`. `pstack-verify` has `blast-radius`, `benchmark-checklist`, `hillclimb`, `forensics`, `visual-parity`, `prompt-eval`, `correct`, `no-prose`, `no-comments`, `statechart`, and the skills that create and maintain app and formal verification skills.
- `arena` and `swarm` start several agents, so they ask first unless you name them.

### Changed

- helpmekaito also picks a skill for questions that need digging ("how does this work", "why did we do this", "catch me up"), refactoring, docs and prompts. Short questions still get a direct answer.
- `adversarial-review` wants each finding proven by a run, `stop-slop` lists more AI tells, and `test-driven-development` says what to do when a bug has no cheap test. All three come from pstack.

## [2.1.3] - 2026-12-25

Upstream skill updates, including a gstack security fix. Run `./setup` again after upgrading.

### Added

- `motion/ui-research` from emilkowalski/skills: researches how the best products solve a UI question and ends in one recommendation. Routed in the `frontend` domain.

### Changed

- gstack 1.113.1.0 to 1.114.1.0. `/qa` and `/review` are much shorter, `/autoplan` ends in one approval step, and `/review --army` and `--deep` are gone. Its default Opus model is now Claude Opus 5.6, which needs 30-day data retention on the Claude API; zero-retention accounts can stay on 5.5 with `gstack-config set agent_model anthropic/claude-opus-5-5`. If you had a `/freeze` boundary set, run `/unfreeze` once.
- hyperframes 0.10.58 to 0.10.70. Local previews now need the Studio link that `hyperframes preview` prints. Fixes black frames at cuts and several failed renders.
- impeccable skill 4.13.19 to 4.13.20, engine 0.1.54 to 0.1.55.
- growth skills synced to marketingskills v2.14.65: updates to `cold-email` and `prospecting`.
- app-store-screenshots synced to upstream `4214aa6`: it continues existing projects, offers editor updates and scaffolds into a subfolder when the folder is not empty.
- motion skills synced to emilkowalski/skills `82d613b`: small text fixes and links to examples.

### Security

- gstack 1.114.1.0 includes an upstream security fix, and its `/careful`, `/freeze` and `/guard` refusals are always readable, so a refused command never runs.
- `semver` 7.8.5 to 7.8.6 in gstack and the app-store-screenshots template (clears a moderate advisory).

### Fixed

- `tools/route-eval.mjs` keeps the answer of a command that exits before reading its input. The routes test no longer fails at random on Linux.

## [2.1.2] - 2026-12-21

Upstream skill updates and dependency security fixes. Run `./setup` again after upgrading.

### Added

- Config `"native_memory": true` keeps Claude Code auto-memory on beside kaito memory. Setup then skips the import, puts back the value it turned off, and removes its `KAITO.md` pointers.
- `taste/taste-copywriting` from taste-skill 2.6.0: plain site and UI copy written in place. Routed in the `writing` domain.
- gstack's new `merge-queue` and `complexity-killer` skills, routed in the `engineering` domain.

### Changed

- gstack 1.111.0.0 to 1.113.1.0. Review rounds now continue while there is evidence instead of stopping at a fixed cap, `/autoplan` gets new flags, and the destructive-command guard blocks or asks when unsure. Kaito edits (pillars, no AI co-author trailer) are kept.
- impeccable skill 4.13.8 to 4.13.19, engine 0.1.42 to 0.1.54.
- hyperframes 0.10.40 to 0.10.58. Cloud upload limit is now 2 GB.
- `taste/design-taste-frontend` 2.5.1 to 2.6.0, an upstream rewrite with a short `SKILL.md`, new tools, fonts and exemplars. The folder grows from 39 MB to 120 MB. `validate-skills.mjs` now allows the nested guide files under a skill's folder (`subskills/*/SKILL.md`) to keep their own names.
- growth skills synced to marketingskills v2.14.64: `churn-prevention` drops the vacated FTC Click-to-Cancel rule, `competitors` drops FAQ schema advice, `copy-editing` uses placeholders instead of invented numbers.
- app-store-screenshots synced to upstream `ce4c9a6`: Tailwind 4, languages manager, export scopes, dark mode. HarmonyOS targets and MP4 export are gone upstream.
- `mflux` 0.24.0 to 0.25.0 for `studio/keyframes`. Without `--quantize`, mflux 0.25 picks a pre-quantized model sized to the Mac's memory.

### Security

- `puppeteer-core` 24.25.0 to 26.3.0 in `render-3d/couple-story` and `render-3d/in-this-town` (clears 9 high advisories each).
- `@google-analytics/data` 4 to 7 in `mkt-open-analytics/ai-traffic-tracking` (clears 5 moderate advisories).
- `next` 16.5.1 to 16.5.3 in the app-store-screenshots template.

### Fixed

- The telemetry test no longer fails after 2026-12-17: its `telemetry show` check runs on the test clock.

## [2.1.1] - 2026-12-16

Patch for 2.1.0: Grok Build hooks, a telemetry closeout fix and a memory fix. Run `./setup` again after upgrading.

### Added

- Grok Build hooks. `setup` writes `~/.grok/hooks/kaito.json` when `~/.grok` exists; `--no-hooks` and `--uninstall` remove it. `kaito-hook.mjs` reads Grok's camelCase payload. The Claude and Cursor hook files that Grok also runs do nothing under Grok, so an event is handled once.
- The Grok precedence block in `~/.grok/AGENTS.md` tells the agent to load kaito memory with `kaito-mem.sh where task`, because Grok ignores session-start hook output.

### Fixed

- `telemetry end` no longer fails for a task that loaded no skill. It records a direct route (`helpmekaito`, tier `session`) and ends it. A session whose routes are all ended exits 0 and records nothing.
- A correction no longer supersedes an entry that agrees with it. A negated entry counts as agreeing; plain facts and lessons it contradicts are still retired.
- `capture correction --replaces <id>` can name a fact.

## [2.1.0] - 2026-12-16

Kaito memory and rules now come first in every agent and folder, and the collection adds render kits, marketing skills and a go-to-market domain. Run `./setup` again after upgrading.

### Added

- Render kits in three bundles: `render-2d`, `render-3d` (Blender) and `render-cloud`. Each kit has a manifest and a proof command; `node tools/render-kits.mjs` runs them. All 27 engine kits pass on a 48 GB M5 Max. See `docs/verification-2.1.0.md`.
- `render-flow` chains script, voice, music and render into one video.
- Marketing skill bundles (`mkt-*`), a `campaign` bundle and `pmf-research`, with a new `go-to-market` routing domain. Overlapping upstream skills are merged; `docs/marketing-merges.md` lists them.

### Fixed

- A routed pillar load prints the core rules that the session hook cut.
- `render-kits proof` expands `$KIT_OUT` in `proof.out`. Four kits that rendered were reported as not found.

### Kaito memory comes first everywhere

- `setup` always puts a precedence block first in `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` and `~/.grok/AGENTS.md`: kaito memory and rules win any conflict. It replaces the old opt-in nudge. Cursor gets it from its session hook.
- `setup` turns off Claude Code auto-memory and copies its memory files into kaito memory once. `--uninstall` restores the setting.
- A `capture correction` that contradicts older facts retires them as superseded and is listed first. `--supersedes <id>` names one.
- In a folder of repos, `where` loads the memory of up to five child repos and the owner bound to the folder, instead of saying memory is off. `--task` picks the repos a task names.
- A Claude Code PreToolUse hook asks before an MCP write to a Sheets, Drive, Docs, Gmail or Linear target named archive, old, backup or "copy of", or one memory marks superseded.
- `helpmekaito` states the user's intent in one line before the route.
- README leads with the memory story.

## [2.0.1] - 2026-12-15

Skills are grouped into bundles, routing reads one more small index for the large families, Claude Code no longer lists every skill, and local skills are ranked by how they perform. Skill names and `/name` commands do not change. Run `./setup` again after upgrading.

### Changed

- About 130 single-skill folders moved into bundles (`motion`, `effects`, `hyperframes`, `research`, `growth`, `anthropic`, `taste`, `bora`, `superpowers`, `vercel`, `performance`, `studio`, `ops`). Eight skills stay at the top level and are listed in `tools/standalone.json`. The `animate`, `wiki` and `imagegen` bundles are folded into `motion`, `research` and `taste`.
- Each skill has a `domain` and a one-line `use` in its `bundle.json`. `node tools/build-catalog.mjs` writes the bundle indexes in `helpmekaito/references/bundles/`, the skill tables in `README.md` and the bundle rows in `THIRD_PARTY_LICENSES.md`; CI runs it with `--check`. To add a skill: add the folder, add its `bundle.json` entry, run the generator.
- `./setup` keeps a link `~/.kaito/store/<skill>` to `~/.kaito/store/<bundle>/<skill>`, so existing hook, scheduler and config paths such as `~/.kaito/store/business/scripts/kaito-owner.mjs` keep working. Setup and uninstall never touch a store folder they did not create.
- Claude Code no longer lists every skill. Setup sets `user-invocable-only` for each skill except `helpmekaito`, the hot list and skills with hooks, which stay listed. `/name` still runs a hidden skill, and the router loads it by path. Set `"listing": "names"` in `~/.kaito/config.json` and run `./setup` to list every skill by name again.
- The router reads at most three files for a task part: `helpmekaito/SKILL.md`, one domain table and one bundle index. Domain tables are capped at 15 rows; the `effects`, `growth` and `research` families are reached through their bundle index.
- `check-routes.sh` also fails on a skill with no route in its own domain, a skill routed from two tables with no overlap rule, a table over the cap and a link to a missing bundle.
- `tools/check-layout.mjs` checks that every top-level skill is a bundle or a standalone entry, and that every skill has a valid domain and a unique use line. The split-family allowlist is gone.
- Prompt capture also strips a quoted credential key that has a quoted value.

### Added

- Local skills take part in routing by domain. `kaito-project.sh record` reads the domain from a skill's frontmatter, `kaito-mem.sh skills domain <name> <domain>` sets it, and `where --skills --domain <d>` prints only that domain.
- `kaito-mem.sh skills stats` reports routed, done, partial, failed and abandoned counts per skill from the telemetry log.
- `where --skills` tags each local skill `ok`, `new` or `weak`. A skill is `weak` after at least 3 finished tasks with fewer than half done, and the router then stops preferring it over a store skill.
- `kaito-mem.sh skills promote <name>` proposes copying a local skill to `~/.kaito/local-skills` so it works in every repo. It runs a secret scan and copies only after `--apply` or `review apply`. `skills demote` removes one. Backup and restore include promoted skills.
- `tools/route-eval.mjs` checks how well a model picks a skill for 118 fixture prompts. It is manual and not part of CI.
- `tools/measure-route.mjs` counts the bundle index and prints the number of reads per route.

### Known limits

- A plugin installed from the old layout needs a reinstall.
- On Windows the store links are absolute junctions, so a relative link read through one can resolve outside the store.
- With skills hidden, Claude Code reaches a skill through `/helpmekaito`, a typed `/name` or the hot list.

## [2.0.0] - 2026-12-15

Memory now runs on seven pillar files. `helpmekaito` and every routed skill load the same pillars in Claude Code, Codex and Cursor, and the router itself costs about half the tokens it did in 1.8.1.

### Breaking

- `global.md` is retired. The first upgrade backs up the memory folder, moves its lines into `preferences.md` and `founder.md` and archives the file.
- The router loads memory with one command, `kaito-mem.sh pillars load`, in place of reading the handoff files and running `where` and `telemetry route` by hand. Custom prompts that read `handoff/` files one by one should call it too.
- `helpmekaito/references/learning.md` is merged into `references/memory.md`.

### Added

- Seven memory pillars in `handoff/` in the memory folder: `00-start-here`, `founder`, `preferences`, `state`, `entities`, `voice` and `prompt-log`. They ship as blank templates. Your content stays on your machine.
- `kaito-mem.sh pillars status|init|migrate|gaps|set|rm|confirm|state|load|export`. `load` prints only the sections a task needs inside a byte budget (8000 by default, `pillars.budget.*`). `export` prints one Markdown bundle to paste into a web chat app.
- Skills name the optional pillars they need with a `pillars:` line in their frontmatter. `tools/check-pillars.mjs` checks the catalog.
- Setup makes the seven pillars from templates on a fresh install and ends with one line: the first session fills them with one short interview. On an upgrade it adds missing pillars, backs up memory and moves older ones to the current layout. It never overwrites a pillar. `kaito-self.sh upgrade` runs the same steps and relays what they did, and `kaito-self.sh pillars` runs them alone.
- `kaito-mem.sh backup [--label]` copies the whole memory folder to a dated folder beside it, and `restore <date|path>` puts it back.
- Local telemetry in `~/.kaito/telemetry/routes.jsonl`: the skill and model tier picked, the pillar sections loaded, the outcome, retries and token counts for each routed task. `kaito-mem.sh telemetry route|end|show`. It never leaves the machine.
- Prompt capture, off until you say yes. Setup asks once in a terminal, `--capture on|off` answers for scripted runs, and `kaito-mem.sh capture on|off|status` changes it later. Captured prompts have keys, tokens and passwords replaced by `[redacted]` and are dropped after 90 days.
- A weekly review: `kaito-mem.sh review due|run|propose|list|show|apply|reject` reads the log and the captured prompts and proposes a routing fix, a pillar line, a skill or a rule. Nothing is applied without `review apply <id>`.
- Cursor: setup links `helpmekaito` and the hot list into `~/.cursor/skills` and adds the kaito hooks to `~/.cursor/hooks.json` when `~/.cursor` exists. Uninstall removes both and keeps your own entries.
- The router plans execution for a task: model tier, chain or parallel, recorded with the route.
- `kaito-voice.py` with no `--owner` writes your own email habits into the voice pillar as an inferred line. With an owner it works as before.
- `tools/measure-route.mjs` measures the router's token overhead for sample tasks against a git ref.

### Changed

- `helpmekaito/SKILL.md` is half its size (13,096 to about 6,500 bytes). Router overhead on three sample tasks fell from about 8,500 to 9,100 tokens to about 4,300 to 4,800.
- The SessionStart hook prints the core sections of `preferences.md`, so your rules reach every session, routed or not. `pillars load --core preferences` prints them, and `pillars load --after-hook` leaves them out of the routed load.
- Usage rows carry the session id, so a task's token count covers only its own session. Host detection checks Cursor and Codex before Claude Code.
- `business` says where each fact lives: one short block per business in `entities.md`, brand voice, ICP and offers only in the owner folder, and your own voice in the voice pillar.
- README: sections on the memory pillars, prompt capture, telemetry and the weekly review, and two known limits.

### Fixed

- `pillars migrate` no longer rewrites pillars that are already on the current layout.
- `pillars set --replace` and `pillars rm` match a line exactly.
- Prompt capture skips harness notices such as task notifications and system reminders.

## [1.8.1] - 2026-12-13

A local Reel pipeline. One project folder, shared by every Reel skill, follows `video-script/references/contract.md`.

### Added

- `video-script` writes the brief, research, hooks, script and shot list for a Reel, with four gates for the user's yes. Its script runs the lint (SCR-1 to SCR-19) into `judge/script.json`, scores hooks from order-swapped pairwise judging, writes `lines.json` for `voiceover` and retimes shots to the real audio.
- `art-direction` writes and checks `look.json`, prints each shot's prompt block, renders a look board with headless Chrome and registers character and product sheets.
- `shot-judge` judges still takes, clip takes and the final cut with ffmpeg checks, OCR, a local mlx-vlm vision model and an InsightFace face check. It writes judge files, contact sheets and `receipt.json`, plans retries, and has `doctor` and `calibrate`. A person approves each shot with `gate --shot` before assembly and the final with `gate`.
- `stop-slop/kaito-media.md`, a Kaito addition to the vendored `stop-slop`: checks for spoken scripts, on-screen text and generated media in Reels.
- The router maps the three new skills, makes `reel-assemble` reachable from the media and video domains and adds a Local Reel recipe in three stages.
- Six Anthropic skills from `anthropics/skills`: `canvas-design` (posters and art as PNG or PDF, with a subset of its open fonts), `algorithmic-art` (seeded p5.js art), `mcp-builder` (build and evaluate MCP servers), `theme-factory` (themes for slides, docs and pages), `internal-comms` (status reports, updates, FAQs) and `slack-gif-creator` (GIFs sized for Slack). The router maps each one.

### Changed

- `keyframes` works on a Reel project: `takes` with a contact sheet, `finish` on the judged take, `prompt`, `edit`, `train-lora`, `doctor` and `models`. Shots route to Z-Image Turbo, FLUX 3 Image Klein, Qwen-Image-2.1 or Krea 2 through mflux, now pinned at 0.24.0. Prompts follow each model's style and lose words that give the AI look.
- `local-video` adds the backends `ltx-mlx`, `h3` (ComfyUI), `h3-mlx`, `h3-metal`, `parallax` (DepthFlow) and `kenburns`, and the project commands `takes`, `trim`, `lipsync`, `sound`, `upscale` (SeedVR2 7B by default, 3B with `--model 3b`), `doctor`, `bench` and `prompt`. Memory is checked before a model loads.
- `voiceover` adds Maya2, rumik-oss and Chatterbox through mlx-audio, word timings from Qwen3-ForcedAligner or whisper.cpp, measured words per second and a project mode that sets `vo.measured_ms`.
- `captions` builds phrase captions from word times in the brand look, with an optional active-word highlight, and has a project mode.
- `music` levels beds to a bed loudness, fades them, fits them to the piece and has a project mode that writes `audio/bed.wav`.
- `reel-assemble` has a project mode: approved shots on one timeline, cuts kept out of spoken words, brand on-screen text, one grade, the bed levelled and ducked under the voice, a -14 LUFS finish, captions burned last, `out/final-N.mp4` and `out/edl.json`.
- `instagram-publish` and `social-publish` take `--project`. When the project's `ai_label` is true, the proposal gets the AI disclosure.
- Upstream syncs: Better (jakubkrehel/skills f8457b0f), `web-design-guidelines` 1.1.0 with its rules bundled, `ponytail-review` from Ponytail 5.4.0, `using-git-worktrees` and `systematic-debugging` from Superpowers 7.1.0, HyperFrames skills and the pinned CLI at 0.10.40, gstack 1.111.0.0 and `app-store-screenshots` at 28fb684f (Vision Pro, HarmonyOS and MP4 loops). Local Kaito edits are kept.

## [1.8.0] - 2026-12-12

### Added

- Memory entries can carry an id, topic, scope and helped or harmed counts. `kaito-mem.sh` adds `propose`, `apply`, `vote`, `show`, `archive`, `compact`, `guard` and `inbox`. Old memory lines keep working.
- `where --skill`, `where --path` and `where --tool` load only the lessons scoped to that skill, path or tool.
- Host hooks for Claude Code and Codex load memory at session start, collect your corrections in an inbox and ask once per session for a missing closeout. Setup installs them. Pass `./setup --no-hooks` or set `"hooks": false` in `~/.kaito/config.json` to turn them off. Codex asks you to trust the hooks once in `/hooks`.
- Closeout lists the lessons that were loaded so each can be voted helpful or harmful. `curate` suggests when a rule should become a skill checklist line or a check script.
- `kaito-mem.sh compact` merges duplicates, archives old entries, drops dead index lines and trims the log. It is a dry run unless you pass `--apply`, which keeps `.bak` copies.
- The research skills run a verbatim quote check (`scripts/check-quotes.py`) against source PDFs. The marketing skills add references for ChatGPT ads, cold email experiments, launch weeks and more.

### Changed

- `where` fits a byte budget (6000 by default, `memory.where_bytes`). It shows rules, then learnings with slots kept for global ones, then the newest facts. It no longer prints the index of other projects or the full local skill list.
- `note` and `capture` reconcile before writing. The same topic replaces the old entry, the same text on a later day confirms it and raises its count, and replaced entries move to an archive that is never loaded.
- `note` and `capture` refuse task status, ticket ids, commit hashes, home paths and text that is too short or too long. `--force` overrides this, but never the secret check.
- A second `where task` in the same session no longer marks the task missed, and a second session in the same project keeps its own task, closeout, votes, Stop reminder and inbox. Pass `--session <id>` (printed by the session hook) to `closeout`, `vote` and `inbox`; `inbox list --all` shows every session's items, labelled. `learn` and `note` close a task. The router's closeout is now its own last step in `helpmekaito/SKILL.md`.
- Outside git, memory uses the nearest parent folder that already has a project file. A folder that only holds git repos refuses project writes. A repo with no `origin` uses its first remote.
- Bundled gstack 1.110.3.0. Its ship skill is now `/gstack-ship`. Setup turns off gstack's own update check when its gstack is the one linked, and says so, `/gstack-upgrade` runs the kaito-skills upgrade, and setup offers to replace another gstack install after backing it up.
- HyperFrames skills and the pinned CLI are at 0.10.35. The CLI now needs Node.js 22.19 or newer.
- Synced Research Superpowers 0.50.1, Marketing Skills 2.14.59, Impeccable 4.13.8, the Emil Kowalski skills, `better-layout`, `better-accessibility` and `vercel-react-best-practices` (its guide is now `REFERENCE.md`).
- CodeGraph pin 1.6.7. Run `codegraph index` again in each project after upgrading.
- App Store Screenshots template: Next.js 16.5.1, Sharp 0.35.6, Playwright 1.66.0 and e2e 0.26.1, which needs Node.js 22.22.3 or newer. Stageshow pins refreshed.

### Fixed

- Facts no longer drop out of `where` in large projects, and the newest facts are kept first.
- A corrected fact replaces the old one instead of sitting beside it.
- A stale memory lock no longer blocks every writer. Memory writes are atomic. A lock is never broken while its writer runs on the same machine; one from another machine is broken after five minutes, and a writer that lost its lock stops with exit 74 instead of overwriting a later write.
- New entry ids have 8 hex characters; an older entry still answers to its 6-character id, and an id that matches two entries is refused with both listed.
- Repeating a lesson now raises its count, so promotion to a rule works.

### Removed

- The gstack `cso` skill, removed upstream. Security audit requests route to a direct audit or to `review`.

### Security

- gstack moves DOMPurify to 3.5.1 in the diagram renderer (GHSA-hrxw-jjj6-2g2j, GHSA-qm7q-q8h9-jg8q) and cross-spawn to 7.1.2.
- The screenshot template no longer pulls the affected `@modelcontextprotocol/server` and `zod` versions (GHSA-jm63-cq47-j5jp, GHSA-46jr-4wx8-v453, GHSA-rvq5-wwqv-78pq, GHSA-mrhx-c7xc-m3w5).
- Impeccable writes audit details to a file instead of the command line and refuses a missing `IMPECCABLE_BIN`.
- Corrections collected by the hooks are cut to 200 characters with secrets removed, and never go straight into memory.

## [1.7.0] - 2026-11-27

### Added

- The business layer resolves which owner a job belongs to and loads that owner's memory. It adds an approval ledger, artifact store, today queue, engine registry and doctor command.
- Schedule approved work on macOS with launchd or deploy the optional Cloudflare Worker template.
- Studio skills `voiceover`, `captions`, `keyframes`, `local-video`, `music`, `reel-assemble` and `media-cleanup` cover production through delivery. `reel-assemble` checks files with `media-spec`. `shortform-video` needs a local MoneyPrinterTurbo API.
- `instagram-publish` and `instagram-insights` use your own Meta app and professional account. `social-publish` can use your Postiz instance. `email-send` uses your configured delivery service and enforces the owner's do-not-contact list.
- Sales skills cover lead qualification, outreach, review and retrospectives, with optional Twenty CRM sync. Marketing skills add campaign briefs, reviews, retrospectives and a claims check against owner evidence.
- `money` handles quotes, GST invoices, credit notes and payments. `support-inbox` triages a mailbox you configure or export. `channel-retro` combines Instagram and Umami metrics.
- Added the Ollama runner for bulk drafts and translation. Set up an Ollama server and pull a model before use.
- Added six Claude Code marketplace packs for business, studio, channels, design, engineering and research.

### Changed

- Skill families such as Higgsfield, HyperFrames and Ponytail now install in one folder per bundle with a `bundle.json` manifest. Setup migrates old installs.
- Re-vendored `marketingskills` with more skills for planning, copy, outreach, ads and experiments.

### Fixed

- Untracked files no longer block upgrades. If tracked changes block an upgrade, the message lists up to five paths and automatic upgrades retry once the clone is clean. A successful manual upgrade clears the previous result.

### Security

- Approve the exact payload in your own terminal or use a one-time receipt created there.
- The privacy scanner checks repo files for private data, credentials and identifying media metadata.

## [1.6.4] - 2026-11-24

### Security

- Updated the App Store Screenshots template to Next.js 16.4.6 and Sharp 0.35.5.
- Bundled CodeGraph 1.6.4 and gstack 1.103.1.0, which include security fixes. Re-index existing CodeGraph projects after upgrading.

### Changed

- Refreshed the screenshot template’s locked dependencies and Stageshow’s Lucide and Portless pins.
- Synced the bundled research and marketing skills with Research Superpowers 0.49.0 and Marketing Skills 2.14.28. Added the manuscript revision workflow.
- Refreshed the core HyperFrames skills and pinned the CLI and helper packages to 0.9.90.

## [1.6.3] - 2026-11-22

### Changed

- Project memory is keyed on the repo, not the checkout. The project file is named from the `origin` remote (host and path, credentials dropped, SSH alias resolved), so checkouts and worktrees of one repo share it. A repo with no network remote keeps the old name. Old per-checkout files are merged on first use and kept in `projects/.migrated/`. `kaito-mem.sh merge <old-slug>` merges one the automatic step cannot reach. The brief fingerprint and local skill list are shared too. Task and codegraph folders still use the checkout path.

### Added

- A skipped memory closeout is reported at the next routed task. `kaito-mem.sh where task` records each routed task's start, and `capture` or `kaito-mem.sh closeout nothing_to_save|skipped` records its closeout. A task left open prints `closeout_missed:`, and `stats` counts the routed tasks whose closeout was not recorded. There is no host hook.

## [1.6.2] - 2026-11-22

### Fixed

- Routed helpmekaito tasks now check for durable learnings at closeout. Automatic capture verifies the Markdown write, keeps retries from duplicating a lesson, and reports blocked saves. Memory and tracker writers share a lock that protects live writes. `note`, `learn`, `set` and `forget` report a busy lock instead of read-only.

## [1.6.1] - 2026-11-21

### Fixed

- `kaito-tasks.sh` is executable. It was the one helper script without the exec bit, so running it by path, as `SKILL.md` does, failed with "permission denied".
- Plane: a write that succeeded always ends with `remote ok (<id>), local refresh failed: run pull` when the local refresh fails, a busy tasks folder included. Before, it could exit with an error and invite a second create.
- Plane: a sub-item of a sub-item is no longer missing from the cache. It gets its own file when its parent has none.

## [1.6.0] - 2026-11-21

### Added

- Linear as a scripted tracker, a twin of Plane. `kaito-tasks.sh login` stores a personal API key in `~/.kaito/.env`; `boards` lists teams, `projects <teamId>` lists a team's open projects, and `map <teamId>[/<projectId>]` tracks a team or one project. Issues are read and written by identifier (`KAI-27`), a checklist item is a sub-issue, and `link` adds a URL attachment. Structure is kept in `managers/linear.json`. Without a key the Linear connector is the fallback, and `detect` finds issue keys in branches and commits and Linear links in repo docs.
- `--tracker <manager>` (Trello, Plane or Linear) works for `status`, `login`, `boards`, `modules`, `projects`, `consent`, `discover` and `map` before the project has that tracker, so a second tool can be added to one project. A project set to `tracking: never` still refuses `discover` and `map`.

### Changed

- Windows is no longer tested by CI (the `windows-latest` job was dropped). The README says so.

## [1.5.1] - 2026-11-20

### Fixed

- Commits, PRs and releases made through kaito-skills carry the git author only. gstack `ship`, `document-release` and `document-generate` no longer add a `Co-Authored-By` trailer for Claude, Codex or any other agent, and the `ship` PR body drops the "Generated with Claude Code" line. helpmekaito states the rule for every routed task.

## [1.5.0] - 2026-11-20

### Added

- Live model routing. `kaito-models.mjs resolve <vendor|runner> <tier>` returns the newest model of that tier this machine can reach, read live from Claude Code, Codex, Cursor, opencode and Gemini CLI. The tier (light, standard, hard, frontier) comes from a rule on the model family name, so a new model needs no kaito-skills release.
- Setup's summary lists the agent CLIs it found and stores them in `~/.kaito/agents.json`. The list is refreshed on upgrade and when it is over a day old.
- A model that fails is skipped for the rest of that day (`kaito-models.mjs fail <runner> <model>`). A name the rule cannot place falls back to the host's model and says so.
- GitHub Copilot CLI and Ollama as runners, written from their docs and marked untested.
- Usage and cost report. "kaito, how much have I used" prints tokens per day and per model (input, output, cache read, cache write) with an estimated price, read from the logs Claude Code, Codex, opencode and Gemini CLI keep on your machine. Nothing is sent anywhere. A runner that cannot be read is named with the reason; Cursor keeps no token counts on disk.
- `helpmekaito/references/prices.json`: list prices in USD per 1M tokens for Anthropic, OpenAI, Google and xAI models, each with its source link. It is refreshed at each release. A model with no row shows "no price" and is left out of the total.
- Before a pay-per-token route (OpenRouter, a direct API call, or a CLI logged in with an API key) helpmekaito asks once, naming the model. A yes holds for the rest of that day. Subscription routes are never asked about.
- The learning loop. helpmekaito captures corrections, preferences, what worked, what failed and repo conventions with `kaito-mem.sh learn`, and shows the top 10 with any promoted rules at the start of each task. `curate` reports duplicates, stale entries and promotion candidates; `forget` and `promote` act on one entry; `stats` counts corrections per week. Learnings stay in that project's memory file. Text that looks like a secret is refused. See `docs/learning-loop.md`.

### Changed

- `models.md` describes the tier rule and resolver; the dated version table is no longer the source of truth. `flash` models are standard tier and `hydrogen` is light.
- `models-available.sh` gets its model lists from `kaito-models.mjs` and needs Node for them. It also lists Copilot CLI and Ollama.
- Grok ids carry no family word, so asking for an xAI tier falls back to the host's model.
- The secret check shared by `kaito-mem.sh note` and `set` also refuses bearer tokens that contain `+`, `/` or `=`.

## [1.4.0] - 2026-11-20

### Added

- helpmekaito upgrades kaito-skills by itself. At the start of a task it looks for a newer release, at most once a day, moves your clone to the release tag and runs `./setup --upgrade` in the background; a later task says what changed. It never installs unreleased work and never asks.
- `kaito-self.sh mode auto|ask|off` chooses how upgrades behave (`update.mode`, default `auto`). `ask` asks first, `off` never checks. `snooze` silences a release for 7 days.
- `kaito-self.sh version`, `check` and `upgrade`, also as "what version of kaito" and "upgrade kaito" in chat or `/helpmekaito upgrade`.
- Uninstall from chat ("uninstall kaito") or with `kaito-self.sh uninstall`. It shows what would be removed and restored and does nothing without `--yes`. It works after the clone was deleted.
- Setup lists skills you already have under the same name as a kaito skill, and Claude Code plugins that ship one, and asks whether to replace the skills or disable the plugins. The default is no. Replaced skills are moved to `~/.kaito/backup`, and uninstall restores skills and plugins.
- `./setup --upgrade`: an unattended re-install that keeps every earlier answer and turns nothing new on.
- `./setup --duplicates`: ask again about same-name skills and plugins you said no to.
- `better-motion` skill (jakubkrehel/skills): what should animate, with exact duration, easing, scale and distance.
- `VERSION` file. Setup records the installed version and the clone's path in `state.json` and keeps a copy of itself in the store.

### Changed

- Setup's summary prints the update mode and the command to change it.
- A same-name skill of yours is no longer only skipped: setup asks about it. Saying no keeps the old behavior.
- Four marketing skills follow their upstream names: `analytics-tracking` is now `analytics`, `competitor-alternatives` is `competitors`, `page-cro` is `cro` (it also covers forms) and `schema-markup` is `schema`. The next `./setup` or upgrade removes the old links. Call them by the new names, and rename them in your `hot` list in `~/.kaito/config.json` if they are there.
- gstack 1.100.0.0 → 1.102.0.0: first-use check, owner answers, a ship-phase driver, founder resources as a command. kaito still registers none of gstack's always-on hooks; the destructive-command guard applies while `/careful` or `/guard` is loaded.
- `design-taste-frontend` is taste-skill 2.5.1: a company-website builder with its own kit of sections, photographs and icons (39 MB) and a checker that runs the page in a real browser. It needs Node 22+ and Chrome. In Claude Code its Stop hook holds the task until the checks pass. Its scripts fetch icons from jsDelivr and photographs from Wikimedia Commons and Picsum when the agent runs them.
- `better-*` and `interface-review` (jakubkrehel/skills): motion rules moved out of `better-ui` into the new `better-motion`; each single-discipline skill's report format is in its own `reporting.md`.
- `impeccable` 4.9.2 → 4.10.0 (engine 0.1.27): a defined mode for delegated and read-only critiques, saved audit scores. `init` now suggests `npx impeccable login` once; it is optional.
- `app-store-screenshots`: Google Play, macOS and Android, and a Next.js editor template the agent copies into your project.
- `frontend-design` (Anthropic), `vercel-react-best-practices` (29 new rules), `web-design-guidelines`, `copywriting` 2.3.6 and `brandkit` updated from upstream.
- stageshow kit: React 19, Vite 8, TypeScript 7, lucide-react 1.76, playwright-core 1.65. Node 20.19+ or 22.12+.
- cytoscape 3.30.4 → 3.35.0 in the research project template.

### Fixed

- `kaito-tasks.sh link` on Plane says the task already links the URL instead of failing with `plane 400`.

## [1.3.0] - 2026-11-19

### Added

- helpmekaito: Plane as a task manager. `kaito-tasks.sh` reads and writes Plane projects and modules with an API key (`login`), or helpmekaito uses the Plane MCP when there is no key.
- Each repo picks its own task manager from its `board:` line, so one machine can have repos on Trello, Plane and Obsidian.
- New Plane work items, sub-items and Trello cards are assigned to the person whose key is in use, also before the first `discover`.
- A project can have several trackers, each with a role (official or personal) and its own tracking setting: `kaito-tasks.sh tracker add|set|rm|list`, `--tracker <manager>`.
- Tracking is asked once per project and remembered (`always`, `never`, `ask`). With `always`, planned work becomes a parent ticket with sub-tickets and is kept current while you work.
- First use in a repo: `kaito-tasks.sh detect` reports which tracker the repo seems to live in, from ticket keys in the branch and commits, tracker links in the docs and name matches. helpmekaito proposes and asks; it never maps a tracker by itself.
- `kaito-tasks.sh link <task> <url>` attaches a PR or issue link to a task.
- For big work in a repo on GitHub, helpmekaito offers to open one issue linked both ways with the tracker ticket (`references/github-issues.md`). It always asks first.
- Writing rules for tickets and comments (`references/task-writing.md`) and a playbook per tracker (`references/trackers/`).
- Board structure memory refreshes itself on `pull` when it is older than `tasks.structure_ttl_hours` (default 24).

### Changed

- `kaito-tasks.sh` is now a thin CLI over `kaito-tasks.mjs` and one module per manager in `scripts/providers/`.

### Fixed

- Setup lists your Trello boards by name and lets you pick by number, `all` or `none`, instead of asking for board ids.
- Setup no longer asks for an Obsidian vault path. It reads the vaults Obsidian knows, asks only when Obsidian is the task manager, and says to set up Obsidian first when there is no vault.

## [1.2.0] - 2026-11-18

### Added

- Windows support through Git Bash. `setup.ps1` checks for Git, Node and bun, then runs `./setup`. Skills are linked with directory junctions, so no admin rights are needed.
- Docs in `docs/`: install per OS, using the skills, how it works, troubleshooting. The README has a quick start.
- CI on Windows and Alpine Linux, plus `tests/smoke.sh`, a real install and uninstall on every platform.
- `tests/docker.sh` runs the tests in Debian, Alpine and Fedora containers.
- `.gitattributes` keeps LF line endings in a Windows checkout.

### Changed

- Setup copies and links with `helpmekaito/scripts/kaito-sync.mjs` instead of `rsync` and `ln -s`, so it runs where `rsync` is missing.
- Codex leftovers are cleaned from `$CODEX_HOME/skills`, not always `~/.codex/skills`.

### Fixed

- `memory.path` and the Obsidian vault path are stored as typed, not rewritten by Git Bash.
- The Obsidian mirror works with Git for Windows' curl.
- `tests/run.sh` runs on busybox `xargs` (Alpine).
- JSON writes retry when Windows holds the file for a moment.

## [1.1.1] - 2026-11-18

### Changed

- gstack 1.99.5.0 → 1.100.0.0: shell locks hold on Ubuntu 26.04, `hono` pinned to 4.13.16 for five advisories, clearer skill descriptions in Claude Code, /ship review rounds counted per pull request.
- research-superpowers v0.41.1 → v0.47.0 (all 16 skills): personal-data check before analysis, per-chapter peer review for long manuscripts, a source-class rubric for web citations (`references/source-classes.md`), and `forward-search.py` in the project template.
- codegraph 1.6.2 → 1.6.3: security fixes for sensitive folders and the bundled Node.js, more accurate links.
- Upstream updates for skills that were clean copies:
  - `better-*` and `interface-review` (jakubkrehel/skills)
  - `content-strategy`, `copy-editing`, `copywriting`, `programmatic-seo`, `seo-audit` (coreyhaines31/marketingskills)
  - `impeccable`, `ponytail`, `ponytail-audit`, `ponytail-debt`, `ponytail-review`, `stageshow`, `higgsfield-generate`

## [1.1.0] - 2026-11-18

### Added

- Contributor docs: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` (Contributor Covenant 3.0), `SECURITY.md`.
- Issue forms, a PR template and `CODEOWNERS`.
- CI on macOS and Linux: `tests/run.sh` and `check-routes.sh` on every PR.
- Dependabot for GitHub Actions, stale, labeler and welcome workflows.
- Release workflow: a `vX.Y.Z` tag creates the GitHub Release.
- helpmekaito: Trello and Obsidian task sync (`kaito-tasks.sh`), project scan, `memory.path`.
- setup: task onboarding.

### Changed

- Tests run in parallel and clean up every temp folder.
- `LICENSE` is plain MIT so GitHub detects it.

### Fixed

- `THIRD_PARTY_LICENSES.md` now covers every vendored skill.

## [1.0.0] - 2026-11-17

First release.

[Unreleased]: https://github.com/madebykaito/kaito-skills/compare/v2.2.0...HEAD
[2.2.0]: https://github.com/madebykaito/kaito-skills/compare/v2.1.3...v2.2.0
[2.1.3]: https://github.com/madebykaito/kaito-skills/compare/v2.1.2...v2.1.3
[2.1.2]: https://github.com/madebykaito/kaito-skills/compare/v2.1.1...v2.1.2
[2.1.1]: https://github.com/madebykaito/kaito-skills/compare/v2.1.0...v2.1.1
[2.1.0]: https://github.com/madebykaito/kaito-skills/compare/v2.0.1...v2.1.0
[2.0.1]: https://github.com/madebykaito/kaito-skills/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/madebykaito/kaito-skills/compare/v1.8.1...v2.0.0
[1.8.1]: https://github.com/madebykaito/kaito-skills/compare/v1.8.0...v1.8.1
[1.8.0]: https://github.com/madebykaito/kaito-skills/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/madebykaito/kaito-skills/compare/v1.6.4...v1.7.0
[1.6.4]: https://github.com/madebykaito/kaito-skills/compare/v1.6.3...v1.6.4
[1.6.3]: https://github.com/madebykaito/kaito-skills/compare/v1.6.2...v1.6.3
[1.6.2]: https://github.com/madebykaito/kaito-skills/compare/v1.6.1...v1.6.2
[1.6.1]: https://github.com/madebykaito/kaito-skills/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/madebykaito/kaito-skills/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/madebykaito/kaito-skills/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/madebykaito/kaito-skills/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/madebykaito/kaito-skills/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/madebykaito/kaito-skills/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/madebykaito/kaito-skills/compare/v1.1.1...v1.2.0
[1.1.1]: https://github.com/madebykaito/kaito-skills/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/madebykaito/kaito-skills/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/madebykaito/kaito-skills/releases/tag/v1.0.0
