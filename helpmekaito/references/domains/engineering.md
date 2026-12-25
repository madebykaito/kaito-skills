# Engineering: workflow, review, performance

One default per row. "By name": only when the request names it or plainly matches its hint.

## gstack

gstack needs bun; if its skills are missing, say "run ./setup in kaito-skills" and work directly. Any gstack job not listed goes to the `gstack` router. Skills with hooks run only through the Skill tool, so only on Claude.

| Cluster | Default | By name |
|---|---|---|
| Idea or plan before code | `office-hours` (is it worth building) | `spec` (vague intent to spec), `plan-eng-review` (architecture, tests), `plan-ceo-review` (scope; hooks), `plan-design-review` (UI before build), `autoplan` (all reviews; hooks) |
| Testing a running site, API or CLI | `qa` (tests and fixes) | `qa-only` (report only), `browse` (drive a browser), `ios-qa`, `ios-fix` (iOS), `build-check` (checks until green) |
| Landing a change | `review` (pre-landing review) | `gstack-ship` (user types `/gstack-ship`), `land-and-deploy` and `modernize` (user-invoked: tell the user to type the command), `document-release`, `health` (quality dashboard), `merge-queue` (which PRs can land next) |
| Other | `retro` (weekly retrospective); `gstack` routes any gstack job not listed | `complexity-killer` (rank cuts across a whole repo setup), `make-pdf`, `careful`, `freeze`, `guard` (all three have hooks) |

A security audit has no gstack skill: audit the code directly, or use `review` for a diff.

## Review, debugging, tests

| Skill | Use when |
|---|---|
| `systematic-debugging` | A bug, failing test or odd behavior with an unknown cause: root cause before any fix. Bugs found by testing a running site are `qa`. |
| `adversarial-review` | Try to break a diff, PR or branch. Scales to a fan-out where a second vendor helps ([models.md](../models.md)). |
| `test-driven-development` | Building a feature or fix test-first. |
| `using-git-worktrees` | Work that needs its own branch and folder. |

`review` checks a diff is safe to land, `adversarial-review` tries to break it, `ponytail-review` asks only what can be cut. Interface quality of a change is `interface-review` ([interface-rules.md](interface-rules.md)).

## Lean code, MCP, performance

| Skill | Use when |
|---|---|
| `ponytail` | Leanest working code, a mode that stays on. By name: `ponytail-review` (diff), `ponytail-audit` (whole repo), `ponytail-debt` (collect shortcut comments). |
| `mcp-builder` | Building an MCP server and its evals. Not for configuring an existing server. |
| `linear-local-first-architecture` | Designing an app that must feel instant: local-first sync, optimistic updates. Slow from the network. |
| `conductor-rewrite-performance` | A local-first React desktop app with re-render cascades. Slow from rendering. |

## Understanding, building, proving

| Family | Use when |
|---|---|
| [pstack](../bundles/pstack.md) | How or why code works, teach me, where code belongs, design types, refactor, TypeScript, long runs, decision log, several agents, catch me up. |
| [pstack-verify](../bundles/pstack-verify.md) | What a change breaks elsewhere, benchmarks, push one number to a target, stuck process or dump, pixel match, prompt tests, app or formal checks, repeated agent mistakes, trim CLAUDE.md, comments. |

- Smallest change is `ponytail`; same behavior, better structure is pstack.

React and Next.js web performance is `vercel-react-best-practices` ([frontend.md](frontend.md)).
