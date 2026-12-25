---
name: how
description: "Explain how code works and where new code belongs. Use for \"how does X work\", a walkthrough before changing something, and placement or ownership questions (\"where should this live\", \"which package owns this\"). For the reasons behind code use why."
---

# How

Explore the codebase to answer "how does X work?" questions.

A question that one or two files answer needs no subagent: read them and answer with `file:line` references. If the project has a CodeGraph index, call `codegraph_explore` before searching files.

If the scope is ambiguous, state your interpretation and explore. The user can redirect.

## 1. Explain

For a subsystem, spawn one read-only subagent (the `Explore` agent in Claude Code, a read-only subagent elsewhere) that explores and explains in one pass. Give it the user's question and this brief:

> You are writing an architectural explanation for a senior engineer. Explore the codebase and write an explanation that a senior engineer unfamiliar with this area could read and walk away with a solid mental model. They should understand the architecture well enough to start working in it confidently. Do not edit files. Cite `file:line` for each claim.

## 2. Present

Present the subagent's output. Light edits for clarity or context from the conversation are fine. Do not substantially rewrite it.
