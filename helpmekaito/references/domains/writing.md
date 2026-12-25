# Writing and copy

Marketing copy and prose. Interface text (buttons, errors, empty states) belongs to `better-writing` in [interface-rules.md](interface-rules.md).

| Skill | Use when | Not when |
|---|---|---|
| `copywriting` | Writing or rewriting marketing copy for a page: homepage, landing, pricing, feature, about. | The copy exists and only needs tightening: `copy-editing`. |
| `copy-editing` | Existing marketing copy needs review, polish or proofreading. | Nothing is written yet: `copywriting`. |
| `ogilvy` | The copy has to sell: positioning, headlines, promises, ads, long-form persuasion. | Neutral docs or UI text. |
| `stop-slop` | Any prose reads as AI-written and needs the tells removed. Its Kaito addition `kaito-media.md` covers on-screen text and spoken scripts for Reels, and the tells of generated media. | The problem is the argument, not the phrasing. A Reel script lint is `video-script`; judging stills and clips is `shot-judge`. |
| `internal-comms` | Writing for people inside a company: 3P updates (progress, plans, problems), leadership or status reports, newsletters, FAQs, incident reports, project updates. | Copy for customers or the public: `copywriting`. Brand posts and emails for an owner: `business`. |
| `taste-copywriting` | Plain words written in place on a site or app being built: hero, buttons, forms, errors, dashboard labels, in English or German. Or the user asks for taste copy by name. | A full marketing page draft from a brief: `copywriting`. Selling copy: `ogilvy`. |
| `technical-writing` | A README, guide, RFC, PR description or commit message. | |
| `sharpen`, `reframe` | Rewrite a prompt to go deeper; learn the expert words for an idea. | Testing a prompt: engineering. |
| [mkt-content](../bundles/mkt-content.md) | A new article, a translation, or a podcast, video or visual content plan. | Page copy: `copywriting`. |

Pairs:
- New page copy: `copywriting`, then `stop-slop` as the last pass.
- A headline or positioning problem: `ogilvy` first, then `copywriting`.
- An internal update: `internal-comms`, then `stop-slop` as the last pass.
- Words in a `design-taste-frontend` build: `taste-copywriting`. Interface text outside one stays with `better-writing`.
- Copy for a specific page type: read [pages.md](pages.md) for the structure skill, which decides what copy is needed.
- A new article is `article-content`; revising one for search is `content-optimization` ([go-to-market.md](go-to-market.md)).
