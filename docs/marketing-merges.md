# Marketing skill merges

Reviewed the five staged name clashes and 172 imported entries across 16 bundles against the existing catalog. Five same-name merges use the importer's name-clash handling. The other 15 use [the import map](../tools/marketing-merged.json). Six of those are redirects with no upstream workflow to carry over.

| Upstream skill | Merged into | What was added |
|---|---|---|
| `influencer-marketing` | `influencer-marketing` | Non-pinned post sampling, live disclosure checks, and preflight for creator links and advertising permission |
| `copywriting` | `copywriting` | Campaign-to-hero message and terms checks, claim evidence, and accessible CTA labels |
| `content-strategy` | `content-strategy` | Query-to-URL inventory, create/refresh/consolidate/retire rules, and search-gap briefs |
| `programmatic-seo` | `programmatic-seo` | Per-URL value test, data tiers, batch review, pilot sitemaps, and pruning decisions |
| `seo-audit` | `seo-audit` | Specialist handoffs, evidence by template, and verification cadence |
| `affiliate-marketing` | `referrals` | First-party click IDs, webhook reconciliation, payout terms, and brand-bidding checks |
| `ai-traffic-tracking` | `analytics` | Redirect retired. Extended AI-referral reporting with comparable discovery signals and attribution limits. |
| `alternatives-page-generator` | `competitors` | Redirect retired. Added a decision checklist for standalone alternatives pages. |
| `analytics-tracking` | `analytics` | Redirect retired. Added GA4 User-ID sign-in and sign-out verification. |
| `conversion-optimization` | `cro` | Funnel stage baselines, device and source segmentation, and Potential/Importance/Ease scoring |
| `creator-program` | `influencer-marketing` | Recurring compensation tiers, platform authorization checks, and hook/angle/CTA matrix tests |
| `email-marketing` | `emails` | Sender stream isolation, inbox-provider verification, suppression, and outcome measures |
| `landing-page-generator` | `landing-page` | Redirect retired. Added CTA and conversion-event handoff checks. |
| `paid-ads-strategy` | `ads` | Demand testing vs. acquisition, format selection, and incrementality checks |
| `pricing-page-generator` | `pricing-page` | Redirect retired. Added plan-to-checkout parity checks and a strategy handoff. |
| `product-launch` | `launch` | Channel owners, backup coverage, approval dependencies, and go/no-go |
| `referral-program` | `referrals` | Two-sided reward economics, mobile link fallback, and dry runs for qualification and refunds |
| `retention-strategy` | `churn-prevention` | Stage-by-stage retention milestones and routing from customer feedback to owners |
| `schema-markup` | `schema` | Shared entity IDs, type selection, safe JSON-LD rendering, and initial-HTML verification |
| `traffic-analysis` | `analytics` | Redirect retired. Added source-rule sensitivity checks when attribution affects a decision. |

## Routing overlaps

The five rules marked **Priority** are the first picks for the domain tables.

### seo-marketing

- **Priority** Use `seo-audit` to find site-wide issues, `seo-strategy` to plan search investment, and the technical or on-page skill for a known issue.
- **Priority** Use `ads` to pick channels and allocate budget, a platform skill such as `google-ads` or `meta-ads` to execute, and `ad-creative` to write or judge variants.
- **Priority** Use `marketing-plan` for the full program, `gtm-strategy` for market entry or sales motion, `launch` for release coordination, and `product-hunt-launch` for Product Hunt operations.
- Use `analytics` for events and source attribution, `google-search-console` for Search Console performance and indexing reports, and `seo-monitoring` for recurring site search monitoring.
- Use `content-strategy` for an editorial roadmap and search clusters, `content-marketing` for cross-channel formats and repurposing, and `research-sources` for a source list to seed or monitor either.
- Use `keyword-research` for the full keyword workflow, or choose `keyword-discovery`, `keyword-clustering`, `keyword-opportunity`, or `keyword-mapping` for its specific stage.
- Use `competitor-research` for a landscape, keyword gap, or market report and `competitors` for public alternatives or comparison pages.
- Use `backlink-analysis` for inbound link diagnosis, `link-building` to acquire links, `public-relations` for press outreach, and `parasite-seo` to evaluate third-party hosting.
- Use `schema` for JSON-LD, `entity-seo` for entity corroboration, `eeat-signals` for experience and credibility evidence, and `serp-features` to decide which search features are worth targeting.
- Use `page-metadata` for a site's head metadata workflow, and `title-tag`, `meta-description`, `open-graph`, or `twitter-cards` for an isolated tag family.
- Use `site-crawlability` for crawler access and HTTP paths, `robots-txt` for robots policy, `indexing` for eligibility and removals, `canonical-tag` for canonical conflicts, `xml-sitemap` for discovery feeds, and `indexnow` for push notices.
- Use `core-web-vitals` for page experience metrics, `mobile-friendly` for mobile parity and usability, `image-optimization` for image delivery, and `rendering-strategies` for initial HTML or hydration issues.
- Use `seo-strategy` for conventional search investment, `generative-engine-optimization` for AI discovery, and `local-seo` for map and local results.
- Use `emails` for newsletters, lifecycle sequences, and sender health, `cold-email` for outbound to prospects, `prospecting` to build the list, and `email-send` for an owner's approved delivery workflow.
- Use `social` for the cross-network organic plan, a platform skill for native post formats, and `social-publish` or `instagram-publish` for approved publishing.
- Use `community-forum` for multi-forum engagement, `reddit-posts` for subreddit copy, and `reddit-ads` for paid Reddit campaigns.
- Use `video-marketing` for the content and repurposing plan, `video-script` for a short-form production script, `youtube-seo` for organic YouTube packaging, and `video-optimization` for website embeds and watch pages.
- Use `influencer-marketing` for recruiting, briefing, and paying creators, `referrals` for customer rewards and partner commissions, and `employee-generated-content` for internal advocacy.
- Use `lead-magnets` to choose the asset and gate, `emails` for delivery and follow-up, and `cro` for an existing capture flow.
- Use `pmf-strategy` to test whether customers have found value, `cold-start-strategy` to recruit the first users, and `indie-hacker-strategy` for an ongoing bootstrapped growth plan.
- Use `growth-funnel` to find the weakest lifecycle stage, `cro` to diagnose a specific conversion path, `ab-testing` to design or read an experiment, and `churn-prevention` for retention and recovery.
- Use `distribution-channels` to choose and sequence channels, `integrated-marketing` to coordinate a campaign across them, and `marketing-brief` for the owner-specific decision on buyer, promise, proof, and target.
- Use `directory-submission` for organic listings, `directory-listing-ads` for sponsored directory placement, and `product-hunt-launch` for a Product Hunt release.
- Use `google-ads` for Search or Performance Max, `display-ads` for display placements, `youtube-ads` for YouTube video buying, and `ctv-ads` for campaigns centered on television screens.
- Use `branding` for positioning and voice, `ogilvy` for the sales promise or headline, and `brand-monitoring` or `brand-protection` for detecting or responding to brand abuse.
- Use `domain-selection` to choose a domain, `domain-architecture` to place products and brands, `multi-domain-brand-seo` to manage their branded search visibility, and `rebranding-strategy` for a move or name change.
- Use `pricing-strategy` for the pricing model, `discount-marketing-strategy` for promotions, and `education-program` for a student or educator program with ongoing eligibility.
- Use `open-source-strategy` for a commercialization and community plan and `github` for public repository discovery.

### pages

- **Priority** Use `landing-page` for a new single-offer page, `pricing-page` for plan selection, `pricing-strategy` to determine the plans or prices, and `cro` for a live conversion problem.
- Use `website-structure` for the site map, `url-structure` for path conventions or migrations, `url-slug-generator` for one slug, and `programmatic-seo` for a search page family backed by data.
- Use `homepage-generator` for general home navigation and hierarchy, `product-proof-saas` for a demo-led SaaS page, and `operational-enterprise-ai` when enterprise operations, governance, and procurement lead the design.
- Use `services-page-generator` for a service offering, `service-booking-flow` for appointment booking, `documentary-brutalist-agency` for a specific agency site style, and `editorial-portfolio-chapters` for a chaptered portfolio.
- Use `lead-magnets` to decide the asset and gate, `landing-page` for its single-offer page, and `download-page-generator` for a standalone download page.
- Use `referrals` to design affiliate economics and operations and `affiliate-page-generator` for a public partner application and terms page.
- Use `public-relations` for press strategy, `media-kit-page-generator` for press materials, and `press-coverage-page-generator` for a coverage archive.
- Use `competitors` for a buyer decision page, `comparison-table-generator` for a table component, and `migration-page-generator` for a switch guide.
- Use `brand-visual-generator` for reusable visual specifications, `brandkit` for a visual concept board, `higgsfield-brandkit` for generated brand files, and `favicon-generator` for site icon implementation.
- Use `visual-content` for an asset system across channels, `banner-design` for a single banner, and `stageshow` for a mock product UI or demo visual.

### writing

- **Priority** Use `copywriting` for persuasive page copy, `article-content` for a new article body, `content-optimization` for search-focused changes to an existing article, and `copy-editing` for a prose polish.
- Use `article-content` for the body of an article and `article-page-generator` for its page template.
- Use `content-optimization` for whole-page intent and coverage, `featured-snippet` for a specific answer block, `heading-structure` for semantic headings, and `outbound-links` to verify and place citations.
- Use `better-writing` for interface labels, errors, and confirmations and `copywriting` for page-level persuasion and proof.
- Use `translation` for text adaptation and language QA and `localization-strategy` for locale selection, URL design, and rollout.
- Use `article-content` for the source article, `medium-posts` for Medium syndication, and `podcast-marketing` when the source format is a podcast or its show notes.

## Overlaps within the import

The review found no additional pair of substantive upstream skills with the same primary deliverable. Shared workflow stages and channel specializations are covered by the routing rules above.

The reviewed snapshot had 71 redirect-only entries. Six are mapped above. The other 65 point to distinct page, component, or analytics jobs in external packages. Page, component, and analytics names in the overlap rules describe their intended jobs. They need a working local replacement or upstream implementation before routing users to them as runnable skills.

After rerunning the import, update references in surviving imported skills to use the replacement names in the import map. The importer skips mapped entries and does not rewrite mentions.

The dry run leaves 157 imported skills in 15 bundles. It consolidates the old `mkt-seo-on-page` skills into `mkt-seo-content` and replaces `mkt-strategies-launch` with redistributed entries in `mkt-strategies-brand` and `mkt-strategies-structure`. The importer only rewrites directories it emits. The lead needs to remove the two superseded bundle directories or update the importer to clean them up, update the domain links, and preserve any edited use lines from moved skills before regenerating the catalog.
