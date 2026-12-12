# The learning loop

`helpmekaito` records what it learns while it works for you and reads it back at the start of the next task, so it works more the way you do in each repo. This is the first version.

Everything stays on your machine, in the memory folder (`~/.kaito/memory`, or `memory.path`). Nothing is sent anywhere or shared between users. If you turned on the Obsidian mirror, the project file and `global.md` are mirrored to your own vault like any other note.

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
| `global.md` | Learnings about you that hold in every repo (`learn ... global`). |
| `learning.log` | One line per saved or confirmed learning: `<date> <project slug> <kind>`. Only `stats` reads it; `compact --apply` drops lines older than 90 days. |
| `projects/.archive/<slug>.md`, `.archive/global.md` | Replaced, merged and retired entries. Never loaded; `archive list` and `archive restore <id>` read them. |

Kinds: `correction` (you corrected the agent), `preference` (how you like things done), `worked` (an approach you confirmed), `failed` (a route, skill, runner or model that failed), `convention` (a repo rule that is written nowhere).

A promoted learning becomes a `rule: <text>` line in the same file. The files are plain text. You can read, edit or delete lines by hand.

## Capture

Every routed task ends with a durable-learning assessment. When it finds one eligible item, the agent sends it to `kaito-mem.sh capture <kind>` on standard input. The writer reconciles it with what is stored: the same topic and scope replaces the old learning (`updated`), the same text or 80% of the same words confirms it once per day (`confirmed`, or `already_present` on the same day), anything else is added (`saved`). A write gate refuses status and noise (`rejected: <reason>`): under 20 or over 300 characters, ticket ids, commit hashes, words like done, merged or today, and home paths. The closeout reports failed persistence honestly. A task with no eligible item ends with `kaito-mem.sh closeout nothing_to_save`, which prints the word and writes nothing to memory.

A skipped closeout is reported at the next routed task. `where task` records each routed task's start in `~/.kaito/closeout/`, and `capture` or `kaito-mem.sh closeout nothing_to_save|skipped` closes it. If a task is still open when the next one starts, `where task` prints `closeout_missed:` and marks it missed. This is not a host hook. Tasks carry no id, so a miss can be a task still running, and closing a recovered lesson can hide a miss by that same task. Two starts at the same moment can lose one line.

Project scope is the default. Global scope requires the user to say that a correction or preference applies across projects. The writer does not store one-off task progress, secrets, code, diffs, or unverified deductions. `helpmekaito/references/learning.md` defines the exact capture rules.

`learn` remains for explicit or separately confirmed learning. Repeating it raises the count and date as before. Automatic closeout retries on the same day do not add another confirmation. `+`, `#` and a dot inside a word are kept in comparison, so `C++`, `C#` and `Node.js` stay apart.

If capture reports that memory is read-only, check write access from the running host. On a fresh Codex CLI session, `--add-dir` can grant access to the configured memory directory under the workspace-write sandbox. The `.lock` folder records the writer's pid, host and start time. A lock older than a minute, or one whose writer has exited on this machine, is removed with a notice, so a force-quit does not block later writes. The lock coordinates sessions on one machine; a synced folder can still produce conflict copies, which `where` reports in one `conflicts:` line.

Text that looks like a secret is refused: `token: x`, `password is x`, bearer tokens, common key prefixes (`sk-`, `ghp_`, `glpat-`, `AKIA`, `xox?-`), PEM blocks, JWTs, and any run of 32 or more characters that mixes letters and digits. That last rule also refuses a full commit hash. The check is a net, not a guarantee.

## Apply

`helpmekaito` runs `kaito-mem.sh where task` at the start of every routed task. The output fits one byte budget (6000 by default, `memory.where_bytes`). After the header and tracker lines it prints:

1. `rule:` lines of the project, the owner and `global.md` (twelve, then `rules_more:`).
2. Up to ten learnings: seven from the project or owner, three from `global.md`, ranked by votes, times seen and the last confirmation.
3. Facts, newest first, one per topic.
4. `more: <n> entries not shown` for whatever did not fit; `kaito-mem.sh show` lists everything.

Each entry ends with its `[id]`. Entries scoped to a path, skill or tool load only through `where --path <file>`, `--skill <name>` or `--tool <name>`. `MEMORY.md` and the archive are never printed, and the repo's local skills show as a count (`where --skills` lists them).

The agent uses them to pick the route, the skill and the model, and passes the relevant ones to work it hands off. A rule is settled. A learning yields to what you say now. `kaito-mem.sh vote <id> +|-` records whether a shown learning helped.

## Curate

`kaito-mem.sh curate` reports and changes nothing:

- `duplicate:` two learnings with the same text, or sharing at least 60% of their distinct words.
- `stale:` not confirmed for 30 days or more.
- `promote:` seen on two days, or voted helpful twice.
- `retire:` voted harmful twice or more, and more often than helpful.

`where` prints `curate_due:` when there is such work and curate has not run in seven days. The agent then acts with explicit commands, one learning at a time:

- `kaito-mem.sh forget <id or text> [global|project]` moves one entry to the archive. Without the last word it looks in the project file first, then in `global.md`. `archive restore <id>` undoes it.
- `kaito-mem.sh promote <id or text> [global|project]` turns one learning into a `rule:` line, which is always printed and never goes stale.
- A learning that is a procedure of several steps can become a local skill in the repo's `.claude/skills/`. The agent asks first, writes the skill, and `kaito-project.sh record` lists it as a `local_skill:` line.

`kaito-mem.sh compact` is a deterministic clean-up, a dry run unless `--apply`: it merges near duplicates (adding their counts), keeps one fact per topic, archives single-seen learnings and untopiced facts not confirmed for 60 days, drops index lines of missing files and old log lines, and lists project files whose folder is gone. `--apply` keeps a `.bak` of each file it changes.

Nothing is deleted without one of these commands. A write goes to a temp file renamed into place, so one that fails part way leaves the file as it was and logs nothing.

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
