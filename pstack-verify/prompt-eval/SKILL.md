---
name: prompt-eval
description: "Test whether a change to a prompt, skill or agent instruction makes results better, with blind side-by-side runs against the old version. Use for \"is the new prompt better\", \"did this skill edit help\", \"compare these two prompts\". Not for website A/B tests."
---

# Prompt eval

Compare the new version with the old one on real tasks, without either the runs or the judge knowing which is which. Skip this for a typo or a mechanical fix.

**Cost.** Every run is a separate agent session. Say how many runs you plan and on which models, and wait for a yes. `~/.kaito/store/helpmekaito/references/models.md` has the model picker and the consent rule for billed calls.

## Design it first

1. Write down what is being tested, the tasks, the checks and the result that would make you keep the change. Do this before the first run and do not change it afterwards.
2. Always run the unchanged version beside the new one, on the same tasks and models. If the change adds several things, test them apart so a useless part does not ride along.
3. Pick tasks a user would really ask for. Add one that the change should not affect, to catch a rule that fires too often. Run the old version once to make sure the tasks are neither trivial nor impossible.
4. Prefer checks a script can decide: tests pass, a file exists, a forbidden word is absent. Use a rubric of three to six points only for what a script cannot judge.

## Keep it blind

- Each run gets its own clean folder with an ordinary project name. No "eval", "test", "candidate" or "variant" in a name or prompt it can see.
- The prompt reads like a normal request. Do not ask the agent to list the rules or skills it used, and do not mention other runs.
- The judge sees outputs under neutral labels, never the version or the model.

## Run and judge

1. Run each task at least twice per version, more when results vary.
2. Read the transcripts, not the agent's own summary. Confirm that the new version was really loaded and that the old one never saw it. Report runs that dropped out, and count them.
3. Apply the scripted checks first. If they decide it, stop there.
4. Otherwise use one judge from another vendor when one is reachable, or a fresh session when not. Have it compare each pair twice with the order swapped, and count a changed answer as a tie. Check that the winner is not only the longer one.
5. Read every output yourself. When you and the judge disagree, find out why before you decide.

## Report

Give the versions, tasks and checks, the score per version with the spread, dropouts, the judge's view and yours, and a recommendation: keep, trim or reject. Call a gap smaller than the spread no difference. For writing, include two or three unlabelled pairs so the user can judge for themselves.
