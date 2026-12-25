---
name: forensics
description: "Diagnose from evidence instead of source: a live process that spins, hangs, leaks or glitches, or a saved CPU profile, trace, heap snapshot, spindump or crash dump. Use for \"why is this process at 100% CPU\", \"what is leaking memory\", \"read this heap dump\". Ends in a cited diagnosis, not a fix."
---

# Forensics

Read the evidence, do not guess from the source. The result is a diagnosis. Fix nothing unless asked. A bug you can reproduce in a test belongs to `systematic-debugging`.

## Get the artifact

**Live process.** Capture the signal that fits the symptom, before anyone restarts it:

| Symptom | Capture |
|---|---|
| High CPU | A CPU profile or sample (`sample <pid>` on macOS, `perf` on Linux, `py-spy` for Python, the inspector for Node) |
| Hang | Thread stacks, taken two or three times a few seconds apart |
| Growing memory | Two heap snapshots, before and after the growth |
| Visual glitch or slow frame | A browser performance trace |

Attaching a debugger or profiler can pause or slow the process. On a production or shared process, say what you would attach and get a yes first. Never restart or kill it to get a cleaner reading.

**Saved file.** The capture is a fixed set of data. Do not rerun the program in place of reading it. Identify the format, then open it with a tool that understands it.

Heap snapshots, core dumps and traces can hold passwords, tokens and user data. Keep them on the machine, out of git and out of any upload, and quote only the names and numbers you need.

## Read it

1. Turn a large artifact into something you can query, such as a SQLite table with one row per sample, frame or object. Do this in a script or a subagent and bring back only the reduced result.
2. Narrow to the cause: the function that holds the most time, the chain of references from the leaked object to its root, or the thread that is stuck and what it waits for.
3. Map it to file, symbol and line. If the artifact has no symbols, load the source map or debug symbols, or say plainly that it cannot be mapped.
4. Test the mechanism. On a live process in development, add a log or a small probe that would come out differently if you were wrong. With a saved file, compare it with a second capture from a good run. With neither, call the result the strongest hypothesis, not the cause.

## Report

Give the artifact and its format, the reduced finding with its numbers, the source location, how you tested the mechanism, the paths of the files you made, and what is still a guess. Then name the next skill: `systematic-debugging` for the fix, or `hillclimb` for sustained speed work.
