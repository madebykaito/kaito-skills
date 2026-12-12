# Learning

helpmekaito keeps what it learns about this user and this repo, and reads it back at the start of each task. `M=~/.kaito/store/helpmekaito/scripts/kaito-mem.sh`. Design: `docs/learning-loop.md` in the kaito-skills repo.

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

`sh "$M" vote <id> +` when a shown learning helped, `vote <id> -` when it misled you. Votes rank learnings and drive promotion and retirement.

## Closeout result

Complete the assessment even when there is nothing to save. Keep `nothing_to_save` quiet in the final answer. Say when memory is blocked and give the operational reason the writer returned. A user instruction not to retain a learning is `skipped`, with no writer call: record it with `sh "$M" closeout skipped`. The closeout does not create global memory unless the user made its cross-project scope explicit.

`kaito-mem.sh where task` records the start of a routed task, and a `capture` that was assessed (also one the write gate rejected, but not a usage error or a secret) or a `closeout` records its end. The record is best effort and never changes what those commands print. When the next `where task` prints `closeout_missed:`, an earlier routed task in this project has no recorded closeout. Tell the user in one line. If this session still holds that work, review it and capture now. It may also be a task still running in another session, so do not treat it as an error.

## Do not capture

- Secrets, keys, tokens, or text that holds one. The script refuses the common shapes; do not rely on it.
- One-off task state, progress, or anything true only for this task.
- What the repo already records: `AGENTS.md`, `CLAUDE.md`, the README, the brief ([project.md](project.md)).
- Code, diffs, or a guess the user has not confirmed.

## Curate

Run `sh "$M" curate` when `where` prints `curate_due:` (duplicates, a learning to retire, or five stale ones, and no curate this week), or when the user asks what you have learned or asks to clean it up. It only reports. Each line ends with the learning's `[id]`:

- `duplicate: A || B`: keep the clearer one, `sh "$M" forget <id of the other>`.
- `stale:` (not confirmed for 30 days): if it is still true, capture it again, which confirms it; if not, `sh "$M" forget <id>`.
- `promote:` (seen on two days, or voted helpful twice): `sh "$M" promote <id>` turns it into a `rule:` line, which `where` always prints. If it is a procedure of several steps, ask the user whether to save it as a local skill in `.claude/skills/<name>/SKILL.md`; on a yes write it, run `kaito-project.sh record` ([project.md](project.md)) and `forget` the learning.
- `retire:` (voted harmful at least twice, and more harmful than helpful): `sh "$M" forget <id>`.

`forget` and `promote` take an id or the text. Without an id they look in the project file first, then in `global.md`; add `global` or `project` as a last argument to pick one. `forget` moves the entry to the archive: `sh "$M" archive list`, `sh "$M" archive restore <id>`. `sh "$M" compact` is the bigger clean-up ([memory.md](memory.md)).

Never edit or delete a learning any other way, and never forget one the report did not name unless the user asks.

## Measure

`sh "$M" stats` prints corrections per week for the last four weeks, one row per project. Fewer is better. Show it when the user asks whether this is working.
