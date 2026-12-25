---
name: figure-it-out
description: "Design and run an auditable playbook when no narrower skill fits: a large migration, an ambitious multi-part change, or work the user reviews after stepping away. Use for \"figure it out\" and \"do this while I am away\"."
---

# Figure it out

When the task matches no playbook, design one. The deliverable before any code is the workflow itself: a sequence of phases that scales rigor to the task, runs the scientific method, and leaves a decision trail a human can audit after stepping away.

## Start

Open a task list whose first item is to read the `principles` skill. Then add the phases below.

## Phase A: Frame

Ground first, then commit. Don't start the run until you can state:

- The definition of done as a falsifiable predicate (prove it works, in `principles`).
- Scope, quantified: rough units and effort, plus the blockers grounding surfaced.
- The rigor level, biased high. One-way doors and high blast radius get more. Reversible low-stakes steps get less. Rigor is gates and artifacts, not "try harder".

Present the framing, the tradeoffs and the phase list from Phase B, and get the user's yes before the run starts. After the yes, work inside the plan proceeds without check-ins. A new decision, an irreversible step, a deploy or a message to someone outside the run goes back to the user.

## Phase B: Design the workflow

Decompose into atomic, independently-landable units. Sequence riskiest-unknown-first. Scaffold and verification come before features (foundational thinking).

- Build the verification harness before the work, with the baseline captured from the pre-change state, so the check reads as "old value vs new value".
- For one-way-door design decisions, run the `architect` skill, and offer `arena` when the design is contested. Skip it for mechanical work whose shape is already concrete. A second arena over a settled design is over-engineering (laziness protocol).
- Decide what fans out. Parallelize only across seams, and give each worker its own worktree or branch (separate before serializing shared state). Don't over-fan. Pick each subagent's model per `~/.kaito/store/helpmekaito/references/models.md`.
- Write the designed phase list down. That list is what the human reviews.

Then execute the design. Add its steps to the task list as concrete items between the Phase C and Phase D entries. Run each under the Phase C loop discipline, and weave the Phase D log through them, a row as each step lands, rather than saving the whole trail for the end.

## Phase C: Run the loop

Each unit is an experiment. State the hypothesis, make the smallest change, measure against the predicate on the real artifact, keep it if it advanced, revert it if it didn't. Sequence verifiable units: verify each unit before starting the next, not by batching checks at the end.

- Verify by inspecting the artifact, never a self-report. When something passes too easily, suspect the observation method before the system.
- Pair delegated work with a judge. If a worker games the gate, reset and harden the contract. If the gate itself is wrong, fix the gate in its own change rather than routing around it.
- A verdict is VERIFIED, NOT VERIFIED, or INCONCLUSIVE. Inconclusive is not a pass. Don't hide a negative.

## Phase D: Keep the audit trail

Log the run with the `show-me-your-work` skill. Commit the trail when a reviewer needs it in the pull request. The trail plus the diff is what lets the human come back and trust the work.

## Phase E: Verify and hand back

Check the whole against the Phase A predicate on the real product, not just the harness. Encode any recurring correction as a gate, a lint rule, a check, or a script (encode lessons in structure).

**Reply:** the playbook you designed, the rigor level and why, the decision-trail path, what's verified against the predicate, and what's still open.
