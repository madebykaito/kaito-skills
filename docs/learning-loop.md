# The learning loop

`helpmekaito` records what it learns while it works for you and reads it back at the start of the next task, so it works more the way you do in each repo. This is the first version.

Everything stays on your machine, in the memory folder (`~/.kaito/memory`, or `memory.path`). Nothing is sent anywhere or shared between users. If you turned on the Obsidian mirror, the project file and the pillar files in `handoff/` are mirrored to your own vault like any other note.

## What is stored, and where

A learning is one line in a file that already exists:

```
learn: <kind> <count> <last confirmed> <text>
learn: correction 2 2026-11-20 use pnpm here, never npm
learn: convention 1 2026-12-10 run tools/check-layout.mjs after moving a skill <!-- id=L7f3a2c topic=layout-check scope=path:tools/** -->
```

The optional comment holds the entry's id, a topic key, a scope (`project`, `global`, `path:<glob>`, `skill:<name>`, `tool:<name>`), votes (`help`, `harm`) and the id it replaced (`supersedes`). Lines without it work as before.

| Where | Holds |
|---|---|
| `projects/<slug>.md` | Learnings about one repo. The slug comes from the repo's `origin` remote, so checkouts and worktrees of one repo share the file. A repo with no network remote uses the folder name plus a hash of its path. |
| `handoff/preferences.md` | Rules and corrections that hold in every repo (`capture correction global`). One of the seven memory pillars: plain prose, one line each, no ids. Cross-repo facts are in `handoff/founder.md`. |
| `handoff/.meta.json` | The counters for pillar lines: times seen, votes, last confirmation. |
| `learning.log` | One line per saved or confirmed learning: `<date> <project slug> <kind>`. Only `stats` reads it; `compact --apply` drops lines older than 90 days. |
| `projects/.archive/<slug>.md`, `.archive/pillars.md` | Replaced, merged and retired entries. Never loaded; `archive list` and `archive restore <id>` read them. |

Kinds: `correction` (you corrected the agent), `preference` (how you like things done), `worked` (an approach you confirmed), `failed` (a route, skill, runner or model that failed), `convention` (a repo rule that is written nowhere).

A promoted learning becomes a `rule: <text>` line in the same project file. A promoted pillar line keeps its text and counts as a rule in `.meta.json`. An older `global.md` moves into the pillars with `kaito-mem.sh global migrate`; setup runs it once per machine, after a backup, and keeps the old file in `.archive/`. The files are plain text. You can read, edit or delete lines by hand.

## Capture

Every routed task ends with a durable-learning assessment. When it finds one eligible item, the agent sends it to `kaito-mem.sh capture <kind>` on standard input. The writer reconciles it with what is stored: the same topic and scope replaces the old learning (`updated`), the same text or 80% of the same words confirms it once per day (`confirmed`, or `already_present` on the same day), anything else is added (`saved`). A write gate refuses status and noise (`rejected: <reason>`): under 20 or over 300 characters, ticket ids, commit hashes, words like done, merged or today, and home paths. The closeout reports failed persistence honestly. Every routed task ends with `kaito-mem.sh closeout saved` (after captures), `closeout nothing_to_save` or `closeout skipped`; none of them writes to memory.

## The task ledger

`where task` records each routed task in `~/.kaito/closeout/<slug>` (one line per task, `<date> open|closed|missed`) and `<slug>.task` (start time, host session id, the lesson ids `where` printed, the votes). `pillars load --skill <name>` runs `where --skill <name>` after the pillars, which marks the task as routed, or starts one when none is open, and prints the lessons scoped to that skill. `capture`, `learn`, `note`, `apply` and `closeout` close it. A second `where task` in the same session, or within 15 minutes of an open start with no session id (`closeout.window_minutes`), reuses the open task, so a skill or a second start inside one task no longer counts as a miss. Any other start marks the open task missed and prints `closeout_missed:` and a `closeout_backfill:` line. Only the lead session opens and closes a task; a subagent runs neither.

`kaito-mem.sh closeout status` prints the state: `open=`, `routed=`, `session=`, `start=`, `loaded=`, `unvoted=`, `inbox=`. Older files with date-only lines keep working. Two starts at the same moment can still lose one line, and closing a recovered lesson closes the current task too.

## Votes

`closeout` lists the lessons loaded for the task that have no vote, one line each. The agent runs `kaito-mem.sh vote <id> +` (helped), `-` (misled, or the user corrected it) or `0` (did not matter). An unvoted lesson is left as it is. Votes rank learnings and drive promotion and retirement, so a lesson that keeps helping rises and one that keeps misleading is retired.

## Corrections inbox

The UserPromptSubmit hook looks for correction phrasing in the user's prompt: a leading "no,", "don't", "stop doing", "wrong", or "I said", "you forgot", "again" next to a complaint, "not X, use Y". On a match it keeps one sentence, at most 200 characters, with secrets cut out, in `~/.kaito/closeout/<slug>.inbox`. It never writes to memory and never stores the whole prompt. `closeout` lists the inbox; the agent turns a lasting one into `capture correction --src correction`, which reconciles it like any capture, and clears the inbox (`kaito-mem.sh inbox list|drop <n>|clear`). When an item overlaps a loaded lesson, the lesson's id is shown so the agent can vote it down. `kaito-mem.sh inbox add` reads a prompt on standard input and does the same check, for hosts without hooks.

## Host hooks

Setup adds one hook script, `helpmekaito/scripts/kaito-hook.mjs`, to Claude Code (`~/.claude/settings.json`) and, when `~/.codex` exists, Codex (`~/.codex/hooks.json`; trust it once in `/hooks`), and when `~/.cursor` exists, Cursor (`~/.cursor/hooks.json`, every event below but PreCompact):

- SessionStart (startup, resume, clear, compact) prints the `pillars:` line when a pillar is missing or older, the `where` output for the folder, the user's core rules from `preferences.md`, and `review: due` when the weekly review is due. It opens the session.
- UserPromptSubmit runs the correction check above.
- Stop: when a routed task of this session is open with no closeout, it asks for the closeout once per session. It does nothing when the host says a stop hook already continued the turn.
- PreCompact asks the summary to keep the open task, its lesson ids and the user's corrections.
- SessionEnd marks the session ended.

Hooks in a subagent do nothing. Every hook exits 0 on any error and has a hard time limit, so it never blocks a prompt. `./setup --no-hooks` or `"hooks": false` in `~/.kaito/config.json` turns them off; the script then does nothing even if a host still runs it. On a host without hooks the next `where task` reports the miss, as before.

Project scope is the default. Global scope requires the user to say that a correction or preference applies across projects; it is saved as a line in `preferences.md`. The writer does not store one-off task progress, secrets, code, diffs, or unverified deductions. `helpmekaito/references/memory.md` defines the exact capture rules.

`learn` remains for explicit or separately confirmed learning. Repeating it raises the count and date as before. Automatic closeout retries on the same day do not add another confirmation. `+`, `#` and a dot inside a word are kept in comparison, so `C++`, `C#` and `Node.js` stay apart.

If capture reports that memory is read-only, check write access from the running host. On a fresh Codex CLI session, `--add-dir` can grant access to the configured memory directory under the workspace-write sandbox. The `.lock` folder records the writer's pid, host, start time and a token. A lock whose writer has exited on this machine is removed with a notice, so a force-quit does not block later writes. A lock from another machine is removed after five minutes (`KAITO_LOCK_STALE`, in seconds). A writer checks its token before each rename and stops with exit 74 when its lock was taken, so it never overwrites a later write. The lock coordinates sessions on one machine; a synced folder can still produce conflict copies, which `where` reports in one `conflicts:` line.

Text that looks like a secret is refused: `token: x`, `password is x`, bearer tokens, common key prefixes (`sk-`, `ghp_`, `glpat-`, `AKIA`, `xox?-`), PEM blocks, JWTs, and any run of 32 or more characters that mixes letters and digits. That last rule also refuses a full commit hash. The check is a net, not a guarantee.

## Apply

`helpmekaito` runs `kaito-mem.sh where task` at the start of a routed task. With the hooks on, the SessionStart hook runs it once for the session and the router reuses that output for the first task. The router then runs `kaito-mem.sh pillars load --skill <name> --after-hook`, which prints the pillars the task needs, less the rules the hook already printed. `where` prints the project only. Its output fits one byte budget (6000 by default, `memory.where_bytes`; 2400 from the hook, `memory.hook_bytes`), the header and the `more:` line included; header lines are cut to 300 characters. After the header and tracker lines it prints:

1. `rule:` lines of the project and the owner (twelve, then `rules_more:`). Rules use at most half of the budget, and rules with learnings at most 80%, so facts always get room.
2. Up to ten learnings from the project or owner, ranked by votes, times seen and the last confirmation.
3. Facts, newest first, one per topic.
4. `more: <n> entries not shown` for whatever did not fit; `kaito-mem.sh show` lists everything.

Each entry ends with its `[id]`. Guarded entries, and copies of a guarded entry (the same text, or 80% of the same words in the same scope), are not printed. Entries scoped to a path, skill or tool load only through `where --path <file>`, `--skill <name>` or `--tool <name>`. `MEMORY.md` and the archive are never printed, and the repo's local skills show as a count (`where --skills` lists them).

The agent uses them to pick the route, the skill and the model, and passes the relevant ones to work it hands off. A rule is settled. A learning yields to what you say now. The closeout asks for a vote on each one that was loaded.

## Curate

`kaito-mem.sh curate` reports and changes nothing:

- `duplicate:` two learnings with the same text, or sharing at least 60% of their distinct words.
- `stale:` not confirmed for 30 days or more.
- `promote:` seen on two days, or voted helpful twice.
- `retire:` voted harmful twice or more, and more often than helpful.

`where` prints `curate_due:` when there is such work and curate has not run in seven days. The agent then acts with explicit commands, one learning at a time:

- `kaito-mem.sh forget <id or text> [global|project]` moves one entry to the archive. Without the last word it looks in the project file first, then in the pillars. A pillar line goes to `.archive/pillars.md`. `archive restore <id>` undoes it.
- `kaito-mem.sh promote <id or text> [global|project]` turns one learning into a rule, which never goes stale.
- A learning that is a procedure of several steps can become a local skill in the repo's `.claude/skills/`. The agent asks first, writes the skill, and `kaito-project.sh record` lists it as a `local_skill:` line.

`kaito-mem.sh compact` is a deterministic clean-up, a dry run unless `--apply`: it merges near duplicates (adding their counts), keeps one fact per topic, archives single-seen learnings and untopiced facts not confirmed for 60 days, drops index lines of missing files and old log lines, and lists project files whose folder is gone. `--apply` keeps a `.bak` of each file it changes.

Nothing is deleted without one of these commands. A write goes to a temp file renamed into place, so one that fails part way leaves the file as it was and logs nothing.

## Guard ladder

A lesson climbs while it keeps mattering: fact, lesson (scoped to a path, skill or tool), `rule:`, a checklist line in a skill's `SKILL.md`, then a script, test or hook that checks it. `curate` prints `guard:` for a rule that reads like a mechanical check (a command, a path glob, "always run", "never", "before commit") or that was voted harmful at least once although it was loaded. It only suggests. After the agent and you add the checklist line or the check, `kaito-mem.sh guard <id> "<path or note>"` marks the entry `status=guarded enforced-by=...`: `where` stops loading it and `show` still lists it. Nothing edits a `SKILL.md` or writes a check on its own.

## Measure

`kaito-mem.sh stats` prints corrections captured per week for the last four weeks, oldest first, one row per project:

```
corrections per week, oldest first; the last week ends 2026-11-20
kaito-skills-1a2b3c4d: 4 3 1 0
closeouts not recorded: 1 of 6 routed tasks started in the last 28 days
```

The last line is for the current project: how many routed tasks started in the last 28 days have no recorded closeout. A falling row means you correct the agent less. A repeated correction counts each time, because the log keeps every capture, also for learnings that were later forgotten or promoted. A correction stored with `global` counts for the project it happened in.

## Left for later

- No count of tasks, so corrections are not yet a rate per task.
- Matching is lexical word overlap. It misses the same idea in different words and does not see two learnings that contradict each other.
- Promotion writes a `rule:` line. Writing a rule into the repo's own `AGENTS.md` or `CLAUDE.md`, and drafting the local skill, are left to the agent and you.
- `learning.log` is not mirrored to Obsidian.
- No per-skill or per-model figures (which route gets corrected most), and no way to export or share learnings with a team.
- The correction check is phrase matching. It misses corrections in other words and can flag a plain request; the agent drops false ones.
- Codex hooks are installed in the same format but need trust in `/hooks` before they run.
