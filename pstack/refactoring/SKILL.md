---
name: refactoring
description: "Restructure code without changing what it does: pin the behavior first, move in small steps, and prove the result is the same. Use for \"clean this up\", \"refactor X\", \"split this module\", renames and API reshapes that must not change behavior."
---

# Refactoring

The structure changes. The behavior does not. If the cleanup uncovers a real bug or a missing feature, report it and keep it out of this change. For a large migration across many areas, use the `figure-it-out` skill.

1. **Pin the behavior.** Trace the code and its callers to learn what they rely on. Then write a characterization test, a snapshot or a script that compares outputs, and see it pass on the old code. Where coverage already exists, run it and check that it would fail if the behavior changed. A type check or lint is not a pin.
2. **Name what the structure is missing.** Look for a state machine hiding in booleans, a table hiding in branches, or a type hiding in loose parameters. If the code is already clear and local, leave it alone and say so. The new shape must remove branches or invalid states.
3. **Name the target shape.** Say what the modules, types and calls would look like if you built this today. If the target crosses a function boundary, sketch it with the `architect` skill and show it before you move code.
4. **Subtract first.** Delete dead code, one-caller wrappers, repeated validation and orphan references before you add the new shape.
5. **Move in small steps.** Keep the pin green after each one. For an API change, move every caller and delete the old API in the same change when no outside user depends on it. Check each rename in strings, docs and config as well as code, because a symbol rename misses those.
6. **Prove it is the same.** Run the pin, then run the real thing. For a larger change, compare old and new outputs on recorded input.
7. **Check it was worth it.** A reader should have fewer layers to trace or less state to hold. If not, revert it and say so.
8. **Order the commits.** The pin first, then the deletions, then the reshape, each one green on its own. Commit only when the user asked for commits.

## Report

Say what changed shape, which check held the behavior, how you proved the result is the same, what a reader no longer has to follow, and what you reverted or left out.
