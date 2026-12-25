---
name: principles
description: "Twenty-three engineering principles, each with the moment it applies. Use when a decision needs a principle (\"what is the right principle here\", \"apply prove it works\"), or when another skill names one: laziness protocol, model the domain, fix root causes, prove it works and others."
---

# Principles

Find the moment you are in, read that entry in full, then apply it. Read one or two entries, not all of them. When an entry shaped a decision, name it and say what it changed. The project's rules and the user's instructions win over every entry.

## Design and scope

Full text: [references/design.md](references/design.md)

| Principle | Apply when |
|---|---|
| Laziness Protocol | sizing a diff, or tempted to add an abstraction or layer |
| Foundational Thinking | choosing core types and data structures before logic |
| Redesign From First Principles | fitting a new requirement into an existing design |
| Attack the Premise | two or more fixes that share one premise have failed |
| Subtract Before You Add | ordering an addition, refactor or rewrite |
| Minimize Reader Load | code is hard to trace |
| Outcome-Oriented Execution | a planned rewrite or migration with phases |
| Experience First | a product, UX or scope tradeoff |
| Exhaust the Design Space | a new interaction or architecture with no precedent |
| Build the Lever | work that a script could do or prove |

## Architecture

Full text: [references/architecture.md](references/architecture.md)

| Principle | Apply when |
|---|---|
| Model the Domain | stateful logic, or the same branches repeated across files |
| Boundary Discipline | wiring validation, error handling or framework adapters |
| Type System Discipline | designing types or a function signature |
| Make Operations Idempotent | commands or loops that meet crashes and retries |
| Migrate Callers Then Delete Legacy APIs | a new internal API while old callers exist |
| Separate Before Serializing Shared State | several actors may write the same file, branch or object |

## Verification

Full text: [references/verification.md](references/verification.md)

| Principle | Apply when |
|---|---|
| Prove It Works | before calling a task done |
| Fix Root Causes | debugging |
| Sequence work into verifiable units | multi-step work, and ordering commits |
| Test Behavior, Not Implementation | writing, changing or keeping a test |
| Explain the Number | before you measure, or trust a number |

## Working method

Full text: [references/working.md](references/working.md)

| Principle | Apply when |
|---|---|
| Guard the Context Window | large outputs, long files or fan-out |
| Encode Lessons in Structure | writing the same instruction a second time |
