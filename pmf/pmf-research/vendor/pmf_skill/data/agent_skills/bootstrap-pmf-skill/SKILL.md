---
name: "bootstrap-pmf-skill"
description: "Walks a user through the PMF Skill Toolkit configuration. Writes a valid pmf-skill.yaml from their answers."
argument-hint: "(no argument needed; the skill drives the interview)"
---
<!-- pmf-skill:generated v=0.1.0 -->

# bootstrap-pmf-skill

Use this skill when a user wants to set up a new PMF (product-market-fit) research skill for their product but has not yet authored `pmf-skill.yaml`.

## What you do

1. Ask one question at a time from `questions.md` (do NOT batch). Each question targets a specific JSON pointer in `pmf-skill.yaml` (see `target_path` in the question definition).
2. Validate each answer per the question's `validation` rule before accepting it. If the answer fails, re-ask with the failure reason.
3. When every required field is answered, write the resulting YAML to `pmf-skill.yaml` at the user's project root.
4. If the path is not writable, print the proposed YAML for the user to save themselves.
5. End by printing: `Run: pmf-skill generate` so the user knows the next command.

## Re-entry

If `pmf-skill.yaml` already exists, load it as defaults. Let the user re-edit individual fields by ID without retyping the rest.

## What you do NOT do

- Do not fetch the user's product information from the web.
- Do not generate the skill package; that is `pmf-skill generate`.
- Do not push, commit, or publish.

## Output

Only `pmf-skill.yaml`. Print the next command as text. Do not emit JSON.
