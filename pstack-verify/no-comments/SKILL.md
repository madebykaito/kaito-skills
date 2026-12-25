---
name: no-comments
description: "Remove needless code comments before review, using a reviewer that did not write them, and fix the workarounds those comments were hiding. Use for \"strip the comments\" and \"clean up the comments in this diff\"."
---

# No comments

A reviewer that did not write the code removes comments that do no work and flags the code those comments excuse. You check its report and fix what it flagged.

## Scope

Use the caller's files or diff. Otherwise use the current diff against the base branch, including the working tree.

## Steps

1. Spawn one fresh subagent. Its brief is [references/comment-reviewer.md](references/comment-reviewer.md) in full, plus the scope. Do not add your own opinion of the comments.
2. Read its report and its diff. Undo any edit to application code, any edit outside the scope, and any deletion that one of the listed exceptions protects. Restore a comment only when you can name the exception and show it is true today. For a comment marked `IMPORTANT` or `do not remove`, trace the symbol it names, or use the `why` skill on it, before you accept the deletion.
3. If the report breaks its own rules, undo it and run it once more with the failure named. If the second report fails too, stop and tell the user.
4. Fix the small flags yourself: delete a dead path, drop a parameter, use the real API. If a flag needs a new shape, sketch it with the `architect` skill first.
5. Make the smallest root-cause fix inside the scope. When the root cause is outside it, report it and leave it.
6. A comment that states a constraint ("do not change this wording", "talk to X first") stays until something enforces it. Offer the cheapest type, runtime check, test or lint that would. Delete the comment only after the user agrees and the check exists.

## Report

Give the number of comments deleted, the ones you restored and why, the fixes, the checks you offered, and what is still open.
