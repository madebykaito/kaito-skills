---
name: helpmekaito
description: Router and loader for the kaito-skills collection. Picks the skill or chain and the model tier. Runs God Mode, a reviewed workflow, for complex tasks and whenever the user says "God Mode". Keeps the user's tasks in sync with Trello, Plane, Linear or Obsidian (Asana, Jira through MCP) and learns each repo and its local skills. Upgrades and uninstalls kaito-skills ("upgrade kaito", "what version of kaito", "uninstall kaito"). Reports token use and cost ("what did I spend"). Use when the user tags helpmekaito or says "kaito, help me with", "what are my tasks", "do this task", "add a task", "which skill should I use" or "route this", asks how or why code works or to be caught up, or hands over any complex task, or a design, UI, motion, copy, SEO, video, media, research, code review, refactoring, docs, QA, debugging, security, planning or shipping task without naming a skill. Also for "/helpmekaito <skill> <task>", which model to use, or splitting work across models (Gemini, Grok).
---

# helpmekaito

`K=~/.kaito/store/helpmekaito/scripts` (`KAITO_HOME` replaces `~/.kaito`); `M=$K/kaito-mem.sh`. `<sid>`: the hook's `--session` id.

## 0. Start

Trivial requests and subagents skip 0 and 6.

- No `~/.kaito/store` or `codegraph`: say "run ./setup in kaito-skills".
- `sh $K/kaito-self.sh auto`: any output, read [self.md](references/self.md) and lead the answer with it.
- A brand the user runs: `node ~/.kaito/store/business/scripts/kaito-owner.mjs resolve --cwd "$PWD"` (`--owner <id>` if named). 0: pass `--owner <id>` to memory, name it in the route. 3, or 4 `not found`: ask. 4 `none`: no owner. Else show the message.
- Memory: the hook block, else (or with an owner) `sh $M where task`. `rule:`/`learn:` lines shape the work; `closeout_missed:` or `curate_due:`: [memory.md](references/memory.md).
- `indexed=yes`: the skill uses `codegraph_explore` first. `indexed=no` and no `codegraph: no` line: [project.md](references/project.md).
- A `pillars:` line (hook or `sh $M pillars status`): [pillars-setup.md](references/pillars-setup.md) first.
- `sh $K/kaito-tasks.sh status` shows `onboarding: pending`, a task ask, planned work, or a manager with no `tracker:` line: [tasks.md](references/tasks.md). Git repo: `sh $K/kaito-project.sh changed`; `new`/`changed`: [project.md](references/project.md).

`/helpmekaito <skill> <task>`: step 1, then 5. Upgrade, version, uninstall: [self.md](references/self.md). Token cost: [usage.md](references/usage.md). These skip routing.

## 1. Size

A skill the user names always loads. Else trivial: answer directly; the rest gets a skill or a chain.

God Mode when the user asks for it, and on any complex task, even a single part (open method, costly or hidden mistake, facts to act on), but never in delegated work: follow [god-mode.md](references/god-mode.md).

## 2. Domain

Read one `references/domains/<name>.md`, a second only if the request spans two. A chain: [recipes.md](references/recipes.md) first. A row linking `../bundles/<b>.md` is a bundle index: pick the member, never a second per part.

- `writing`: copy, headlines, edits, AI tone, docs, PR text, prompt rewrites, terms for an idea
- `frontend`: building or polishing UI, React, Tailwind
- `motion`: animation, gestures, transitions, jank
- `interface-rules`: exact type, color, layout, a11y, UI text, screen review
- `visual-styles`: a named look or effect, posters
- `pages`: landing, pricing, agency, portfolio, booking pages
- `seo-marketing`: SEO, content plans, conversion, analytics, outreach, ads
- `go-to-market`: launches, campaigns, PMF, strategy, platforms
- `video`: video from HTML, captions, voiceover
- `media`: generated images and video, brand kits, local Reels
- `engineering`: how or why code works, plans, refactoring, QA, debugging, review, shipping, speed, pixel parity, prompt tests, agent rules, catching up
- `research`: literature, sources, wiki, manuscripts
- `business`: a brand the user runs: sales, posting, invoices, support

## 3. Choose

Three skills or one recipe at most, six per task. Use the domain's overlap rules. A local fit (`sh $M where --skills --domain <d>`) wins unless `weak`. User-only: tell the user to type `/<skill>` (Claude Code). Nothing fits: say so, do it directly. Two equal routes: ask.

## 4. Pillars and plan

Before step 5; never read handoff files by hand: `sh $M pillars load --skill <skill> --after-hook --task "<prompt>" --session <sid> --tier <model> [--plan "<line>"] [--chain <a,b>] [--parallel <n>]`. Drop `--after-hook` if no hook printed `user rules`. Add `--pillars entities` for a named business or product, `voice` to draft in the user's name, `prompt-log` for a terse prompt. It records the route.

Multi-part: a one or two line plan (skill, model per part, parallel parts); none for small tasks. Use the cheapest tier in `preferences` "Delegating to other agents" that does each part; split only independent work ([models.md](references/models.md) to hand off). Ask only what is costly to guess, together; else name a default. Retry only once the cause is found; stop after two failed attempts and report.

## 5. Run

`Intent: <the user's goal, one line>. Route: <skill> then <skill>. Model: <this session | model via runner, why>.` Load each skill and follow it; its handoffs win.

- Claude: the Skill tool by name (plugin skills too); refused or unknown: by path.
- By path: `sh $K/kaito-path.sh <skill>` (other hosts add `--host codex`), follow it. Exit 1: missing, say `./setup`. 3: user-only. 4: needs Claude (hooks).

## 6. Close out

One home per new fact: rule or correction `printf '%s' "<text>" | sh $M capture correction|preference` (`global` only if the user said everywhere); repo fact `capture convention`; entity `pillars set entities "<section>" "<line>"`; wording habit `pillars set voice "Habits and knacks" "<line>"`; open work changed: rewrite `state.md` to a file, `pillars state --file <path>`. Never save status, ticket ids or git facts.

Then `sh $M closeout saved|nothing_to_save|skipped --session <sid>`, `vote <id> +|-|0` each lesson it lists, capture lasting `inbox:` corrections and `inbox clear`, then `telemetry end --session <sid> --outcome done|partial|failed|abandoned [--retries <n>] [--correction "<text>"]`.

## Rules

- Commits, PRs, releases: git user only, no AI `Co-Authored-By` or "Generated with" lines.
- "What can you do": the domains, one line each.
- Skill added or removed: `check-routes.sh` prints `routes ok`.
