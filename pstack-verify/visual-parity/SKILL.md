---
name: visual-parity
description: "Make a UI match a baseline pixel for pixel, checked by image diff: a framework or CSS migration that must not change how a screen looks, or two implementations that must be identical. Use for \"match the old screen exactly\" and \"migrate this without any visual change\"."
---

# Visual parity

The baseline is the spec. An image diff decides, not your eye. For taste or polish, use the design skills instead.

1. **Capture the baseline before you change anything.** Screenshot each component or screen in every state that matters: empty, full, hover, focus, error, light and dark, and each width the product supports. Without a baseline you cannot claim parity.
2. **Make the screenshots repeatable.** Fix the viewport, pixel ratio, fonts, data, clock and random values, and turn animations off. Screenshot the unchanged version twice. The two sets must match exactly. If they do not, fix the setup first.
3. **Protect the check.** Do not edit the baseline, loosen the threshold, mask an area or restructure a component to make a diff pass. If the baseline itself looks wrong, stop and ask.
4. **Move one component at a time.** Shared pieces go first, because everything else depends on them. After that, independent components can run in parallel, each in its own worktree with one owner.
5. **Diff each one.** Any nonzero diff is a fail. Look at where the pixels differ, find the property that causes it, and fix that. Repeat until the diff is zero. If a difference cannot be removed, such as text drawn by another engine, show it to the user and let them accept it by name.
6. **Check behavior too.** Click, type and tab through the component. Equal pixels do not prove equal behavior.

## Report

List each component with its states and diff result, the baseline folder, the command that reruns the comparison, any difference the user accepted, and what is left.
