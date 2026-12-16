---
name: pmf-research
description: "Research product-market fit for one product in a launch or campaign folder. Writes a PMF config from the owner's brand, ICP and offers, generates a product-specific PMF research skill with the vendored pmf-skill tool, then runs the communities, competitors, market-behavior and search-trends collectors with the agent's own web search and page fetch. Every finding is a small schema-valid JSON file where each claim has a source URL and a read date. Use when the user wants PMF research, audience or market research before a launch, where buyers gather, what competitors claim, or what people search for."
license: MIT
pillars: [entities]
---

# pmf-research

PMF research for one product, inside a campaign folder (`--campaign <dir>`). It fills the `pmf/` part of that folder:

```
pmf/pmf-skill.yaml                          config
pmf/product-context.md                      copy of the owner's brand, ICP and offers (with --from)
pmf/pmf-<product>/                          generated PMF research skill
pmf/findings/<collector>-<YYYY-MM-DD>.json  one checked finding per collector run
```

The next stage (the audience card) reads only the finding files. Keep them small and structured.

Script: `scripts/pmf.py` (Python 3, standard library only). `generate` runs the vendored [pmf-skill](https://github.com/schmittsfn/pmf-skill) tool in `vendor/pmf_skill` through `uv run`, which fetches its Python packages on first use. Without uv it exits 4 and says to install it. No API keys and no scraper service: the agent does the reading.

## Steps

1. **Init.** `python3 scripts/pmf.py init --campaign <dir> --product "Lumen Tea" --from ~/.kaito/owners/<id>`
   `--from` reads `brand.md`, `icp.md` and `offers.json` from the owner folder (see the `business` skill). It prefills the value line and the segments, and copies all three into `pmf/product-context.md`. Without `--from`, or when a file is missing, the output prints `gap=` lines and the config holds `# gap:` comments. It never overwrites an existing config (exit 3).
2. **Fill the config.** Close each gap from the owner's records or by asking the user. Delete the `# gap:` line once it is filled. Add competitors the owner already names. Never invent a fact to close a gap. `examples/` holds two upstream configs; `acme-tasks.yaml` shows phased segments.
3. **Generate.** `python3 scripts/pmf.py generate --campaign <dir>`. It refuses while a gap is left (exit 3), then runs upstream `generate` and `validate` and prints `skill=<dir>/pmf/pmf-<product>` and `validate=ok`.
4. **Run each collector,** one per task or subagent: `communities`, `competitors`, `market-behavior`, `search-trends`. For one collector the agent reads `pmf/pmf-skill.yaml` and one file, `pmf/pmf-<product>/references/<collector>.md`, and writes JSON that matches `schemas/<collector>.schema.json`. It does not read the whole generated skill or the other collectors' references. Use the host's own web search and page fetch.
5. **Check and store.** `python3 scripts/pmf.py finding check <file> --campaign <dir>`, fix what it names, then `python3 scripts/pmf.py finding add --collector <c> --file <file> --campaign <dir>`. That stores `pmf/findings/<c>-<run_date>.json`, with `-2`, `-3` for a second run on the same day. It never overwrites.
6. **Status.** `python3 scripts/pmf.py status --campaign <dir>` prints one `collector=<c> findings=<n> latest=<date> age_days=<n>` line per collector with findings and `missing=<list>`.

## Evidence rules

`finding check` enforces these, on top of the collector schema:

- Every source has the `url` it was read at and an `observed_date`, the day it was read. No date after the run date.
- Every `source_ids` entry names a source in `sources`.
- Customer language is quoted word for word. A `user_originated` wording holds the customer's exact words in double quotes, never a paraphrase into marketing speak.
- A claim with no source is marked unverified: its `quality_gate` status is not `accepted_finding` and its reason codes include `unsourced`. It is never counted as evidence. An evidence signal with no source is refused; cite it or drop it.
- Nothing is invented to fill a gap. If the reading found nothing, say so with `no_new_information` or `insufficient_input`.
- A finding file stays under 64 KB.

## Exit codes

0 ok, 1 error (upstream tool failed, no generated skill yet), 2 usage, 3 refused (config exists, gaps left, finding breaks a rule), 4 uv or the `PMF_SKILL_CMD` tool not found.

`PMF_SKILL_CMD` replaces the uv command, for tests.

## Upstream

`vendor/pmf_skill` is pmf-skill at commit `e25de69`, MIT (see `../LICENSE`), with no changes. Its data folder holds a bootstrap interview skill (`data/agent_skills/bootstrap-pmf-skill/`); this skill's `init` replaces it, so do not install it.
