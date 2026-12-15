# Business

Work for a brand the user runs: sales, marketing, publishing, money and support. Every route starts with the owner: step 0 runs `kaito-owner.mjs resolve` and passes `--owner <id>` to memory; on `ambiguous` it stops and asks. Craft skills (copy, SEO, ads, email plans) are in [seo-marketing.md](seo-marketing.md) and [writing.md](writing.md); studio skills (voice, captions, stills, clips, music, Reels) in [video.md](video.md) and [media.md](media.md).

| Skill | Use when |
|---|---|
| `business` | The work is for one owner's brand: a post, cold email, campaign, quote or invoice, payment chase, support reply, "what needs me today", scheduling an approved action, daily insights, lead sync; or adding, listing or binding owners. Loads first in every business chain: it names the owner and holds the approval rules. Not for copy, design or code with no brand behind it. |
| `email-send` | Draft an owner email for approval, send an approved one, manage unsubscribe and do-not-contact. |
| `instagram-publish` | Publish, schedule or reconcile an Instagram post, Reel, Story or carousel. By name: `instagram-insights` (account and media metrics). |
| `social-publish` | Publish or schedule an approved LinkedIn, X or YouTube post through Postiz. |
| `money` | Quote, GST invoice, credit note, payments, aging, reminders. Not contracts or NDAs. |
| `sales-outreach` | Outreach or follow-up for a qualified lead. By name: `sales-qualify` (qualify a lead first), `sales-review` (check the exact draft), `sales-retro` (record an outcome). |
| `marketing-brief` | Set buyer, message, proof and target before drafting. By name: `marketing-review` (draft against brief), `marketing-retro` (results against brief), `channel-retro` (weekly website and Instagram view). |
| `support-inbox` | Triage a support mailbox, queue follow-ups, draft FAQ replies. |
| `shortform-video` | An owner's short from a topic through MoneyPrinterTurbo. |

## Overlap rules

- **Craft plus owner.** A craft skill (`copywriting`, `ogilvy`, `cold-email`, `content-strategy`, `brandkit`, `banner-design`, the higgsfield skills) writes or designs; `business` decides whose voice, brand, offers and claims apply. When the request names an owner or runs in a bound folder ("write a cold email for Lumen Tea"), route `business` first, then the craft skill.
- **Outbound goes through the ledger.** Posting, sending, scheduling or publishing ("post this reel", "send this to the list", "schedule it for Friday") is `business` first: resolve the owner, propose the exact payload to the ledger, wait for the founder's approval, then `instagram-publish`, `social-publish` or `email-send`.
- **Quotes and invoices.** "Draft an invoice" goes to `business`, never to `legal:review-contract`, then `money`. Use `legal:*` for contracts and NDAs.
- **Studio for an owner** starts with `business` for voice, likeness consent and engine rules. Generic media with no owner routes to the studio skill directly.
- **Code of the business tools** is [engineering.md](engineering.md). **Two owners** in one request: run `business` once per owner.

Pairs:
- Cold email: `business`, `sales-qualify`, `sales-outreach`, `sales-review`, then `email-send`.
- Support reply: `business`, `support-inbox`, `email-send`. Payment reminder: `business`, `money`, `email-send`.
- Post: `business`, `copywriting` (or `ogilvy` for an ad), then the ledger proposal. Instagram: `business`, `instagram-publish`.
- Campaign: the [campaign recipe](../recipes.md#campaign).
