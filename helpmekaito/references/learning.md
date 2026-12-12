# Learning

helpmekaito keeps what it learns about this user and this repo, and reads it back at the start of each task. This is the one reference for writing memory; facts and file layout are in [memory.md](memory.md). `M=~/.kaito/store/helpmekaito/scripts/kaito-mem.sh`. Design: `docs/learning-loop.md` in the kaito-skills repo.

## Apply

`kaito-mem.sh where` prints `rule:` lines and up to ten `learn:` lines (seven project, three global), ranked by votes (help minus harm), then times seen, then the last confirmation. Each ends with its `[id]`. Learnings scoped to a path, skill or tool print only with `where --path <file>`, `--skill <name>` or `--tool <name>`; run that before you edit such a file or hand work to that skill. Follow them in the route, the skill choice, the model choice and the output, and pass the ones that matter to a skill or model you hand work to. A `rule:` is settled. A `learn:` yields to what the user says now.

## Capture

At the closeout of every routed task, assess whether the completed work produced a durable learning. One eligible learning is captured at a time, written so it makes sense in a month with no other context.

| When | Command |
|---|---|
| The user corrects you: wrong route, wrong skill, wrong output, "no, do it this way" | `printf '%s' "<what to do instead>" | sh "$M" capture correction` |
| The user states how they like things done for this project | `printf '%s' "<text>" | sh "$M" capture preference` |
| The user confirms an approach that was not the obvious one | `printf '%s' "<approach, and for what>" | sh "$M" capture worked` |
| A route, skill, runner or model fails or gives a poor result | `printf '%s' "<what, and what to use instead>" | sh "$M" capture failed` |
| You find a rule of this repo that is written nowhere | `printf '%s' "<text>" | sh "$M" capture convention` |

- Add `--topic <kebab-key>` when the learning answers one question (`test-command`, `release-branch`): a later capture with the same topic replaces it. Add `--scope path:<glob>`, `skill:<name>` or `tool:<name>` when it only matters there. To correct a learning you can see, add `--replaces <id>`.
- Add `global` only when the user explicitly says the preference or correction applies in every project: `printf '%s' "<text>" | sh "$M" capture preference global`. Everything else stays with the project.
- `capture` reconciles before it writes and prints one word. `saved`: a new learning. `updated`: it replaced the learning with the same topic and scope (or the `--replaces` one), which moved to the archive. `confirmed`: a learning with the same text, or 80% of the same words, was seen again on a new day; its count and date went up. `already_present`: it was already confirmed today, nothing changed. `rejected: <reason>` (exit 65): the write gate refused it (see [memory.md](memory.md)); rewrite it as a lasting rule, or skip it. Any other output is a failure: nothing may be represented as saved.
- `nothing_to_save` is the closeout result when the assessment finds no eligible learning, not a writer result: record it with `sh "$M" closeout nothing_to_save`, which writes nothing to memory.
- Explicit `learn <kind> "<text>"` remains for when the user asks to record or confirm a learning. Each repeat raises the count, also on the same day, and it skips the write gate.

To decide yourself instead of the automatic match: `sh "$M" propose "<text>" [--topic <t>]` prints up to five near entries with ids and a `suggest:` line. Then `printf '%s' "<text>" | sh "$M" apply add <kind>`, `printf '%s' "<text>" | sh "$M" apply update <id>`, `sh "$M" apply confirm <id>` or `sh "$M" apply retire <id>`. Like `capture`, `apply` closes the task.

## Closeout

Complete the assessment even when there is nothing to save, then end with one `closeout`: `sh "$M" closeout saved` after captures, `closeout nothing_to_save` when nothing is durable, `closeout skipped` when the user said not to keep it (no capture then). Keep `nothing_to_save` quiet in the final answer. Say when memory is blocked and give the operational reason the writer returned. The closeout does not create global memory unless the user made its cross-project scope explicit.

`closeout` prints its result word, then what is left to judge:

- `vote:` the lessons loaded for this task that have no vote. `sh "$M" vote <id> +` if it helped, `-` if it misled you or the user corrected it, `0` if it did not matter. An unvoted lesson is left as it is. Votes rank learnings and drive promotion, retirement and the guard ladder.
- `inbox:` possible corrections the prompt hook saw in the user's words (below). A `[matches <id>]` lesson is one the correction may contradict: vote it `-`.

`sh "$M" closeout status` prints the task state on its own: `open=`, `routed=`, `session=`, `start=`, `loaded=`, `unvoted=`, `inbox=`.

## The task ledger

`where task` records the start of a routed task in `~/.kaito/closeout/` (per machine), with the time, the host session id when a hook gave one, and the ids `where` printed. `where --skill <name>` marks the task as routed, and starts one when none is open. A `capture` that was assessed (also one the gate rejected, not a usage error or a secret), `learn`, `note`, `apply` or `closeout` closes it. The record is best effort and never changes what those commands print.

A second `where task` in the same session, or within 15 minutes of an open start that has no session id (`closeout.window_minutes` in `~/.kaito/config.json`), reuses the open task. Otherwise the open task is marked missed, and `where task` prints `closeout_missed:` and `closeout_backfill:`. Tell the user in one line. If this session still holds that work, capture from it now. It may also be a task still running in another session, so do not treat it as an error.

Only the lead session opens and closes a task. A subagent does not run `where task` or `closeout`; the lead puts the lessons it needs in the brief.

## Host hooks

`./setup` adds hooks for Claude Code and Codex (`kaito-hook.mjs`); `./setup --no-hooks` or `"hooks": false` in `~/.kaito/config.json` turns them off.

- SessionStart prints the `where` output as context and opens the session (not yet a routed task). Do not run `where task` again for that session's first task.
- UserPromptSubmit checks the prompt for correction phrasing ("no,", "don't", "I said", "you forgot", "not X, use Y") and keeps a short excerpt in the inbox, never in memory. `sh "$M" inbox list`, `inbox drop <n>`, `inbox clear`. Capture a lasting one with `printf '%s' "<what to do instead>" | sh "$M" capture correction --src correction`, then clear the inbox.
- Stop: when a routed task of this session is still open, the hook asks once for the closeout.
- PreCompact keeps the open task, its lesson ids and the user's corrections in the summary. SessionEnd only marks the session ended.

Without hooks (other hosts, or turned off) the next `where task` reports the miss as above.

## Do not capture

- Secrets, keys, tokens, or text that holds one. The script refuses the common shapes; do not rely on it.
- One-off task state, progress, or anything true only for this task.
- What the repo already records: `AGENTS.md`, `CLAUDE.md`, the README, the brief ([project.md](project.md)).
- Code, diffs, or a guess the user has not confirmed.

## Curate

Run `sh "$M" curate` when `where` prints `curate_due:` (duplicates, a learning to retire, or five stale ones, and no curate this week), or when the user asks what you have learned or asks to clean it up. It only reports. Each line ends with the learning's `[id]`:

- `duplicate: A || B`: keep the clearer one, `sh "$M" forget <id of the other>`.
- `stale:` (not confirmed for 30 days): if it is still true, capture it again, which confirms it; if not, `sh "$M" forget <id>`.
- `promote:` (seen on two days, or voted helpful twice): `sh "$M" promote <id>` turns it into a `rule:` line, which `where` prints ahead of learnings while it is in scope, not guarded, within the twelve-rule cap and within the byte budget. If it is a procedure of several steps, ask the user whether to save it as a local skill in `.claude/skills/<name>/SKILL.md`; on a yes write it, run `kaito-project.sh record` ([project.md](project.md)) and `forget` the learning.
- `retire:` (voted harmful at least twice, and more harmful than helpful): `sh "$M" forget <id>`.
- `guard:` (a rule that could be checked instead of remembered): see the guard ladder below.

`forget` and `promote` take an id or the text. Without an id they look in the project file first, then in `global.md`; add `global` or `project` as a last argument to pick one. `forget` moves the entry to the archive: `sh "$M" archive list`, `sh "$M" archive restore <id>`. `sh "$M" compact` is the bigger clean-up ([memory.md](memory.md)).

Never edit or delete a learning any other way, and never forget one the report did not name unless the user asks.

## Guard ladder

A lesson climbs while it keeps mattering: fact, then lesson (scoped with `--scope`), then `rule:` (`promote`), then a checklist line in the skill's `SKILL.md`, then a script, test or hook that checks it. `curate` prints `guard:` for a rule that reads like a mechanical check (a command, a path glob, "always run", "never", "before commit") or that was voted harmful at least once although it was loaded. Those are suggestions: ask the user, write the checklist line or check yourself, then record it with `sh "$M" guard <id> "<path or short note>"`. A guarded entry is no longer loaded by `where`; `show` still lists it with `status=guarded`. Never edit a `SKILL.md` or add a check script on a `guard:` line alone.

## Measure

`sh "$M" stats` prints corrections per week for the last four weeks, one row per project. Fewer is better. Show it when the user asks whether this is working.
