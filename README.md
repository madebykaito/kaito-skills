# Kaito Skills

One memory and one rule set for Claude Code, Codex, Cursor and Grok, in every folder. Plus 300+ agent skills for design, motion, copy, SEO, video, 3D and 2D renders, marketing and code review.

**Before.** Memory said the content calendar lived in one sheet. You moved to a new sheet and said so in another chat. A week later, started from a folder that holds several repos, the agent loaded no project memory and wrote to the old, archived sheet.

**After.** Your correction replaces the old fact instead of sitting beside it. Every session in every agent loads kaito memory first, in a repo or in a folder of repos. A write to a sheet, doc, mail or tracker whose name says archive, old, backup or "copy of", or that memory marks superseded, stops and asks you first.

```bash
git clone https://github.com/madebykaito/kaito-skills.git && cd kaito-skills && ./setup
```

What it does on your machine:

- **Kaito comes first.** Setup puts a short block at the top of `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` and `~/.grok/AGENTS.md`: kaito memory and rules win any conflict. Cursor gets the same block from its session hook.
- **One memory.** Claude Code's own auto-memory is turned off and its notes are copied into kaito memory once. Set `"native_memory": true` in `~/.kaito/config.json` to keep both on. Facts, lessons and your seven [memory pillars](#memory-pillars) live in one folder you can sync or keep in Obsidian.
- **Corrections win.** "Use the Q4 sheet, not Main, which is archived" retires the old fact. It stays in the archive and comes back with one command.
- **States your intent first.** `helpmekaito` reads the request, writes one `Intent:` line, then picks the skills and the model for each part.
- **God Mode for hard work.** Ask for God Mode, or hand over a complex task, and `helpmekaito` sets pass/fail checks, compares three approaches, has the result reviewed by a stranger, an attacker and a fact-checker, and fixes what holds up. It uses about four extra agents when the host has subagents. Simple tasks stay direct.
- **The work is the proof.** 27 render kits were run end to end on an M5 Max; results are in [the 2.1.0 verification report](docs/verification-2.1.0.md). Run them yourself.

Each skill is a folder with a `SKILL.md`. The agent reads the description and loads the skill when the task matches, or you call it by name: `/better-ui`.

Works on macOS and Linux. Windows is untested. Docs: [install](docs/install.md), [using the skills](docs/using-skills.md), [how it works](docs/how-it-works.md), [troubleshooting](docs/troubleshooting.md).

## Quick start

macOS and Linux:

```bash
git clone https://github.com/madebykaito/kaito-skills.git
cd kaito-skills
./setup
```

Windows, in PowerShell (needs Git for Windows and Node; `setup.ps1` tells you what is missing):

```powershell
git clone https://github.com/madebykaito/kaito-skills.git
cd kaito-skills
.\setup.ps1
```

Then open a new Claude Code session and ask:

```text
/helpmekaito build a pricing page for a three-tier SaaS plan
```

```text
/better-ui polish the settings screen
```

```text
Review this diff and try to break it before I ship.
```

Call a skill by name, describe the task and let the agent pick, or let `helpmekaito` route it. See [using the skills](docs/using-skills.md).

### Claude Code packs

Install a pack in Claude Code with its marketplace command. Run the normal setup for the shared store and command-line tools.

```text
/plugin install business --marketplace madebykaito/kaito-skills
/plugin install studio --marketplace madebykaito/kaito-skills
/plugin install channels --marketplace madebykaito/kaito-skills
/plugin install design --marketplace madebykaito/kaito-skills
/plugin install engineering --marketplace madebykaito/kaito-skills
/plugin install research --marketplace madebykaito/kaito-skills
```

## Setup

`setup` needs `git`, `node` and `npm`. It does this:

- Copies every skill into `~/.kaito/store` (override with `KAITO_HOME`).
- Links skills per agent. Claude Code gets every skill, hidden from the model's skill list (you still type `/name`) except `helpmekaito`, your hot list and skills with hooks, which stay listed by name. `helpmekaito` loads the hidden ones by path. Codex gets `helpmekaito` plus the hot list. Cursor gets the same as Codex in `~/.cursor/skills`, only when `~/.cursor` exists. The hot list is the `hot` array in `~/.kaito/config.json`.
- Copies each skill family into one store folder and links its skills by name.
- Builds `gstack` in the store and links it for Claude Code. Needs [bun](https://bun.sh).
- Installs `@colbymchenry/codegraph` at the version in `codegraph.version` and connects it to Claude and Codex.
- Makes your seven memory pillars from blank templates, or moves older ones to the current layout. See [Memory pillars](#memory-pillars).

The listing is a `skillOverrides` entry per skill in `~/.claude/settings.json`: `user-invocable-only` by default, or `name-only` when `"listing": "names"` is set in `~/.kaito/config.json`. Run `./setup --upgrade` after changing it. Your other settings and any value you set yourself are kept, and `--uninstall` removes only the entries setup added.

Setup lists skills you already have under the same name as a kaito skill, and Claude Code plugins that ship one. It asks before replacing a skill (yours is moved to `~/.kaito/backup`, not deleted) or disabling a plugin. The default is no, and a no leaves your copy in place. See [install](docs/install.md#skills-and-plugins-with-the-same-name).

It also sets up tasks: which task manager you use (Trello, Plane, Linear, Obsidian, Asana, Jira, other, none), where memory lives (`memory.path`, default `~/.kaito/memory`, can be inside an Obsidian vault), Trello, Plane or Linear credentials through `kaito-tasks.sh login`, and, if you agree, a sync of your boards' structure and IDs into local memory. With no terminal this stays pending and helpmekaito finishes it in chat on first use. It never asks for a key in chat.

It asks before each optional step. With no terminal, the default is used.

| Prompt | Default |
|---|---|
| Install codegraph and connect it to Claude and Codex | yes |
| Add `.codegraph` to your global git ignore | yes |
| Allow rules for kaito scripts and `~/.kaito` in Claude settings | no |
| `ponytail` always-on SessionStart hook | no |
| Let Codex write to `~/.kaito` | no |
| Prompt capture for the weekly review (asked once) | no |

It always does these, without asking:

- Puts the kaito precedence block first in `~/.claude/CLAUDE.md`, in `~/.codex/AGENTS.md` when `~/.codex` exists and in `~/.grok/AGENTS.md` when `~/.grok` exists. An older one-line nudge is replaced. Your own lines stay below it.
- Sets `autoMemoryEnabled` to `false` in `~/.claude/settings.json` and copies Claude Code's memory files into `imported/claude/` in your memory folder, once. Each is saved as a project fact when its project folder is known. `--uninstall` puts the setting back. With `"native_memory": true` in `~/.kaito/config.json`, setup leaves auto-memory on and skips the import.
- Prints what kaito cannot switch off: host permission checks, the sandbox and approval for sends, posts and shared-doc writes.

It also adds the helpmekaito learning-loop hooks to Claude Code, to Codex when `~/.codex` exists, to Cursor when `~/.cursor` exists and to Grok Build (`~/.grok/hooks/kaito.json`) when `~/.grok` exists. `--no-hooks` leaves them out ([install](docs/install.md#learning-loop-hooks)).

Flags:

| Flag | Effect |
|---|---|
| `--yes` | Take the default without asking. |
| `--upgrade` | Re-install without asking anything. Every earlier answer is kept and no optional step is turned on. |
| `--no-hooks` | Leave out the learning-loop hooks, now and on later runs (`"hooks": false` in `~/.kaito/config.json`). |
| `--capture on\|off` | Turn prompt capture on or off without being asked. With no terminal and no flag it stays off. |
| `--duplicates` | Ask again about same-name skills and plugins you said no to. |
| `--no-gstack` | Skip the gstack build and links. |
| `--no-codegraph` | Skip the codegraph install. |
| `--uninstall` | Remove our links, the store, and the settings and config edits setup made. Put back the skills and plugins setup replaced. |
| `--purge` | `--uninstall`, and delete `~/.kaito` too. |

`KAITO_ANSWERS="perms=y,ponytail=n"` answers prompts by key (`codegraph`, `gitignore`, `perms`, `ponytail`, `codexwrite`, `capture`, `tasks_manager`, `tasks_memory`, `tasks_vault`, `tasks_boards`, `tasks_discover`, `tasks_change`). It beats `--yes`. Secrets are never taken from it.

Upgrades are automatic. At the start of a task `helpmekaito` looks for a newer release, at most once a day, moves your clone to that release tag and runs `./setup --upgrade` in the background, so your task does not wait. A later task says what changed. It never asks. To be asked first or to turn it off: `sh ~/.kaito/store/helpmekaito/scripts/kaito-self.sh mode ask` or `mode off`. Or say "upgrade kaito" in chat. If you `git pull` by hand, run `./setup` again.

To uninstall, run `./setup --uninstall`, or say "uninstall kaito" in chat: it shows what would be removed and asks first.

Only one setup runs at a time. It stops before changing anything if `settings.json` or `state.json` is not valid JSON.

## Memory pillars

The pillars are seven Markdown files that tell every agent who you are and how you work. They live in `handoff/` in your memory folder (`~/.kaito/memory` unless you moved it):

| File | Holds |
|---|---|
| `00-start-here.md` | What to load, which source wins, where a new fact goes. |
| `founder.md` | You: accounts, people, machine and tools, working hours. Pointers to credentials, never values. |
| `preferences.md` | How you want agents to work, including which model tier does which job. |
| `state.md` | What is open now. Overwritten, never appended, under 4 KB. |
| `entities.md` | One short block per business, client or product. Brand voice, ICP and offers stay in the owner folder (`~/.kaito/owners/<id>/`). |
| `voice.md` | How you write as yourself, per channel. |
| `prompt-log.md` | Your recurring asks, reusable prompts and corrections. |

Setup takes one of three paths:

- **New:** no pillars yet. It makes all seven from blank templates and says your first session fills them. That session asks one short batch of questions, using what is already on the machine (memory, `CLAUDE.md`, `AGENTS.md`) first.
- **Missing:** some files are gone. It makes only those. An existing pillar is never overwritten.
- **Older layout:** it backs up the whole memory folder to `memory-backup-<date>-pre-pillars` beside it, then adds the missing sections and keeps every line. Once per machine it also moves the old `global.md` into `preferences.md` and `founder.md` and archives it.

An upgrade, automatic or by hand, runs the same steps.

helpmekaito loads `founder`, `preferences` and `state` for every routed task, plus `entities`, `voice` or `prompt-log` when the skill or task needs them. It loads matching sections, not whole files, inside a byte budget. A line ending in `(inferred)` is a guess until you confirm it.

At session start the hook prints the "Before acting", "While working" and "Approval and safety" sections of `preferences.md` (up to 1600 bytes), so your rules also reach sessions that never route a task. The routed load then leaves those sections out.

For a web chat app that cannot read files, `kaito-mem.sh pillars export --task "<what you are doing>"` prints one Markdown bundle to paste in. It ends with a note asking the chat to hand back any new fact as exact lines for you to add.

`python3 ~/.kaito/store/business/scripts/kaito-voice.py <sent-mail export>` adds a line about your own email habits to `voice.md`. With `--owner <id>` it writes that brand's voice into the owner folder instead.

### Prompt capture, telemetry and the weekly review

helpmekaito keeps a local log of each routed task in `~/.kaito/telemetry/routes.jsonl`: the skill and model it picked, the pillar sections it loaded, the outcome, retries and token counts. It stays on this machine, outside the memory folder, and is never sent anywhere.

Prompt capture is separate and off until you say yes. Setup asks once in a terminal; `--capture on|off` answers for scripted runs. When it is on, the text of each prompt you type is kept in `~/.kaito/telemetry/prompts.jsonl` with keys, tokens and passwords replaced by `[redacted]`, and lines older than 90 days are dropped. Turn it off with `kaito-mem.sh capture off`; `capture status` shows the setting.

About once a week, the first session prints `review: due`. The review reads the log and the captured prompts and proposes changes: a routing fix, a pillar line, a skill or a rule. Each proposal waits for your `review apply <id>` or `review reject <id>`. Applied changes go to your pillars and your own `~/.kaito/config.json`, never to the repo.

## Skills

Skills sit in bundles, one folder per source or family. A bundle lists its skills, each with a domain and a one-line use, in its `bundle.json`. `helpmekaito/references/bundles/` has one index per bundle. The block below is generated from those files.

<!-- kaito:begin skills -->
Generated by `node tools/build-catalog.mjs` from each `bundle.json`. Edit those files, not this block.

### Bundles

| Bundle | Skills | License |
|---|---|---|
| [`anthropic`](helpmekaito/references/bundles/anthropic.md) | 7 | Apache-2.0, also in each skill's `LICENSE.txt` |
| [`better`](helpmekaito/references/bundles/better.md) | 9 | MIT |
| [`bora`](helpmekaito/references/bundles/bora.md) | 4 | MIT, stated in its README; the repository ships no license file of its own |
| [`campaign`](helpmekaito/references/bundles/campaign.md) | 5 | MIT |
| [`effects`](helpmekaito/references/bundles/effects.md) | 23 | MIT |
| [`growth`](helpmekaito/references/bundles/growth.md) | 22 | MIT |
| [`higgsfield`](helpmekaito/references/bundles/higgsfield.md) | 9 | MIT |
| [`hyperframes`](helpmekaito/references/bundles/hyperframes.md) | 15 | Apache-2.0 |
| [`instagram`](helpmekaito/references/bundles/instagram.md) | 2 | MIT |
| [`marketing`](helpmekaito/references/bundles/marketing.md) | 3 | MIT |
| [`mkt-bricks`](helpmekaito/references/bundles/mkt-bricks.md) | 4 | MIT |
| [`mkt-channels`](helpmekaito/references/bundles/mkt-channels.md) | 7 | MIT |
| [`mkt-components`](helpmekaito/references/bundles/mkt-components.md) | 3 | MIT |
| [`mkt-content`](helpmekaito/references/bundles/mkt-content.md) | 5 | MIT |
| [`mkt-open-analytics`](helpmekaito/references/bundles/mkt-open-analytics.md) | 8 | MIT |
| [`mkt-pagina`](helpmekaito/references/bundles/mkt-pagina.md) | 2 | MIT |
| [`mkt-paid-ads`](helpmekaito/references/bundles/mkt-paid-ads.md) | 11 | MIT |
| [`mkt-platforms`](helpmekaito/references/bundles/mkt-platforms.md) | 9 | MIT |
| [`mkt-research`](helpmekaito/references/bundles/mkt-research.md) | 6 | MIT |
| [`mkt-seo-content`](helpmekaito/references/bundles/mkt-seo-content.md) | 20 | MIT |
| [`mkt-seo-technical`](helpmekaito/references/bundles/mkt-seo-technical.md) | 9 | MIT |
| [`mkt-strategies-brand`](helpmekaito/references/bundles/mkt-strategies-brand.md) | 20 | MIT |
| [`mkt-strategies-structure`](helpmekaito/references/bundles/mkt-strategies-structure.md) | 2 | MIT |
| [`motion`](helpmekaito/references/bundles/motion.md) | 19 | MIT |
| [`ops`](helpmekaito/references/bundles/ops.md) | 5 | MIT |
| [`performance`](helpmekaito/references/bundles/performance.md) | 2 | not confirmed: no license text was vendored |
| [`pmf`](helpmekaito/references/bundles/pmf.md) | 1 | MIT |
| [`ponytail`](helpmekaito/references/bundles/ponytail.md) | 4 | MIT |
| [`pstack`](helpmekaito/references/bundles/pstack.md) | 15 | MIT |
| [`pstack-verify`](helpmekaito/references/bundles/pstack-verify.md) | 14 | MIT |
| [`render-2d`](helpmekaito/references/bundles/render-2d.md) | 11 | Per kit, see AUTHORS.md |
| [`render-3d`](helpmekaito/references/bundles/render-3d.md) | 16 | Per kit, see AUTHORS.md |
| [`render-cloud`](helpmekaito/references/bundles/render-cloud.md) | 5 | Per kit, see AUTHORS.md |
| [`research`](helpmekaito/references/bundles/research.md) | 17 | MIT |
| [`sales`](helpmekaito/references/bundles/sales.md) | 4 | MIT |
| [`studio`](helpmekaito/references/bundles/studio.md) | 13 | MIT |
| [`superpowers`](helpmekaito/references/bundles/superpowers.md) | 3 | MIT |
| [`taste`](helpmekaito/references/bundles/taste.md) | 7 | MIT |
| [`vercel`](helpmekaito/references/bundles/vercel.md) | 2 | MIT |

### Start here

| Skill | Use when the user wants to |
|---|---|
| [`helpmekaito`](helpmekaito/) | route a task to the right kaito skill, track tasks, or upgrade and report on kaito-skills |

### Writing and copy

| Skill | Use when the user wants to |
|---|---|
| [`stop-slop`](stop-slop/) | remove AI writing tells from prose, on-screen text or spoken scripts |
| [`internal-comms`](anthropic/internal-comms/) | write updates, status reports, newsletters, FAQs or incident reports for people inside a company |
| [`ogilvy`](bora/ogilvy/) | make copy sell: positioning, headlines, promises, ads or long-form persuasion |
| [`copy-editing`](growth/copy-editing/) | tighten or proofread existing marketing copy |
| [`copywriting`](growth/copywriting/) | write or rewrite marketing copy for a page |
| [`article-content`](mkt-content/article-content/) | draft blog posts, guides and long-form articles |
| [`podcast-marketing`](mkt-content/podcast-marketing/) | plan a podcast launch, guest pitches and show notes |
| [`translation`](mkt-content/translation/) | translate or localize marketing content in other languages |
| [`video-marketing`](mkt-content/video-marketing/) | plan video strategy, scripts and short-form repurposing |
| [`visual-content`](mkt-content/visual-content/) | plan social visuals, diagrams, carousels and aspect ratios |
| [`technical-writing`](pstack/technical-writing/) | write docs, a README, an RFC or a PR description |
| [`sharpen`](pstack/sharpen/) | rewrite a prompt so the task goes deeper |
| [`reframe`](pstack/reframe/) | learn the expert words for their idea |
| [`taste-copywriting`](taste/taste-copywriting/) | plain site and UI copy written in place, EN or DE |

### Design and frontend

| Skill | Use when the user wants to |
|---|---|
| [`impeccable`](impeccable/) | design, critique, audit or polish a frontend, from websites and dashboards to native mobile screens |
| [`stageshow`](stageshow/) | build faux product UI that looks like a real app, for a still or a product demo |
| [`app-store-screenshots`](app-store-screenshots/) | build App Store or Google Play screenshot pages and exportable marketing screenshots for apps |
| [`frontend-design`](anthropic/frontend-design/) | design new UI, or reshape existing UI, so it is distinctive rather than generic |
| [`tailwind-v4`](bora/tailwind-v4/) | set up or migrate a real project to Tailwind v4 with CSS-first @theme configuration |
| [`tailwind`](hyperframes/tailwind/) | write Tailwind inside a HyperFrames composition scaffolded with hyperframes init --tailwind |
| [`component-auditor`](mkt-bricks/component-auditor/) | find duplicated or drifting UI components in a project |
| [`component-builder`](mkt-bricks/component-builder/) | build a marketing UI component: hero, CTA, card, footer |
| [`component-cleanup`](mkt-bricks/component-cleanup/) | remove unused components and leftover generated UI |
| [`component-inventory`](mkt-bricks/component-inventory/) | inventory a project's pages, components and inline UI |
| [`brand-visual-generator`](mkt-components/brand-visual-generator/) | define brand colors, type, logo spacing and contrast |
| [`favicon-generator`](mkt-components/favicon-generator/) | generate or audit favicons and touch icons |
| [`url-slug-generator`](mkt-components/url-slug-generator/) | write or audit a page's URL slug |
| [`page-builder`](mkt-pagina/page-builder/) | build one new page inside an existing site: about, blog, legal |
| [`page-content-adapter`](mkt-pagina/page-content-adapter/) | adapt shared section copy across existing pages |
| [`break-ui`](motion/break-ui/) | stress-test a UI with worst-case data such as long names, missing fields, zero items or huge counts |
| [`learn-taste`](motion/learn-taste/) | turn a session's design corrections into rules saved in DESIGN.md, a project skill or a lint check |
| [`mobile-native`](motion/mobile-native/) | make a web app feel native on a phone with sticky hover, 100vh, input zoom and safe-area fixes |
| [`pick-ui-library`](motion/pick-ui-library/) | pick a UI library for a frontend task, such as toasts, drawers, command menus, charts or drag and drop |
| [`prototype`](motion/prototype/) | compare several different versions of a UI piece in a visual picker you can flip through live |
| [`ui-research`](motion/ui-research/) | research how the best products solve a UI question before building |
| [`image-to-code`](taste/image-to-code/) | turn design images into web code, starting from the images as the design reference |
| [`design-taste-frontend`](taste/design-taste-frontend/) | build a company website with the anti-slop taste skill, when asked for taste or the skill by name |
| [`stitch-design-taste`](taste/stitch-design-taste/) | write a DESIGN.md for Google Stitch with a semantic design system |
| [`vercel-react-best-practices`](vercel/vercel-react-best-practices/) | improve React or Next.js performance in data fetching, bundles or re-renders, or review that code |
| [`web-design-guidelines`](vercel/web-design-guidelines/) | check UI code against the Web Interface Guidelines for compliance |

### Motion and design engineering

| Skill | Use when the user wants to |
|---|---|
| [`animate`](motion/animate/) | build one animation from scratch, deciding first whether it should move and with which tool |
| [`animate-expo`](motion/animate-expo/) | build animations in React Native or Expo, choosing the thread and props that make them feel right |
| [`animation-performance`](motion/animation-performance/) | keep web animations inside the frame budget, on composite-only properties and off a busy main thread |
| [`animation-vocabulary`](motion/animation-vocabulary/) | turn a vague description of a motion effect into its exact term, such as pop in or spring |
| [`apple-design`](motion/apple-design/) | build gesture-driven UI with physical, spring-driven and interruptible motion in the Apple style |
| [`ask-sonner`](motion/ask-sonner/) | install and use Sonner toasts in React, including promise, loading, updating and dismissing |
| [`choreograph`](motion/choreograph/) | coordinate several elements that animate together, deciding order, overlap and what stays still |
| [`emil-design-eng`](motion/emil-design-eng/) | polish a component's interaction details, such as press and hover states, popover origin and tooltip timing |
| [`find-animation-opportunities`](motion/find-animation-opportunities/) | find places in a codebase or UI that should animate but do not, without making any edits |
| [`gestures`](motion/gestures/) | build drag, swipe, fling or sheet interactions that track the finger 1:1 and stay interruptible |
| [`improve-animations`](motion/improve-animations/) | audit a codebase's animation code and get a prioritized plan other agents can implement |
| [`remove-animations`](motion/remove-animations/) | find animations an interface does not need, such as motion on keyboard actions, and remove them |
| [`review-animations`](motion/review-animations/) | review animation code against a high craft bar, flagging problems rather than approving by default |

### Interface rules

| Skill | Use when the user wants to |
|---|---|
| [`better-accessibility`](better/better-accessibility/) | review and fix keyboard, focus, ARIA, form, screen-reader and reduced-motion behavior against WCAG 2.2 |
| [`better-colors`](better/better-colors/) | build or check a color system: palettes, semantic tokens, light and dark themes, and contrast |
| [`better-interface`](better/better-interface/) | get one ranked verdict on a whole screen, flow or feature across every interface discipline |
| [`better-layout`](better/better-layout/) | set grouping, alignment, reading order, breakpoints and RTL so a layout holds when resized or translated |
| [`better-motion`](better/better-motion/) | decide what should animate in an interface and set exact durations, easing, scale and distance |
| [`better-typography`](better/better-typography/) | set or review the type scale, measure, wrapping, truncation and heading hierarchy |
| [`better-ui`](better/better-ui/) | polish surfaces and icons with exact values for radius, optical alignment, shadows and icon states |
| [`better-writing`](better/better-writing/) | write or review interface copy such as button labels, errors, empty states and confirmations |
| [`interface-review`](better/interface-review/) | review a branch, pull request or uncommitted change for interface problems it introduced |

### Visual styles

| Skill | Use when the user wants to |
|---|---|
| [`minimal-zine-poster`](minimal-zine-poster/) | turn a theme or sentence into a quiet zine-style editorial poster image |
| [`banner-design`](banner-design/) | design a social cover, ad, website hero or print banner with several art direction options |
| [`canvas-design`](anthropic/canvas-design/) | create a single static poster, art piece or design as PNG or PDF, made in code |
| [`algorithmic-art`](anthropic/algorithmic-art/) | make generative art in p5.js with seeded randomness and interactive parameter controls |
| [`theme-factory`](anthropic/theme-factory/) | apply a color and font theme to a finished artifact such as slides, a doc or a page |
| [`visual-style-presets`](bora/visual-style-presets/) | pick and apply a complete visual style direction, or choose one when there is no direction yet |
| [`beam-glow-states`](effects/beam-glow-states/) | add an animated beam glow to loading states |
| [`beautiful-shadows`](effects/beautiful-shadows/) | apply layered neutral elevation shadows |
| [`container-lines`](effects/container-lines/) | add vertical container guide lines to a layout |
| [`corner-diagonals`](effects/corner-diagonals/) | cut diagonal, chamfered corners |
| [`css-border-gradient`](effects/css-border-gradient/) | add a static gradient border in plain CSS |
| [`framed-grid-layout`](effects/framed-grid-layout/) | build a whole layout as a thin-lined framed grid |
| [`glass-dark-ui`](effects/glass-dark-ui/) | build a dark frosted-glass interface |
| [`liquid-metal-border`](effects/liquid-metal-border/) | add an animated liquid-metal WebGL border |
| [`mesh-gradient-dark-blue-clean`](effects/mesh-gradient-dark-blue-clean/) | style a whole page in dark navy mesh gradients |
| [`progressive-blur`](effects/progressive-blur/) | add a progressive blur to a page edge |
| [`reveal-hover-effect`](effects/reveal-hover-effect/) | reveal a second image under a hover spotlight |
| [`shaders-cursor-ripples`](effects/shaders-cursor-ripples/) | add WebGPU cursor ripples over an image |
| [`skeuomorphic-ui`](effects/skeuomorphic-ui/) | create tactile, pressed or embossed UI surfaces |
| [`staggered-word-reveal`](effects/staggered-word-reveal/) | reveal a headline word by word on scroll |
| [`thinking-orbs`](effects/thinking-orbs/) | show AI working or agent status as orbs |
| [`webgl-laser`](effects/webgl-laser/) | add a full-screen WebGL laser background |

### Page types

| Skill | Use when the user wants to |
|---|---|
| [`documentary-brutalist-agency`](effects/documentary-brutalist-agency/) | build a loud black-and-white agency site |
| [`editorial-portfolio-chapters`](effects/editorial-portfolio-chapters/) | build a portfolio site in color-coded chapters |
| [`landing-page`](effects/landing-page/) | design or rewrite a single-offer landing page |
| [`operational-enterprise-ai`](effects/operational-enterprise-ai/) | build an enterprise AI or security page |
| [`pricing-page`](effects/pricing-page/) | design or rewrite a SaaS pricing page |
| [`product-proof-saas`](effects/product-proof-saas/) | build a SaaS page led by a real product demo |
| [`service-booking-flow`](effects/service-booking-flow/) | build a salon, clinic or spa site with booking |

### SEO and marketing

| Skill | Use when the user wants to |
|---|---|
| [`analytics`](growth/analytics/) | set up or audit analytics, GA4, GTM or UTMs |
| [`competitors`](growth/competitors/) | create 'X vs Y' or 'X alternative' pages |
| [`content-strategy`](growth/content-strategy/) | plan topic clusters and an editorial calendar |
| [`cro`](growth/cro/) | raise conversions on an existing page or form |
| [`programmatic-seo`](growth/programmatic-seo/) | create SEO pages at scale from a template and data |
| [`schema`](growth/schema/) | add, fix or validate JSON-LD schema markup |
| [`seo-audit`](growth/seo-audit/) | diagnose why a site does not rank |
| [`cold-email`](growth/cold-email/) | write B2B cold emails and follow-up sequences |
| [`prospecting`](growth/prospecting/) | find and qualify prospects for outbound |
| [`social`](growth/social/) | create organic social content for any network |
| [`emails`](growth/emails/) | build automated welcome, onboarding or nurture emails |
| [`launch`](growth/launch/) | plan a product or feature launch |
| [`lead-magnets`](growth/lead-magnets/) | plan a lead magnet to collect emails |
| [`referrals`](growth/referrals/) | design a referral or affiliate program |
| [`ads`](growth/ads/) | plan, run or fix paid ads and budget split |
| [`ad-creative`](growth/ad-creative/) | write or judge ad headlines, text and variants |
| [`influencer-marketing`](growth/influencer-marketing/) | plan creator or influencer partnerships |
| [`marketing-plan`](growth/marketing-plan/) | plan a full marketing or go-to-market program |
| [`ab-testing`](growth/ab-testing/) | plan, run or read an A/B test |
| [`churn-prevention`](growth/churn-prevention/) | reduce churn with cancel flows and save offers |

### Launches and go-to-market

| Skill | Use when the user wants to |
|---|---|
| [`campaign`](campaign/campaign/) | run a product launch or campaign, stage by stage |
| [`audience`](campaign/audience/) | build an audience card from PMF findings |
| [`trend-scan`](campaign/trend-scan/) | find what is trending now, sourced and dated |
| [`format-pick`](campaign/format-pick/) | pick the format and engine for one post |
| [`post-kit`](campaign/post-kit/) | make a carousel, quote card, story or text post |
| [`community-forum`](mkt-channels/community-forum/) | plan Show HN and forum launches and community posts |
| [`directory-submission`](mkt-channels/directory-submission/) | submit a product to SaaS, AI and software directories |
| [`product-hunt-launch`](mkt-channels/product-hunt-launch/) | plan and run a Product Hunt launch |
| [`distribution-channels`](mkt-channels/distribution-channels/) | choose and sequence owned, earned and paid channels |
| [`employee-generated-content`](mkt-channels/employee-generated-content/) | run founder and employee LinkedIn or X advocacy |
| [`education-program`](mkt-channels/education-program/) | design a student and educator discount program |
| [`public-relations`](mkt-channels/public-relations/) | plan digital PR, journalist pitches and press embargoes |
| [`ai-traffic-tracking`](mkt-open-analytics/ai-traffic-tracking/) | track AI assistant referrals and AI search visibility |
| [`google-search-console`](mkt-open-analytics/google-search-console/) | analyze Search Console performance, queries and indexing |
| [`marketing-performance-report`](mkt-open-analytics/marketing-performance-report/) | write an organic performance report from analytics data |
| [`seo-monitoring`](mkt-open-analytics/seo-monitoring/) | set up recurring SEO rank, traffic and health monitoring |
| [`seo-performance-analysis`](mkt-open-analytics/seo-performance-analysis/) | compare search visibility with landing-page traffic |
| [`seo-weekly-report`](mkt-open-analytics/seo-weekly-report/) | write a weekly SEO report from GSC and GA4 |
| [`traffic-analysis`](mkt-open-analytics/traffic-analysis/) | analyze traffic sources, UTMs and direct traffic |
| [`traffic-anomaly-investigation`](mkt-open-analytics/traffic-anomaly-investigation/) | find why acquisition traffic jumped or dropped |
| [`app-ads`](mkt-paid-ads/app-ads/) | plan or audit mobile app install ads on Apple and Google |
| [`ctv-ads`](mkt-paid-ads/ctv-ads/) | plan or check connected TV and streaming TV ad campaigns |
| [`directory-listing-ads`](mkt-paid-ads/directory-listing-ads/) | plan paid ads on G2, Capterra and app marketplaces |
| [`display-ads`](mkt-paid-ads/display-ads/) | build or audit Google Display and Demand Gen campaigns |
| [`native-ads`](mkt-paid-ads/native-ads/) | run native ads on Taboola and Outbrain with bridge pages |
| [`google-ads`](mkt-paid-ads/google-ads/) | set up or audit Google Ads search, PMax and bidding |
| [`linkedin-ads`](mkt-paid-ads/linkedin-ads/) | plan or audit LinkedIn Ads for B2B leads and ABM |
| [`meta-ads`](mkt-paid-ads/meta-ads/) | set up or audit Facebook and Instagram ad campaigns |
| [`reddit-ads`](mkt-paid-ads/reddit-ads/) | plan or audit paid Reddit ads and subreddit targeting |
| [`tiktok-ads`](mkt-paid-ads/tiktok-ads/) | plan or optimize TikTok Ads, Spark Ads and Smart+ |
| [`youtube-ads`](mkt-paid-ads/youtube-ads/) | plan or audit YouTube video ads and their creative |
| [`github`](mkt-platforms/github/) | improve GitHub repo discovery, README and topics |
| [`grokipedia-recommendations`](mkt-platforms/grokipedia-recommendations/) | draft factual correction requests for Grokipedia |
| [`linkedin-posts`](mkt-platforms/linkedin-posts/) | write organic LinkedIn posts and PDF carousels |
| [`medium-posts`](mkt-platforms/medium-posts/) | write and cross-post Medium stories with canonicals |
| [`pinterest-posts`](mkt-platforms/pinterest-posts/) | create Pinterest Pins and boards for visual search |
| [`reddit-posts`](mkt-platforms/reddit-posts/) | write organic Reddit posts and comments within rules |
| [`tiktok-captions`](mkt-platforms/tiktok-captions/) | write TikTok scripts and SEO captions for reach |
| [`twitter-x-posts`](mkt-platforms/twitter-x-posts/) | write X posts, threads and build-in-public updates |
| [`youtube-seo`](mkt-platforms/youtube-seo/) | optimize YouTube titles, thumbnails and chapters |
| [`competitor-research`](mkt-research/competitor-research/) | analyze competitors, their keywords, content and pricing |
| [`keyword-clustering`](mkt-research/keyword-clustering/) | group keywords by user task and page intent |
| [`keyword-discovery`](mkt-research/keyword-discovery/) | find long-tail keywords from a seed or competitors |
| [`keyword-mapping`](mkt-research/keyword-mapping/) | map keyword groups to existing or new site pages |
| [`keyword-opportunity`](mkt-research/keyword-opportunity/) | rank keyword groups by demand, fit and difficulty |
| [`keyword-research`](mkt-research/keyword-research/) | run keyword research from seed to page mapping |
| [`content-optimization`](mkt-seo-content/content-optimization/) | tune page content for search intent and topic coverage |
| [`eeat-signals`](mkt-seo-content/eeat-signals/) | audit E-E-A-T trust, expertise and author signals |
| [`entity-seo`](mkt-seo-content/entity-seo/) | strengthen brand and author entities and Knowledge Panel |
| [`local-seo`](mkt-seo-content/local-seo/) | improve local search, Google Business Profile and NAP |
| [`parasite-seo`](mkt-seo-content/parasite-seo/) | plan ranking via third-party hosted pages, safely |
| [`backlink-analysis`](mkt-seo-content/backlink-analysis/) | audit backlink profile, anchors and toxic links |
| [`link-building`](mkt-seo-content/link-building/) | plan white-hat link building and digital PR |
| [`meta-description`](mkt-seo-content/meta-description/) | write or audit meta descriptions and snippet text |
| [`featured-snippet`](mkt-seo-content/featured-snippet/) | optimize copy to win featured snippets and PAA |
| [`heading-structure`](mkt-seo-content/heading-structure/) | write or audit H1-H6 headings and hierarchy |
| [`image-optimization`](mkt-seo-content/image-optimization/) | optimize images for search, alt text and load speed |
| [`internal-links`](mkt-seo-content/internal-links/) | audit or design internal links, hubs and anchors |
| [`page-metadata`](mkt-seo-content/page-metadata/) | audit and implement all page metadata end to end |
| [`open-graph`](mkt-seo-content/open-graph/) | add or audit Open Graph tags for social previews |
| [`outbound-links`](mkt-seo-content/outbound-links/) | choose and audit citations and external links in posts |
| [`serp-features`](mkt-seo-content/serp-features/) | audit SERP features, rich results and AI answers |
| [`title-tag`](mkt-seo-content/title-tag/) | write or audit HTML title tags and SEO titles |
| [`twitter-cards`](mkt-seo-content/twitter-cards/) | add or audit X (Twitter) Card meta tags |
| [`url-structure`](mkt-seo-content/url-structure/) | design URL paths, hierarchy and 301 migration maps |
| [`video-optimization`](mkt-seo-content/video-optimization/) | optimize site videos, watch pages and VideoObject |
| [`canonical-tag`](mkt-seo-technical/canonical-tag/) | fix duplicate pages with canonical tags |
| [`core-web-vitals`](mkt-seo-technical/core-web-vitals/) | audit and improve Core Web Vitals: LCP, INP, CLS |
| [`site-crawlability`](mkt-seo-technical/site-crawlability/) | audit crawl, redirects, status codes and crawl budget |
| [`indexing`](mkt-seo-technical/indexing/) | fix pages not indexed, noindex and soft-404 issues |
| [`indexnow`](mkt-seo-technical/indexnow/) | set up IndexNow URL pings for Bing and Yandex |
| [`mobile-friendly`](mkt-seo-technical/mobile-friendly/) | audit mobile-first indexing and mobile usability |
| [`rendering-strategies`](mkt-seo-technical/rendering-strategies/) | choose SSR, SSG or CSR so crawlers see content |
| [`robots-txt`](mkt-seo-technical/robots-txt/) | write or audit robots.txt and AI crawler rules |
| [`xml-sitemap`](mkt-seo-technical/xml-sitemap/) | build or audit XML sitemaps and sitemap indexes |
| [`brand-monitoring`](mkt-strategies-brand/brand-monitoring/) | monitor brand mentions and trademark misuse |
| [`brand-protection`](mkt-strategies-brand/brand-protection/) | act on fake sites, phishing and brand impersonation |
| [`branding`](mkt-strategies-brand/branding/) | define brand purpose, positioning, story and voice |
| [`content-marketing`](mkt-strategies-brand/content-marketing/) | plan content types, mix and repurposing across channels |
| [`integrated-marketing`](mkt-strategies-brand/integrated-marketing/) | coordinate channels into one integrated campaign plan |
| [`rebranding-strategy`](mkt-strategies-brand/rebranding-strategy/) | plan a rebrand, domain change and 301 migration |
| [`domain-architecture`](mkt-strategies-brand/domain-architecture/) | decide subfolder, subdomain or separate domain |
| [`domain-selection`](mkt-strategies-brand/domain-selection/) | choose a new domain: brand or keyword, TLD |
| [`multi-domain-brand-seo`](mkt-strategies-brand/multi-domain-brand-seo/) | make the parent domain rank for brand searches |
| [`generative-engine-optimization`](mkt-strategies-brand/generative-engine-optimization/) | get cited by ChatGPT, Perplexity and AI Overviews |
| [`localization-strategy`](mkt-strategies-brand/localization-strategy/) | plan multilingual rollout, locales and hreflang |
| [`open-source-strategy`](mkt-strategies-brand/open-source-strategy/) | plan open source growth and commercial model |
| [`discount-marketing-strategy`](mkt-strategies-brand/discount-marketing-strategy/) | plan discounts, promo codes, LTDs and sales events |
| [`pricing-strategy`](mkt-strategies-brand/pricing-strategy/) | design pricing tiers, models and freemium |
| [`cold-start-strategy`](mkt-strategies-brand/cold-start-strategy/) | find first users for a new product with no traction |
| [`growth-funnel`](mkt-strategies-brand/growth-funnel/) | diagnose growth bottlenecks with the AARRR funnel |
| [`gtm-strategy`](mkt-strategies-brand/gtm-strategy/) | plan go-to-market motion, ICP and market entry |
| [`indie-hacker-strategy`](mkt-strategies-brand/indie-hacker-strategy/) | plan growth for a solo or bootstrapped founder |
| [`pmf-strategy`](mkt-strategies-brand/pmf-strategy/) | validate product-market fit before scaling |
| [`research-sources`](mkt-strategies-brand/research-sources/) | find sources for content ideas and market tracking |
| [`seo-strategy`](mkt-strategies-structure/seo-strategy/) | plan SEO strategy, priorities and roadmap |
| [`website-structure`](mkt-strategies-structure/website-structure/) | decide which pages a site needs and their hierarchy |
| [`pmf-research`](pmf/pmf-research/) | research product-market fit for one product, with sources |

### Video

| Skill | Use when the user wants to |
|---|---|
| [`hyperframes`](hyperframes/hyperframes/) | make, edit, animate or render any video built from HTML with HyperFrames |
| [`hyperframes-cli`](hyperframes/hyperframes-cli/) | scaffold, check, preview or diagnose a HyperFrames project with the CLI |
| [`hyperframes-media`](hyperframes/hyperframes-media/) | get or make music, sound effects, images, icons or voice for a HyperFrames video |
| [`hyperframes-registry`](hyperframes/hyperframes-registry/) | add ready-made HyperFrames blocks and components, such as transitions or lower thirds |
| [`website-to-hyperframes`](hyperframes/website-to-hyperframes/) | capture a website from its URL and turn it into a HyperFrames video |
| [`remotion-to-hyperframes`](hyperframes/remotion-to-hyperframes/) | port existing Remotion video code or footage into HyperFrames and check it frame by frame |
| [`contribute-catalog`](hyperframes/contribute-catalog/) | author a new HyperFrames registry block or component and send it upstream as a pull request |
| [`gsap`](hyperframes/gsap/) | write GSAP tweens, timelines and stagger animations inside a HyperFrames composition |
| [`animejs`](hyperframes/animejs/) | write Anime.js animations or timelines inside a HyperFrames composition |
| [`waapi`](hyperframes/waapi/) | write Web Animations API motion, seeking and inspection in a HyperFrames composition |
| [`css-animations`](hyperframes/css-animations/) | write CSS keyframe animations and timing inside a HyperFrames composition |
| [`lottie`](hyperframes/lottie/) | embed Lottie or dotLottie JSON animations in a HyperFrames composition |
| [`three`](hyperframes/three/) | build Three.js or WebGL scenes, camera moves and shaders in a HyperFrames composition |
| [`typegpu`](hyperframes/typegpu/) | build GPU-rendered compositions with TypeGPU or raw WebGPU and WGSL shaders |
| [`anime-anatomy`](render-2d/anime-anatomy/) | make an anime muscle anatomy explainer for gym content |
| [`dark-story-reels`](render-2d/dark-story-reels/) | make a dark story reel with sketch drawings |
| [`doodle-love-story`](render-2d/doodle-love-story/) | make a doodle office-romance episode with bubbles |
| [`explainer-reel-studio`](render-2d/explainer-reel-studio/) | make a 50 second lecture-style explainer reel with a teacher |
| [`map-story-explainer`](render-2d/map-story-explainer/) | make a 40 second paper-map explainer about a true story |
| [`mindset-race`](render-2d/mindset-race/) | make a four-lane stickman mindset race Short |
| [`moment-reel`](render-2d/moment-reel/) | make a cartoon reel of a famous sports moment |
| [`motion-design-studio`](render-2d/motion-design-studio/) | make a 10-second product motion-design ad (kinetic type) |
| [`perfect-loop`](render-2d/perfect-loop/) | make a 7-second seamless looping cartoon Short |
| [`riddle-studio`](render-2d/riddle-studio/) | make an animated logic-riddle Short with a countdown |
| [`science-shorts-studio`](render-2d/science-shorts-studio/) | make an animated flat-vector science explainer Short |
| [`3d-science-shorts`](render-3d/3d-science-shorts/) | make a 3D science explainer short in Three.js with voice |
| [`armor-test-studio`](render-3d/armor-test-studio/) | make a 3-tier armor test Short with a pixel HUD |
| [`couple-story`](render-3d/couple-story/) | make a low-poly couple story reel with red-box captions |
| [`elsewhere-shorts`](render-3d/elsewhere-shorts/) | make a 3D cutaway explainer: how a hole becomes a house |
| [`fake-game-ad-blender`](render-3d/fake-game-ad-blender/) | make a fake mobile game ad with 3D gameplay in Blender |
| [`history-i-guess`](render-3d/history-i-guess/) | make a "history of X, i guess" globe video, sung jingles |
| [`in-this-town`](render-3d/in-this-town/) | make an "in this town" 3D block-character story short |
| [`military-history-explainers`](render-3d/military-history-explainers/) | make a 3D how-it-worked explainer of a historic machine |
| [`popup-book-studio`](render-3d/popup-book-studio/) | make a paper pop-up book Short about places or things |
| [`rule-world-studio`](render-3d/rule-world-studio/) | make a blocky 3D town story with an absurd money rule |
| [`stickfit-reel`](render-3d/stickfit-reel/) | make a stickman A vs B gym comparison reel in Blender |
| [`stickman-advanced`](render-3d/stickman-advanced/) | make a stickman history Short in a drawn 1900s town |
| [`stickman-whatif-studio`](render-3d/stickman-whatif-studio/) | make a stickman what-if explainer in Blender |
| [`story-video-studio`](render-3d/story-video-studio/) | make a stickman survival story with a 2-choice ending |
| [`street-scam`](render-3d/street-scam/) | make a 3D street scam explainer short in Blender |
| [`whatif-3d-studio`](render-3d/whatif-3d-studio/) | make a how-it-works 3D yard cross-section explainer |
| [`ai-history-shorts`](render-cloud/ai-history-shorts/) | make a painted AI history Short from a true story |
| [`ai-ugc`](render-cloud/ai-ugc/) | make an AI UGC creator video that looks phone-filmed |
| [`cinematic-ai-film`](render-cloud/cinematic-ai-film/) | make a sad photoreal AI short film with a twist |
| [`explainer3d-reel`](render-cloud/explainer3d-reel/) | make a 3D cutaway what-happens-if story reel |
| [`self-install-reel`](render-cloud/self-install-reel/) | make a job-photos self-install reel for a trade business |
| [`video-script`](studio/video-script/) | write the script and shot list for a Reel, Short or vertical ad, stage by stage |
| [`render-flow`](studio/render-flow/) | make a video in stages with engines, no video model |
| [`captions`](studio/captions/) | make caption PNGs for a video, with correct shaping of Bengali and other Indic scripts |
| [`voiceover`](studio/voiceover/) | turn a script into a spoken voiceover for a Reel, Short, ad or explainer |

### Images and media

| Skill | Use when the user wants to |
|---|---|
| [`slack-gif-creator`](anthropic/slack-gif-creator/) | make an animated GIF for Slack from shapes and text in Python |
| [`higgsfield-brandkit`](higgsfield/higgsfield-brandkit/) | create working brand files: SVG marks, a palette and a PPTX or PDF brandbook |
| [`higgsfield-faceless-video`](higgsfield/higgsfield-faceless-video/) | make a finished narrated faceless video, such as an explainer or documentary, from a topic |
| [`higgsfield-generate`](higgsfield/higgsfield-generate/) | generate or edit one image, video, 3D asset or audio clip with Higgsfield |
| [`higgsfield-marketplace-cards`](higgsfield/higgsfield-marketplace-cards/) | generate marketplace listing images: compliant main images, secondary images and A+ style cards |
| [`higgsfield-product-photoshoot`](higgsfield/higgsfield-product-photoshoot/) | make brand-quality product photos for use outside a marketplace listing |
| [`higgsfield-soul-id`](higgsfield/higgsfield-soul-id/) | train a Soul Character so one face stays consistent across generated images |
| [`higgsfield-video-explainer`](higgsfield/higgsfield-video-explainer/) | make an explainer video through Higgsfield, the compatibility entry for the old video explainer skill |
| [`higgsfield-websites`](higgsfield/higgsfield-websites/) | build, edit and deploy full-stack websites, apps or games on Higgsfield |
| [`higgsfield-youtube-thumbnail`](higgsfield/higgsfield-youtube-thumbnail/) | create high-click-through YouTube thumbnails and vertical video covers with Higgsfield |
| [`art-direction`](studio/art-direction/) | set the look of a local Reel before any image is made: palette, type, camera and market codes |
| [`shot-judge`](studio/shot-judge/) | judge generated stills, clips or the final cut and decide whether they look like AI slop |
| [`keyframes`](studio/keyframes/) | make local stills for a Reel on this Mac with mflux, with several takes per shot |
| [`music`](studio/music/) | make instrumental background music beds on this Mac with ACE-Step, with no vocals |
| [`reel-assemble`](studio/reel-assemble/) | assemble approved shots, voice, captions and music into a vertical final video |
| [`local-video`](studio/local-video/) | make local clips for a Reel on this Mac from approved stills, with no cloud |
| [`media-cleanup`](studio/media-cleanup/) | clean up a finished studio folder: keep the final and its inputs, and move the rest to trash after a dry run |
| [`imagegen-frontend-web`](taste/imagegen-frontend-web/) | generate one reference image per website section, for conversion-aware layouts |
| [`imagegen-frontend-mobile`](taste/imagegen-frontend-mobile/) | generate app screen concepts and flows as reference images for iOS, Android or cross-platform apps |
| [`brandkit`](taste/brandkit/) | make a brand board, logo system or identity deck as images to look at |

### Engineering

| Skill | Use when the user wants to |
|---|---|
| [`gstack`](gstack/) | pick the right gstack skill for planning, review, QA, shipping, docs, security or design |
| [`mcp-builder`](anthropic/mcp-builder/) | build an MCP server and its evals, with well-designed tools for an LLM |
| [`adversarial-review`](bora/adversarial-review/) | try to break a code diff, PR or branch and report only the findings that survive a refutation pass |
| [`conductor-rewrite-performance`](performance/conductor-rewrite-performance/) | fix excess re-renders and slow streaming lists in a local-first React desktop app |
| [`linear-local-first-architecture`](performance/linear-local-first-architecture/) | design a web app that must feel instant, with local-first sync and optimistic updates |
| [`ponytail`](ponytail/ponytail/) | write the smallest working change for a task and keep replies short for the whole session |
| [`ponytail-audit`](ponytail/ponytail-audit/) | audit a whole repo for bugs, security holes, slow paths and risky untested code |
| [`ponytail-debt`](ponytail/ponytail-debt/) | list every shortcut comment in a repo as a debt ledger, without changing anything |
| [`ponytail-review`](ponytail/ponytail-review/) | review a change for correctness, safety and load before it ships |
| [`how`](pstack/how/) | explain how code works, or where new code should live |
| [`why`](pstack/why/) | find why code is this way from commits and PRs |
| [`teach`](pstack/teach/) | learn unfamiliar code from zero, step by step |
| [`architect`](pstack/architect/) | settle types and module shape before coding |
| [`refactoring`](pstack/refactoring/) | restructure code without changing behavior |
| [`typescript-best-practices`](pstack/typescript-best-practices/) | write or fix TypeScript types |
| [`principles`](pstack/principles/) | apply a named engineering principle |
| [`figure-it-out`](pstack/figure-it-out/) | run a big migration or change while they are away |
| [`show-me-your-work`](pstack/show-me-your-work/) | log each choice and its reason during a run |
| [`arena`](pstack/arena/) | build several versions and keep the best |
| [`swarm`](pstack/swarm/) | split a check or search across many agents |
| [`ketchup`](pstack/ketchup/) | catch up on this chat and what waits on them |
| [`blast-radius`](pstack-verify/blast-radius/) | find what a change could break elsewhere |
| [`benchmark-checklist`](pstack-verify/benchmark-checklist/) | check a speed number before trusting it |
| [`hillclimb`](pstack-verify/hillclimb/) | push one metric to a target, step by step |
| [`forensics`](pstack-verify/forensics/) | diagnose a stuck process, profile or heap dump |
| [`visual-parity`](pstack-verify/visual-parity/) | match a screen to a baseline pixel for pixel |
| [`prompt-eval`](pstack-verify/prompt-eval/) | test if a prompt or skill change is better |
| [`correct`](pstack-verify/correct/) | stop agents repeating the same mistakes in a repo |
| [`no-prose`](pstack-verify/no-prose/) | trim CLAUDE.md, rules and other agent docs |
| [`no-comments`](pstack-verify/no-comments/) | strip needless code comments |
| [`create-verification-skill`](pstack-verify/create-verification-skill/) | give agents a way to run and test the app |
| [`maintain-verification-skill`](pstack-verify/maintain-verification-skill/) | update that app test skill after changes |
| [`create-formal-verification-skill`](pstack-verify/create-formal-verification-skill/) | prove a race or invariant that tests miss |
| [`maintain-formal-verification-skill`](pstack-verify/maintain-formal-verification-skill/) | recheck that proof after the code changed |
| [`statechart`](pstack-verify/statechart/) | check or draw a TLA+ model or a Lean proof |
| [`systematic-debugging`](superpowers/systematic-debugging/) | find the root cause of a bug, failing test or odd behavior before proposing a fix |
| [`test-driven-development`](superpowers/test-driven-development/) | build a feature or fix test-first, writing the test before the implementation |
| [`using-git-worktrees`](superpowers/using-git-worktrees/) | start feature work in an isolated branch and folder before running an implementation plan |

### Research

| Skill | Use when the user wants to |
|---|---|
| [`acquire-sources`](research/acquire-sources/) | get open-access PDFs for graded sources |
| [`add-to-library`](research/add-to-library/) | add one PDF to the library with checked metadata |
| [`brainstorming-research`](research/brainstorming-research/) | shape a research question into a design doc |
| [`drafting-manuscript`](research/drafting-manuscript/) | draft a chapter, article or grant text from the wiki |
| [`drift-report`](research/drift-report/) | check library, wiki and projects for drift |
| [`executing-research-plan`](research/executing-research-plan/) | run a research plan task by task with reviews |
| [`finishing-a-research-project`](research/finishing-a-research-project/) | run the final checklist before submitting research |
| [`grant-finder`](research/grant-finder/) | find German and European research funding |
| [`ingest-source`](research/ingest-source/) | add one scholarly source to the research wiki |
| [`literature-review`](research/literature-review/) | run a systematic, graded literature search |
| [`requesting-peer-review`](research/requesting-peer-review/) | get a two-stage peer review of a finished draft |
| [`revising-manuscript`](research/revising-manuscript/) | revise a draft paragraph by paragraph |
| [`scaffold-research-project`](research/scaffold-research-project/) | create a new research project folder |
| [`semantic-wiki-review`](research/semantic-wiki-review/) | audit the wiki for contradictions and weak support |
| [`wiki-graph`](research/wiki-graph/) | map the wiki as a graph of hubs and gaps |
| [`wiki-lint`](research/wiki-lint/) | check the wiki's frontmatter, links and orphans |
| [`writing-research-plan`](research/writing-research-plan/) | turn a design doc into a pre-registered plan |

### Business

| Skill | Use when the user wants to |
|---|---|
| [`instagram-insights`](instagram/instagram-insights/) | pull or review an owner's Instagram account, Reel, post and Story insights |
| [`instagram-publish`](instagram/instagram-publish/) | publish or schedule an approved Instagram image, Reel, Story or carousel |
| [`marketing-brief`](marketing/marketing-brief/) | set the buyer, message, proof and target for an owner's campaign before drafting |
| [`marketing-retro`](marketing/marketing-retro/) | compare an owner's published marketing results with the agreed brief and record lessons |
| [`marketing-review`](marketing/marketing-review/) | review an owner's marketing draft against its brief and evidence before approval |
| [`business`](ops/business/) | run owner-scoped business work for a company or brand, starting by picking whose brand the job is for |
| [`money`](ops/money/) | draft, check and issue INR quotes, GST invoices and credit notes, and chase payments |
| [`email-send`](ops/email-send/) | draft an owner email for approval, send an approved one, or manage unsubscribes |
| [`support-inbox`](ops/support-inbox/) | triage a support mailbox, rank messages and queue follow-ups for review |
| [`social-publish`](ops/social-publish/) | publish or schedule an approved LinkedIn, X or YouTube post through Postiz |
| [`sales-outreach`](sales/sales-outreach/) | draft a sales message or follow-up for a qualified lead, in an owner's voice |
| [`sales-qualify`](sales/sales-qualify/) | qualify a new lead before outreach or a proposal and record the account brief |
| [`sales-retro`](sales/sales-retro/) | record what happened to a won, lost or stalled lead and improve the next sales cycle |
| [`sales-review`](sales/sales-review/) | check a sales draft, proposal or quote against the account brief before it is sent |
| [`shortform-video`](studio/shortform-video/) | make a short video from a topic with MoneyPrinterTurbo and check the resulting file |
| [`channel-retro`](studio/channel-retro/) | review one owner's weekly website and Instagram metrics and pick what to investigate next |
<!-- kaito:end skills -->

## Known limits

- `reel-assemble` needs ffmpeg and ffprobe. Project mode also needs a Chromium browser and the `captions` skill for on-screen text, and refuses (exit 3) until every shot is approved with `shot-judge gate --shot`. `shortform-video` needs a running local MoneyPrinterTurbo API, local material and configured TTS; Edge TTS uses a cloud service.

- Website metrics in `channel-retro` need an Umami API key. Instagram metrics come from the Insights pull.
- Twenty sync needs a configured Kaito Lead object and a per-owner API key. See [Twenty setup](ops/business/references/twenty.md).

- Some skills overlap. `better-*` gives exact values. `impeccable`, `apple-design`, and `emil-design-eng` give taste. Use both.
- `shaders-cursor-ripples` needs a paid package.
- `minimal-zine-poster` needs a Gemini API key. Without it you get a prompt, not an image.
- `slack-gif-creator` needs Python 3 with Pillow, imageio, imageio-ffmpeg and NumPy (`anthropic/slack-gif-creator/requirements.txt`).
- `arena`, `swarm`, `no-prose` and `prompt-eval` start several agents and cost several times one run. They ask first unless you name `arena` or `swarm` yourself.
- `statechart` needs Node 22.18 or later, Bun or Deno. Its first run on a TLA+ model downloads Java and TLC through [mise](https://mise.jdx.dev), and a Lean 4 proof needs Lean v4.34.1.
- `mcp-builder` evaluations need Python 3, the `anthropic` and `mcp` packages and an `ANTHROPIC_API_KEY`. Building a server needs neither.
- `algorithmic-art` loads p5.js from a CDN, so the viewer needs a network connection.
- Node and npm are required for `./setup`.
- Windows: not tested by CI; reports and fixes are welcome. Setup runs in Git Bash (`setup.ps1` starts it). A user folder with a space in its name is not supported; use WSL. gstack tools are blocked by Smart App Control.
- Bun is required only for `gstack`. Use `--no-gstack` to skip it.
- Higgsfield skills need a Higgsfield account and credits.
- `video-script`, `art-direction` and `shot-judge` need Python 3. `art-direction board` needs a Chromium browser. `shot-judge` needs ffmpeg and ffprobe; its vision judge needs a python with mlx-vlm (`JUDGE_PYTHON`), its face check a python with InsightFace (`IDENTITY_PYTHON`), and OCR uses macOS Vision or tesseract. None of these are installed for you. A missing engine makes a check skipped and the verdict `hold`, never a pass. The judge screens; a person approves each shot and the final cut.
- `voiceover` needs ffmpeg and Python 3, and a TTS engine: svara-TTS, Maya2, rumik-oss or Chatterbox through mlx-audio (Apple silicon), Indic Parler-TTS, or Sarvam with an API key. Sarvam is a cloud call and needs the owner's consent. svara and Maya2 turn tone into pace. Chatterbox has no Bengali. Word timings use Qwen3-ForcedAligner through mlx-audio (no Bengali or Hindi) or whisper.cpp (`whisper-cli` and `WHISPER_MODEL`); without them the times are estimates marked `"aligned": false`. Run one heavy model at a time.
- `captions` needs ffmpeg and a Chromium browser (Chrome, Chromium or Edge; or set `CHROME`). Transcripts need whisper.cpp (`whisper-cli`) and a ggml model, which are not installed for you.
- `keyframes` needs mflux pinned at 0.25.0 (`uv tool install mflux==0.25.0`), Python 3 and ffmpeg. Run `keyframes doctor` first. The first run of each model downloads 12 to 33 GB of weights to the Hugging Face cache, and one heavy model runs at a time. Z-Image Turbo and FLUX.2 klein 4B are Apache-2.0; FLUX.2 klein 9B is non-commercial and refused unless you pass `--noncommercial-ok`; the other models are recorded as unchecked (`keyframes licenses`). The likeness score needs a python with dlib that you set up yourself (`LIKENESS_PYTHON`).
- `local-video` and `music` run on Apple silicon and want a Mac with 48 GB. Every engine and model file is installed by hand: MiniMax H3 through ComfyUI (about 37 GB of files), the H3 MLX or Metal builds, `ltx-2-mlx` (about 26 GB for the q8 pack), DepthFlow (AGPL-3.0), SeedVR2 and ACE-Step (about 10 GB) through ComfyUI. One heavy model runs at a time, and a run is refused (exit 3) when free memory is below its need. Speeds on the 48 GB M5 Max are not measured yet; run `local-video bench`.
- MiniMax H3 is under the MiniMax H3 Community License: not for use in the US, EU, UK or South Korea, and commercial use of the outputs needs a MiniMax licence. `local-video i2v` and `t2v` print it and need `--license-ok`; project takes record it in the take sidecar. Parallax and Ken Burns need no model licence.
- Skill hooks (`careful`, `freeze`, `guard`) work on Claude Code only.
- Skill hooks last only for the session that loaded the skill.
- Research hooks are not installed. `drift-report` runs on demand.
- `business` owners are set up by hand with `kaito-owner.mjs add`. With several owners, work outside a bound folder stops until you name one. Scheduled sends use the Mac LaunchAgent. The optional Worker requires a Cloudflare deployment and owner consent. [Scheduler setup](ops/business/references/scheduler.md)
- Instagram publishing and Insights need your own Meta app and a professional account. Publishing also needs a public HTTPS media host and ffprobe for video.
- `social-publish` needs a configured Postiz server, platform integrations and an API key.
- `email-send` delivery needs an owner key file for SMTP, SES or listmonk. `support-inbox` needs a Maildir or mbox export, or an owner IMAP key file. Both use Python 3.
- Sales voice profiles need a sent-mail mbox or Maildir export and Python 3; review the generated profile before use.
- `money` needs an owner billing profile and a Chromium-family browser for PDFs.
- Some research skills use optional MCP servers for citation checks. They run without them.
- Research scripts need Python 3.10 or newer. `grant-finder`, `literature-review` and `requesting-peer-review` mention upstream `research-skills/` files that are not bundled; they fall back to live search.
- Memory is read-only on Codex unless you allow `~/.kaito` as a writable root in setup.
- Grok Build reads the precedence block from `~/.grok/AGENTS.md`, its documented global rules file. It ignores what a session-start hook prints, so the block tells the agent to load memory with `kaito-mem.sh where task`; the session id is not passed, so the closeout reminder at Stop only fires when the agent passes `--session` itself. The stale-target check before MCP writes is Claude Code only. The Grok hooks are tested against the payload in Grok's docs, not a live `grok` session.
- An older correction is never retired automatically by a newer one; name it with `--replaces`.
- Codex and Cursor keep no memory files, so there is nothing of theirs to import. Cursor has no global rules file; its session hook carries the precedence block.
- The stale-target check runs in Claude Code only, on MCP write tools for Sheets, Drive, Docs, Gmail and Linear. It asks; it does not block. Long Google file ids are never stored in memory, so it matches by name.
- In a folder of repos, memory loads for up to five repos that kaito knows, or the ones the task names. Project writes still need you to `cd` into one repo.
- `helpmekaito` only delegates to models your machine can reach. Other vendors need their CLI (`codex`, `cursor-agent`, `opencode`, `gemini`) or an API key. Tiers come from a rule on the model family name; a model the rule cannot place (Grok, most open-weight ids) falls back to the host's model.
- Ollama is a local runner for bulk drafts and translation (`kaito-ollama.mjs`). It needs a running Ollama server (`OLLAMA_HOST`) and at least one pulled model; the `ollama` CLI is not required. Small local models need a native read for Bengali or Hindi.
- The usage report's prices are list-price estimates from a file refreshed at each release, not a bill. Cursor usage cannot be read, so Cursor token counts in the task log are estimates from the bytes loaded.
- Prompt capture works only in agents that run the kaito hooks (Claude Code, Codex, Cursor). Prompts typed into a web chat app cannot be captured.
- Trello needs an API key and token (`kaito-tasks.sh login`). They live in `~/.kaito/.env`. An agent running as you can still read that file; setup only stops auto-allowing it.
- Plane needs a personal API key and your workspace slug (`kaito-tasks.sh login`), stored the same way; set a URL there for a self-hosted Plane. Without a key it works through the Plane MCP connector. A project with more than 3000 work items needs a module mapping.
- Plane has no checklists, so a checklist item is a sub work item.
- Linear needs a personal API key (`kaito-tasks.sh login`), stored the same way, or read from `~/.config/linear/.env`. Without a key it works through the Linear connector. The API allows 2,500 requests an hour; a team with more than 2,000 open issues needs a project mapping. A checklist item is a sub-issue.
- A repo's trackers and whether to track work there are remembered per repo and per machine, in the memory folder. Checkouts and worktrees of one repo share them when the repo has a network remote; a repo without one is remembered per checkout. A second machine asks again.
- First-use detection only reads local evidence (branch, commits, docs, stored board names). It finds nothing for a tracker whose structure was never synced, and then helpmekaito asks.
- Asana, Jira and other task managers work only through their MCP connector.
- Moving `memory.path` later is manual: move the folder, then change the key.
- Automatic upgrades use the clone setup ran from and install only release tags. The clone must be on its default branch with no modified or staged tracked files.
- Disabling a plugin that ships a same-name skill turns off the whole plugin, not just that skill. Matching is by exact name only.
- If a skill fires when it shouldn't, that's a bug. Open an issue.

## Contributing

To add a skill: add its folder, add its entry to the bundle's `bundle.json`, then run `node tools/build-catalog.mjs`. That rewrites the bundle index, the skill tables above and the license rows. `node tools/check-layout.mjs` and `node tools/build-catalog.mjs --check` fail until it is done.

Fixes and new skills are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md), then pick an issue labeled [`good first issue`](https://github.com/madebykaito/kaito-skills/labels/good%20first%20issue) or open one. Security reports go through [`SECURITY.md`](SECURITY.md). Everyone follows the [Code of Conduct](CODE_OF_CONDUCT.md). Changes are listed in [`CHANGELOG.md`](CHANGELOG.md).

## Credits

Many skills here are adapted from other open-source work. Sources and their licenses are in [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).

## License

MIT for Kaito Junior's own work. See [`LICENSE`](LICENSE). Bundled third-party skills keep their original licenses.

---

Kaito Junior · [github.com/madebykaito](https://github.com/madebykaito) · hello@madebykaito.com
