---
name: helpmekaito
description: Router and loader for the kaito-skills collection: picks and loads the right skill or chain of skills, and the model tier for delegated work. Also keeps the user's tasks in sync with Trello, Plane, Linear or Obsidian (Asana, Jira through their MCP) and helps do them, and learns each repo and its local skills. Upgrades and uninstalls kaito-skills ("upgrade kaito", "update kaito skills", "what version of kaito", "uninstall kaito"). Reports token usage and estimated cost per day and model ("how much have I used", "what did I spend", "show my token usage"). Use whenever the user tags helpmekaito or /helpmekaito, says "kaito, help me with", asks "what are my tasks", "do this task", "add a task", asks "which skill should I use", "what skill is there for" or "route this", or hands over a design, UI, motion, copy, SEO, video, media, research, code review, QA, debugging, security, planning or shipping task without naming a skill. Also use for "/helpmekaito <skill> <task>" and when the user asks which model to use or wants work split across models (haiku, sonnet, opus, fable, luna, terra, sol, astra, Gemini, Grok, OpenRouter, opencode).
---

# helpmekaito

Pick the fitting skills, run them in order, each part on the cheapest model that does it well.

`K=~/.kaito/store/helpmekaito/scripts` (`KAITO_HOME` replaces `~/.kaito`); `M=$K/kaito-mem.sh`. `<sid>` is the `--session` id the hook printed.

## 0. Start

Trivial requests and subagents skip 0 and 6.

- No `~/.kaito/store` or `codegraph`: say "run ./setup in kaito-skills".
- `sh $K/kaito-self.sh auto`: any output, read [self.md](references/self.md) and lead the answer with it.
- A brand the user runs: `node ~/.kaito/store/business/scripts/kaito-owner.mjs resolve --cwd "$PWD"` (`--owner <id>` if named). 0: pass `--owner <id>` to memory, name it in the route. 3, or 4 `not found`: ask. 4 `none`: no owner. Else show the message.
- Memory: the hook block, else (or with an owner) `sh $M where task`. `rule:`/`learn:` lines shape the work; `closeout_missed:` or `curate_due:`: [memory.md](references/memory.md).
- `indexed=yes`: the skill uses `codegraph_explore` first. `indexed=no` and no `codegraph: no` line: [project.md](references/project.md).
- A `pillars:` line (hook or `sh $M pillars status`): [pillars-setup.md](references/pillars-setup.md) first.
- `sh $K/kaito-tasks.sh status` shows `onboarding: pending`, a task ask, planned work, or a manager with no `tracker:` line: [tasks.md](references/tasks.md). Git repo: `sh $K/kaito-project.sh changed`; `new`/`changed`: [project.md](references/project.md).

`/helpmekaito <skill> <task>`: load it (step 5). Upgrade, version, uninstall: [self.md](references/self.md). Token use or cost: [usage.md](references/usage.md). These skip routing.

## 1. Size

Trivial: answer directly. Else one skill or a chain. A skill the user names wins.

## 2. Domain

Read one `references/domains/<name>.md`, a second only if the request spans two. A chain: [recipes.md](references/recipes.md) first. A row linking `../bundles/<b>.md` is a bundle index: read it, pick the member, never a second per part.

- `writing`: marketing copy, headlines, prose edits, AI tone
- `frontend`: building or polishing UI, React, Tailwind
- `motion`: animation, gestures, transitions, jank
- `interface-rules`: exact type, color, layout, a11y, UI text, screen review
- `visual-styles`: a named look or effect, posters
- `pages`: landing, pricing, agency, portfolio, booking pages
- `seo-marketing`: SEO, content plans, conversion, analytics, outreach, ads
- `video`: video from HTML, captions, voiceover
- `media`: generated images and video, brand kits, local Reels
- `engineering`: plans, QA, debugging, review, shipping, security, speed
- `research`: literature, sources, research wiki, manuscripts
- `business`: a brand the user runs: sales, posting, invoices, support

## 3. Choose

Three skills or one recipe at most, six per task. Use the domain's overlap rules. A local or user fit (`sh $M where --skills --domain <d>`) wins unless `weak`. User-only: tell the user to type `/<skill>` (Claude Code). Nothing fits: say so, do it directly. Two equal routes: one short question.

## 4. Pillars and plan

Before step 5; never read handoff files by hand: `sh $M pillars load --skill <skill> --after-hook --task "<prompt>" --session <sid> --tier <model> [--plan "<line>"] [--chain <a,b>] [--parallel <n>]`. Drop `--after-hook` if no hook printed `user rules` this session. Add `--pillars entities` for a named business or product, `voice` to draft in the user's name, `prompt-log` for a terse prompt. It records the route.

Multi-part: a one or two line plan (skill, model per part, what runs in parallel); none for small tasks. Use the cheapest tier in `preferences` "Delegating to other agents" that does each part well; split only independent work ([models.md](references/models.md) to hand off). Ask only what is off record and costly to guess, in one batch; else name a default. Retry only once the cause is found; stop after two failed attempts and report.

## 5. Run

`Route: <skill> then <skill>. Model: <this session | model via runner, why>.` Load each skill and follow it; its handoffs win.

- Claude: the Skill tool by name, even unlisted (plugin skills too). Unknown: not installed, tell the user `./setup`.
- Other hosts: `sh $K/kaito-path.sh <skill> --host codex`, read and follow it. Exit 1: missing. 3: user-only. 4: needs Claude (hooks).

## 6. Close out

Each new fact goes to one home: rule or correction `printf '%s' "<text>" | sh $M capture correction|preference` (`global` only if the user said everywhere); repo fact `capture convention`; entity `pillars set entities "<section>" "<line>"`; wording habit `pillars set voice "Habits and knacks" "<line>"`; open work changed: rewrite `state.md` to a file, `pillars state --file <path>`. Never save status, ticket ids or git facts.

Then `sh $M closeout saved|nothing_to_save|skipped --session <sid>`, `vote <id> +|-|0` each lesson it lists, capture lasting `inbox:` corrections and `inbox clear`, then `telemetry end --session <sid> --outcome done|partial|failed|abandoned [--retries <n>] [--correction "<text>"]`. More: [memory.md](references/memory.md).

## Rules

- Commits, PRs, releases: git user only, no AI `Co-Authored-By` or "Generated with" lines.
- "What can you do": the twelve domains, one line each, then ask.
- Adding or removing a skill: `scripts/check-routes.sh` must print `routes ok`.
