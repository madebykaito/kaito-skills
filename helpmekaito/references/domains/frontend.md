# Design and frontend

Interfaces as a whole. One look: [visual-styles.md](visual-styles.md). Exact rules: [interface-rules.md](interface-rules.md). Motion: [motion.md](motion.md).

| Skill | Use when |
|---|---|
| `frontend-design` | The default builder: new UI, or reshaping UI that must not look generic. |
| `impeccable` | An existing frontend to critique, polish, harden or systematize; a `DESIGN.md`; native iOS and Android screens. |
| `design-taste-frontend` | Only when the user asks for taste, anti-slop or the skill by name. Has a Claude Code Stop hook, so on Codex use `frontend-design`. |
| `ui-research` | Researching how the best products solve a component or flow before building; ends in one recommendation. |
| `break-ui` | Stress-testing UI with worst-case data. |
| `mobile-native` | A web app that feels like a website on a phone: hover, `100vh`, input zoom, safe areas. |
| `vercel-react-best-practices` | React or Next.js performance: data fetching, bundles, re-renders. |
| `tailwind-v4` | Tailwind v4 in a real project (in a HyperFrames video use `tailwind`). |
| By name | `stitch-design-taste` (a `DESIGN.md` for Google Stitch), `image-to-code` (design images first, then code), `web-design-guidelines` (quick guideline check), `app-store-screenshots` (store screenshots, creative MP4s), `stageshow` (faux product UI for marketing). |
| [mkt-pagina](../bundles/mkt-pagina.md), [mkt-bricks](../bundles/mkt-bricks.md), [mkt-components](../bundles/mkt-components.md) | Inside an existing site. Pagina: one more page (about, blog, legal, docs, 404). Bricks: one component (hero, CTA, pricing table, footer) or a component audit. Components: favicon, slug, brand visuals. |
| User-invoked, suggest only | `prototype` (variants to flip between), `pick-ui-library`, `learn-taste` (turn design corrections into rules). |

Run one of `frontend-design`, `impeccable`, `design-taste-frontend` per task, never two.

Pairs: new UI is `frontend-design`, then `better-interface`, then `break-ui`. Existing UI that looks off is `impeccable` with `better-ui` for exact values.
