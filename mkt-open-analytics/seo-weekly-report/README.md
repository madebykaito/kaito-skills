---
title: SEO Weekly Report Package
description: Entry point for the full GSC and GA4 weekly report workflow and its optional Bing and Referral modules
type: index
date: 2026-10-21
updated: 2026-10-21
---

# SEO Weekly Report Package

Use [SKILL.md](SKILL.md) for the report workflow. It owns the full two-period SEO weekly report in Open Analytics. The Python `weekly-organic-performance` workflow is a smaller one-window page summary, not a second version of this package.

The report accepts Analytics MCP, authorized in-app browser/computer-use observations, user exports, or API data. [Evidence intake](references/portable/evidence-intake.md) defines the common provenance contract; `scripts/` are an optional API collection adapter, not the report's required entry point. Project-independent examples remain in `config/`, optional execution blocks in `templates/`, and mode-specific rules in `references/portable/`. Real configuration, credentials, collected data, and reports stay outside the public repository or in ignored private paths.

The Google and Bing API collectors were migrated from an existing standalone package. Their code and bundle contract are preserved here, but live provider access has not been revalidated in Open Analytics. Run the bundle validator and review freshness, completeness, hostname, page matching and date scope before using a generated report.
