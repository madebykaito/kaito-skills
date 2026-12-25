---
name: swarm
description: "Split work across parallel agents, or race them, and return one report. Use for \"swarm this\", parallel coverage, races and wide exploration. Costs several times one run, so it asks first unless the user named it."
---

# Swarm

## Cost

This starts several agents and costs several times one run. If the user did not name this skill, say in one line how many agents and which models you would start, and wait for a yes. A plan the user approved that names the agent count is a yes.

## Start

Open a task list with one entry per phase before launching anything.

1. Frame
2. Fan out
3. Aggregate
4. Report

## Phase A: Frame

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape. Partition into slices, race N workers on identical briefs, or mix both. For a race or mixed shape, declare `first pass`, `rank all`, or `best-of` before spawning.
3. Pick the worker model: the cheapest tier that does the slice well, per `~/.kaito/store/helpmekaito/references/models.md`. For a model race, name each arm's model up front.
4. Give each worker its own writable output when it writes. When workers verify or measure commits, each brief names the exact SHAs. A measurement brief also names the method (sample count, what one sample is, order). The worker records both in its result.

## Phase B: Fan out

Spawn all N workers in one message, in the background. Workers that write files each get their own git worktree. Run about five at a time, and never let several workers run a full test suite on one machine at once.

When a worker must start from a branch other than the default one, name the branch or commit in its brief and tell it to check that out first.

Every brief stands alone. Include the goal, scope, exact slice or race arm, how to verify, and what to report. Reports use `PASS`, `ISSUES`, or `BLOCKED` with evidence. A worker that can prove a defect reports `ISSUES` and lists every issue it can prove, not only the first.

If a worker drops out, proceed with N-1 and note it.

## Phase C: Aggregate

Read the terminal results. Drop a result that does not record the SHAs and method its brief names, and respawn that worker once. After a second miss, record a gap. A gap does not count as a pass. For coverage, every required slice needs a result. For a race, apply the selection rule declared up front. Use first pass, rank all, or best-of. Do not paste raw worker dumps.

## Phase D: Report

Return one consolidated in-chat report with a result table, issue one-liners, gaps or dropouts, and the race rule when used.
