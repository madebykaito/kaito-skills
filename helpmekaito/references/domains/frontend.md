# Design and frontend

Building and reviewing interfaces as a whole. For one visual treatment see [visual-styles.md](visual-styles.md). For exact rules per discipline see [interface-rules.md](interface-rules.md). For motion see [motion.md](motion.md).

| Skill | Use when | Not when |
|---|---|---|
| `frontend-design` | Building new UI or reshaping existing UI that must not look generic: aesthetic direction, typography, deliberate choices. The default builder. | Reviewing existing UI. |
| `impeccable` | A full design pass on a frontend: shape, critique, audit, polish, harden, or a `DESIGN.md` design system. Also native iOS and Android screens. | A single narrow rule question: use the matching `better-*` skill. |
| `design-taste-frontend` | A company, product or landing site where the user asks for taste or anti-slop. Brings its own kit of sections, photos and icons, and a checker that runs the page in a real browser (needs Node 22+ and Chrome; in Claude Code a Stop hook holds the task until the checks pass). | A full staged design workflow: `impeccable`. |
| `stitch-design-taste` | Writing a `DESIGN.md` for Google Stitch. | A `DESIGN.md` for this codebase: `impeccable`. |
| `image-to-code` | A site where the look matters most: it generates design images first, then codes to match them. | Images only, no code: `imagegen-frontend-web` in [media.md](media.md). |
| `web-design-guidelines` | A quick compliance review of UI code against the Web Interface Guidelines. | A ranked, cross-discipline verdict: `better-interface`. |
| `vercel-react-best-practices` | Writing or reviewing React or Next.js code for performance: data fetching, bundles, re-renders. | Local-first desktop apps: see [engineering.md](engineering.md). |
| `tailwind-v4` | Setting up, upgrading or debugging Tailwind v4 in a real project. | Tailwind inside a HyperFrames video: `tailwind` in [video.md](video.md). |
| `app-store-screenshots` | App Store, Google Play, AppGallery and Vision Pro marketing screenshots, plus looping creative MP4s. | Faux product UI for a web page: `stageshow`. |
| `stageshow` | Faux product UI for marketing: app windows, dashboards, phones, cursor-driven demos. | The real product UI. |
| `prototype` | The user wants several real variants of one UI piece to flip between. User-invoked: suggest it, the user types `/prototype`. | One clear direction is already chosen. |
| `pick-ui-library` | Choosing a library for a frontend task. User-invoked: suggest it. | The project already has the library. |
| `learn-taste` | Turning this session's design corrections into lasting rules. User-invoked: suggest it. | No corrections were given. |
| `break-ui` | Stress-testing a UI with worst-case data. | Functional QA: `gstack` in [engineering.md](engineering.md). |
| `mobile-native` | A web app feels like a website on a phone: sticky hover, `100vh`, input zoom, safe areas. | React Native: `animate-expo` in [motion.md](motion.md). |

Overlap rule: `frontend-design` and `impeccable` both build. Use `frontend-design` for a fresh build from a brief. Use `impeccable` when there is an existing frontend to critique, polish or systematize, or when the user wants its staged workflow.

Overlap rule: `design-taste-frontend` also builds. It is the pick only when the user asks for taste, anti-slop or that skill by name. Otherwise a fresh build is `frontend-design` and existing UI is `impeccable`. Do not run two of the three on one task. On Codex `design-taste-frontend` does not load (its Stop hook is Claude Code only): use `frontend-design` there.

Pairs:
- New UI: `frontend-design`, then `better-interface` for the verdict, then `break-ui`.
- Existing UI that looks off: `impeccable`, with `better-ui` for exact values.
