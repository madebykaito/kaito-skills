---
name: hillclimb
description: "Improve one measurable thing step by step toward a target: freeze a measurement, try one change at a time, keep it only when the number moves. Use for \"make this 50% faster\", \"get the bundle under 200 KB\", \"keep going until the score is above X\". Not for a single known fix."
---

# Hillclimb

One change, one measurement, keep or revert. Never stack untested changes, and never claim a win from reading the code.

1. **Reproduce the complaint.** Find the realistic case (data size, history, state, load) that shows the problem. If no case shows it, fix the reproduction first.
2. **Fix the metric.** Choose one number, which direction is better, and a stop rule: a target plus a limit on attempts or time. Use the user's numbers when given. Otherwise propose them and get a yes.
3. **Build and freeze the measurement.** One command that prints the metric, an error count and a count of the work done. Take the median of several runs. Show that it separates an easy case from the bad one. Vet it with the `benchmark-checklist` skill, then do not change it. If it turns out to be wrong, fix it, throw away the old numbers and measure the baseline again.
4. **Record the baseline.** Save the starting number and a green run of the tests that must keep passing.
5. **Keep a log.** One row per attempt: hypothesis, change, before, after, tests, kept or reverted. Read it before each new attempt. Keep it out of git. The `show-me-your-work` skill has a format.
6. **Loop.** Each hypothesis names a mechanism ("this blocks first paint, so load it later"), not a hope.
   - Try them in this order: stop doing the work, do it once, do it less often, do it later, do it while the user is not waiting, do it in parallel, do it cheaper.
   - Make the change, run the frozen measurement and the tests.
   - Keep it only when the number moves by more than the run-to-run spread and the tests stay green. Otherwise revert all of it.
   - Independent hypotheses can run in parallel, each in its own worktree. Measure them one at a time, because parallel runs disturb each other's timing.
7. **On a stall, change direction.** After several rejects in a row, re-read the source, profile again, combine near misses or try another kind of change.
8. **Stop** when the stop rule is met, or when what is left costs more than it gives. Never move the target to reach it. A win that breaks behavior is reverted. A simpler version that holds the number is kept.

Commit only when the user asked for commits: one per accepted change, staging only the files you changed.

## Report

Give the metric and target, the baseline and final number with the change in percent, how many attempts were kept and reverted, one line per accepted change, the log path, and the next idea you would try.
