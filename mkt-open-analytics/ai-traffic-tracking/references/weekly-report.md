---
title: AI Assistant Traffic Weekly Report
description: Analyze assistant-labeled visits, landing pages and optional GEO observations without conflating mentions, citations and traffic
type: spec
date: 2026-10-21
updated: 2026-10-21
---

# AI Assistant Traffic Weekly Report

Use this reference only when the user requests a periodic AI-assistant acquisition report. It governs interpretation and report structure, not credential setup or a particular customer's URL registry. Project-specific source patterns, excluded domains, tracked events and content clusters belong to the project.

## Inputs and comparability

Collect through an available GA4 MCP connection, authorized browser view, user export or optional API collector; no single transport or JSON bundle is required. Record property, hostname, timezone, current and previous date windows, acquisition dimension (first-user or session), source/channel rules, filters, data freshness, completeness and collection method. Compare equally long windows. Keep sitewide traffic and AI-labeled traffic in separate populations. If GA4 coverage began mid-period, mark unavailable days rather than creating a misleading week-over-week percentage. A current/previous value of zero does not justify a percentage change.

Prefer GA4's current AI Assistant channel as a starting segment, then inspect session source/medium, UTM and available referrer. A project registry may identify sources not in the default channel, but its rules and effective date must be disclosed. Match domain boundaries precisely; substring matches can falsely capture unrelated hosts. Never count the same session once from `sessionSource` and again from `pageReferrer`. Referrer evidence is a separate diagnostic, not an attribution accuracy rate or an additive session count.

The observed cohort is **assistant-labeled traffic**, not a measured count of assistant recommendations. Copied UTMs can overcount visits actually shared elsewhere, while absent referrers can undercount assistant clicks. Neither direction makes the cohort a reliable upper or lower bound for recommendations. Keep observed values, derived metrics and source hypotheses separate.

## Measurement layers

| Layer | Evidence | Safe interpretation |
|---|---|---|
| Mention | Dated prompt sample or monitoring output | Assistant mentioned the brand for sampled prompts |
| Citation | Dated answer with a linked URL | Assistant linked a page in sampled answers |
| Traffic | GA4 landing sessions with stated classification | Visitors arrived with measurable source labels |

These layers are not interchangeable. Prompt samples do not establish click-through; GA4 visits do not establish which answer was shown. Note prompt set, geography, account state and collection date when comparing visibility samples with traffic. Avoid claiming GEO lift without a credible baseline and alternative-source checks.

## Report construction

Start with scope and data health: window alignment, registry version, sitewide coverage, AI-labeled source rows, hostname, missing referrers and tracking changes. The optional Open Analytics API bundle uses `parserVersion: 2` and GA4's `dateRange` rows; older API bundles must be recollected, while MCP/browser/export evidence is checked on its own provenance. Then show current/previous assistant-labeled sessions, users only when deduplicated at the cohort grain, source mix, landing pages and optional events. Summing source-level `totalUsers` is not a unique AI-cohort user count. Explain whether top AI landing pages differ from sitewide top pages; the latter are context, not a denominator unless the population matches. `pagePath` sessions cannot be summed across pages into site sessions. Show new/unmatched source candidates separately until verified.

Add a GEO content comparison only when dated mention/citation samples or content-change evidence were supplied. Tie every recommendation to an observed page, source, cohort or measurement gap. Omit sections without supporting data. Do not apply universal green/yellow/red thresholds for AI share, feature-page share or referrer coverage; derive alerts from the site's history and goals.

Label event counts as events, not unique converted users or paid orders. If business outcomes come from a production system, reconcile identities and dates before stating conversion rates. Keep reports, raw exports and credentials private.
