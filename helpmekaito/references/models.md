# Models and runners

Read this only when a part of the work is handed off. `M="node ~/.kaito/store/helpmekaito/scripts/kaito-models.mjs"`. No model versions are listed here: a model's tier comes from the family word in its id, and the resolver picks the newest of that family this machine can reach.

## Tiers

| Tier | The work | Family word in the id |
|---|---|---|
| Light | Bulk, mechanical, well specified: fill templates, rename, extract, format. Output fully set by input and template. | `haiku`, `luna`, `hydrogen`, any id with `lite`, `mini` or `nano` |
| Standard | Normal builds and edits from a clear plan. | `sonnet`, `terra`, `flash` |
| Hard | The plan itself is the work, or a mistake would be subtle: architecture, review, debugging. | `opus`, `sol`, `pro`, `argon` |
| Frontier | Long, ambiguous, high stakes. | `fable`, `astra`, `ultra`, `carbon` |

The user's own tier choices in the `preferences` pillar ("Delegating to other agents") win over this table. Size the delegated piece, not the whole request. Between two tiers take the higher one; within a tier raise effort before the tier. The rule lives in `tierOf` in `scripts/kaito-models.mjs`; a new family word goes there and here.

## What stays in the main session

Taste (visual design, copy voice, the final call on a review), anything that needs the conversation so far, and small work. Delegation has a fixed cost: the brief and checking the result.

## When to leave the host

Delegate inside the host first (its own subagents). Use another vendor's CLI when:

1. The user names a model or vendor. If it is not available, say so and stop. Never substitute silently.
2. A review wants a second opinion: a different vendor than the one that wrote the code, hard tier.
3. Bulk work where a light tier elsewhere is clearly cheaper or faster.
4. The task needs a tier the host cannot reach.

Before any cross-vendor call, say in one line which model, which runner and why.

## Picking the model

`$M resolve <vendor-or-runner> <light|standard|hard|frontier>`

- A vendor (`anthropic`, `openai`, `google`, `xai`, or an id's first word such as `kimi`) looks across every agent CLI and prints `<runner> <model-id>`. A runner (`claude`, `codex`, `gemini`, `cursor-agent`, `opencode`, `copilot`, `ollama`) looks only there.
- A line starting `host:` means nothing fits and says why: do the work on the host's model and tell the user that line. With no tier anywhere, use the nearest higher tier in the host, else the host's best, and say so.
- Newest is the highest version in the id; a release beats a preview; an alias such as `opus` counts as newest. Ids with no family word (Grok, most open models) are never picked; use one only when the user names it. `$M tier <id>` prints one id's tier. `scripts/models-available.sh [word]` lists everything.
- A run that fails as unavailable, out of quota or refused: `$M fail <runner> <model-id>`, then resolve again. That model is skipped for the day.
- Found CLIs are cached in `~/.kaito/agents.json`; `$M detect` refreshes it.

## Consent and privacy

Before a call outside the host run `node ~/.kaito/store/helpmekaito/scripts/kaito-usage.mjs consent check <runner> <model>`. `ok`: go on (subscriptions, host subagents, local Ollama). `ask`: the route is billed per token. Ask once, naming the model: "This runs <model> through <runner> and is billed per token. Go ahead?" On a yes run `... consent yes <model>` (holds for the day); on a no stay in the host. How each CLI is told apart is in [usage.md](usage.md).

Never pick a model listed "NO ZDR" or a free tier that trains on inputs unless the user named it; the resolver skips both. Send a delegate only the files the task needs.

## Briefs

Every brief stands alone: goal, files, what done looks like, what not to touch, the skill to load, and "delegated part: do not start God Mode". Pass on the pillar lines and lessons that matter. Check the result yourself; a summary is a claim, not proof. Long runs go in the background.

[God Mode](god-mode.md) reviewers never get the author's reasoning. The stranger gets only the work, who it is for and the rules (change nothing, no God Mode, ask first). Attacker, fact-checker and judge are hard tier; the stranger is standard.

## Runners

Host subagent (default): Claude Code's Agent tool with `model` `haiku`, `sonnet`, `opus` or `fable`; other hosts their own subagent tool. Same workspace and permissions.

Other CLIs start read-only; allow writes only when the task is to edit files. Never pass flags that skip all permission checks (`--dangerously-skip-permissions`, `--force`, `--yolo`, `--allow-all`) unless the user asked.

| Runner | Read-only | Edits files | Models listed by |
|---|---|---|---|
| Claude Code | `claude -p --model <id> --permission-mode plan "<brief>"` | drop `--permission-mode plan` | aliases `haiku`, `sonnet`, `opus`, `fable` |
| Codex | `codex exec -m <id> -s read-only "<brief>"` | `-s workspace-write` | `~/.codex/models_cache.json` |
| Cursor | `cursor-agent -p --mode plan --model <id> "<brief>"` | drop `--mode plan` | `cursor-agent --list-models`; ids carry effort (`-high`) |
| opencode | `opencode run --agent plan --model <provider/id> "<brief>"` | drop `--agent plan` | `opencode models [provider]`; reaches most vendors and OpenRouter |
| Gemini CLI | `gemini -m <id> -p "<brief>"` | add its approval flags | the installed CLI's own files |
| Copilot CLI (untested) | `copilot -p "<brief>" -s --model=<id>` | `--allow-tool=<tool>` per tool | none; pass the id the user names, run `copilot help` first and say it is untested |
| Ollama | `printf '%s' "<brief>" \| node scripts/kaito-ollama.mjs run <model>` | none | the server's pulled models |

`claude`, `codex` and `cursor-agent` flags were verified on 2026-11-16; check `<cli> --help` once per machine for the rest. On Windows a CLI installed only as `.cmd` or `.bat` cannot list models.

### Ollama: local drafts and translation

Free and private: nothing leaves the machine (a model whose name ends in `cloud` is billed and asks). Use it for many small, well specified pieces such as caption drafts, subject-line variants and translation; not for code or judgment. It cannot read the repo, so paste the content in. `$M resolve ollama <light|standard|hard>` places pulled models by size: light up to 4B, standard up to 14B, hard above; no frontier locally.

- Translate: add `--translate-to <code>` (`bn`, `hi`, `ta`, `en`, any ISO 639-1) and send only the text.
- Bulk: `node scripts/kaito-ollama.mjs bulk <model> prompts.jsonl --out results.jsonl --concurrency 2 [--translate-to bn]`. Input lines are a JSON string or `{"id","prompt"}`; output keeps input order, `{"i","id","text"}` or `{"i","error"}`; exit 1 when any line failed; `--timeout <sec>` per request (default 300). A small model's Bengali or Hindi needs a native check.

### API only

With a key but no CLI, a model can still read pasted text and answer (a second opinion on a diff, a copy draft). OpenRouter: `https://openrouter.ai/api/v1/chat/completions` with `OPENROUTER_API_KEY`. xAI: `https://api.x.ai/v1/chat/completions` with `XAI_API_KEY`. Always billed per token. Read the key from the environment inside the command; never print or store it.

## Big builds

Give each whole module to one agent, about five in parallel. Each runs only its own tests. Merge every branch into one, run the full suite once, hand all failures to one fix agent, run the suite once more, ship one PR.
