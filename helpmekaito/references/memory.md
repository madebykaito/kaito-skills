# Memory

helpmekaito keeps what it learns about the user and each repo, and reads it back at the start of each task. `M=~/.kaito/store/helpmekaito/scripts/kaito-mem.sh`; `sh "$M" dir` prints the memory folder (`memory.path` in `~/.kaito/config.json`, default `~/.kaito/memory`).

## Where things live

| What | Where | Written by |
|---|---|---|
| The user, their rules, what is open, businesses, voice, how they ask | `handoff/` pillars: `founder.md`, `preferences.md`, `state.md`, `entities.md`, `voice.md`, `prompt-log.md`, index `00-start-here.md` | `sh "$M" pillars ...`, and global captures |
| Counters for pillar lines (seen, votes, last confirmed) | `handoff/.meta.json` | `capture`, `vote`, `promote`, `forget` |
| Repo facts, learnings and rules | `projects/<slug>.md` | `note project`, `capture`, `learn` |
| One business owner's memory | `owner.md` in the owner's memory folder | the same commands with `--owner <id>` |
| Index, archives, task boards | `MEMORY.md`, `.archive/`, `projects/.archive/`, `managers/`, `tasks/` ([tasks.md](tasks.md)) | the scripts |

The pillars are plain prose with no ids, so they read well when pasted into a web chat. `global.md` is the old home of cross-project memory: `sh "$M" global migrate` moves every entry into the pillars (rules, corrections and preferences into `preferences.md`, facts into `founder.md` "Machine and tools"), merges near duplicates into the line they repeat, and archives `global.md` as `.archive/global-<date>.md`. `where` prints a `global:` line while it waits.

## Where a new fact goes

When `"native_memory": true` keeps Claude Code auto-memory on too, kaito memory stays the source of truth for anything another agent or machine needs: user rules, preferences and repo facts. Leave Claude Code memory to Claude's own notes, and do not save the same fact in both.


`sh "$M" closeout` prints this list each time, so this file need not be read for it:

- Rule or correction: `preferences.md`. `printf '%s' "<text>" | sh "$M" capture correction global` (or `preference`); `--section "<heading>"` picks the section, otherwise it is matched by keyword, else "While working".
- Repo fact: the project file. `sh "$M" note project "<text>" [--topic <t>]`.
- Change in what is open: `state.md`. `sh "$M" pillars state --file <file>` (overwrite, never append).
- Entity change: `entities.md`. `sh "$M" pillars set entities "<section>" "<line>"`.
- Wording habit: `voice.md`. `sh "$M" pillars set voice "<section>" "<line>"`.

Use `global` only when the user says it applies in every project. Everything else stays with the project.

## Read

`sh "$M" pillars load --skill <name> --task "<prompt>"` prints the pillars a task needs. The session hook runs `pillars load --core preferences`, which prints only "Before acting", "While working" and "Approval and safety" under a `user rules` line (`pillars.budget.hook`, default 1600 bytes). Add `--after-hook` to the routed load to leave those sections out; drop it when no hook printed them. `sh "$M" where` prints the project within a byte budget (`memory.where_bytes`, default 6000; the session hook's `where --hook` uses `memory.hook_bytes`, default 2400): the header (`slug=`, `project_file=`, `indexed=`, `closeout_missed:`, tracker and board lines, `codegraph:`, `local_skills:`, `conflicts:`, `curate_due:`, `global:`), then project and owner rules, up to ten learnings ranked by votes, times seen and last confirmation, then facts newest first, one per topic. Each entry ends with its `[id]`. The header is held to the budget too; what does not fit is counted in the last `more:` line. `sh "$M" show [--topic <t>] [--type fact|learn|rule]` lists every entry with its counters, pillar lines included.

Entries scoped to a path, skill or tool print only with `where --path <file>`, `--skill <name>` or `--tool <name>`; run that before you edit such a file or use that tool. `pillars load --skill <name>` runs the skill one for you: it marks the task as routed and prints the skill's lessons after the pillars. A `rule:` is settled. A `learn:` yields to what the user says now.

## Capture

At the closeout of every routed task, assess whether the work produced a durable learning, and capture one at a time, written so it makes sense in a month:

| When | Kind |
|---|---|
| The user corrects you | `correction` |
| The user states how they like things done | `preference` |
| The user confirms an approach that was not the obvious one | `worked` |
| A route, skill, runner or model fails | `failed` |
| A rule of this repo that is written nowhere | `convention` |

`printf '%s' "<text>" | sh "$M" capture <kind> [global] [--topic <t>] [--scope path:<glob>|skill:<name>|tool:<name>] [--replaces <id>]` prints one word: `saved`, `updated` (the same topic, or `--replaces`, moved to the archive), `confirmed` (the same text or 80% of its words, seen again on a new day), `already_present` (confirmed today already) or `rejected: <reason>` (exit 65). Any other output is a failure: never report it as saved. `learn <kind> "<text>"` records an explicit confirmation and counts every repeat. To decide yourself: `sh "$M" propose "<text>"`, then `apply add|update <id>|confirm <id>|retire <id>`.

The write gate refuses, with `rejected:` and exit 65, text under 20 or over 300 characters, ticket ids, commit hashes, status words (done, merged, WIP, PR #n, currently, today, this session), home paths and, for a pillar line, code. `--force` skips the gate for project lines only, never the secret check. Never store secrets, code or diffs, one-off progress (tasks live in `tasks/`), what the repo already records (`AGENTS.md`, `CLAUDE.md`, the README, the brief in [project.md](project.md)), or a guess the user has not confirmed. If memory is read-only, carry on; do not retry.

## Closeout

End every routed task with one closeout: `closeout saved` after captures, `closeout nothing_to_save` when nothing is durable (keep that quiet in the answer), `closeout skipped` when the user said not to keep it. It prints the result word, the destinations above, then:

- `vote:` lessons loaded for this task with no vote. `sh "$M" vote <id or text> +` if it helped, `-` if it misled you, `0` if it did not matter. Pillar lines take votes too.
- `inbox:` possible corrections the prompt hook saw in the user's words. Capture a lasting one with `capture correction --src correction`, then `inbox clear`; `inbox drop <n>` drops a false one.

`where task` (or the session hook) opens a routed task in `~/.kaito/closeout/` (per machine, never synced); `capture`, `learn`, `note`, `apply` and `closeout` close it. A task with no closeout shows as `closeout_missed:` on the next start: tell the user in one line and capture from it if this session did that work. Only the lead session opens and closes tasks; a subagent gets the lessons it needs in its brief. Pass `--session <id>` to `where`, `vote`, `closeout` and `inbox` when the hook gave one.

## Curate

Run `sh "$M" curate` when `where` prints `curate_due:` or the user asks what you have learned. It only reports: `duplicate:` (keep the clearer, `forget` the other), `stale:` (capture it again if true, else `forget`), `promote:` (`sh "$M" promote <id>` makes it a rule), `retire:` (`forget` it) and `guard:` (a rule a check could enforce: with the user's yes, write the checklist line or check, then `sh "$M" guard <id> "<path or note>"`; `where` stops loading it). `forget` and `promote` take an id or the text; add `global` or `project` to pick one. A forgotten pillar line leaves its pillar and goes to `.archive/pillars.md`. Never edit memory any other way.

`sh "$M" compact` lists a bigger clean-up (near duplicates merged, one fact per topic, old unconfirmed entries archived, dead index lines, sync conflict copies) and `compact --apply` makes it, keeping a `.bak` of each changed file. `sh "$M" stats` prints corrections per week.

## Backup and restore

`sh "$M" backup [--label <text>]` copies the whole memory folder, and the promoted skills in `~/.kaito/local-skills`, to a sibling `memory-backup-<date>[-<label>][-<n>]` with `kaito-backup.json` (file count, bytes, sha256 per file), reads every copy back against it, and prints the path and the exact restore command. Files iCloud has not downloaded stop the backup; download them and run it again. `sh "$M" restore <date|path>` checks the backup and says what it would do; add `--yes` to move the memory folder to `memory-pre-restore-<timestamp>` and put a checked copy of the backup in its place (the same for `local-skills`, when the backup holds it). A backup that does not match its manifest is refused.

## Project file

`sh "$M" slug` prints the project's slug: the repo name and a hash of its `origin` remote (host and path, no credentials), so every checkout of one repo shares `projects/<slug>.md`. A repo with no network remote uses its folder name and path hash. A folder of repos is a workspace: `where` loads the memory of up to five child repos kaito knows (with `--task "<text>"`, the ones it names) and the owner bound to the folder; project writes are refused there. A `capture correction` that says not, instead, archived and the like retires the older facts it contradicts (`superseded:` names them; `archive restore <id>` undoes it), and `--supersedes <id>` names one. Old per-checkout files merge in on first use; `sh "$M" merge <old-slug>` merges one by hand.

Entry lines: a fact `- <date> <text>`, a learning `learn: <kind> <seen> <last confirmed> <text>`, a rule `rule: <text>`, each may end in `<!-- id=... -->` metadata. Keyed lines (`tracker:`, `board:`, `brief_fp:`, `local_skill:`, `codegraph:`) are written by their own commands: `set board|brief_fp`, `codegraph-decision`, `local-skills`, `brief`, and `kaito-tasks.sh` for trackers.

## Owner memory

Business work for one owner adds `--owner <id>` (from `kaito-owner.mjs resolve`): `where`, `capture`, `learn`, `note owner`, `forget` and `promote` then read or write that owner's `owner.md` only. `global` with `--owner` is refused. The owner file is not indexed or mirrored.

## Sync and Obsidian

Writes go through a temp file renamed under `.lock`; a busy lock exits 74. `where` and `compact` report sync conflict copies (`name 2.md`, `conflicted copy`) in the memory folder, `projects/` and `handoff/`; merge them by hand. When `obsidian.enabled` is true the scripts mirror `MEMORY.md`, `global.md`, project, board, task and `handoff/` pillar files to Obsidian; do not also write them through an Obsidian MCP.
