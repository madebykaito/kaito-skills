# Attribution and payouts

## Customer invites

- Test web redemption and installed-app routing. Configure first-party iOS Universal Links and Android App Links when applicable. Use a redeemable code for device switches and install paths where the referrer cannot be carried reliably.
- Record the inviter and qualifying event on the server. Hold the reward until the qualifying payment clears the refund window. Cap duplicate or excessive awards, review potential self-referral with multiple signals, and void pending credit after refunds or chargebacks.
- Model both rewards and likely leakage against the cost and payback targets for the referred cohort. Inspect the actual share text and placement for clear disclosure of the incentive.

## Affiliate conversions

- Agree on commission base, attribution window, click and coupon precedence, payout timing, and clawback. Calculate commission on eligible net collected revenue and document any recurring limit.
- Test the path from first-party click ID to checkout metadata, authenticated payment webhook, and commission ledger. Deduplicate events using a stable transaction and partner key so webhook retries cannot create multiple payouts.
- Set brand-bidding and coupon rules in partner terms and audit placements for compliance. Check for clear commission disclosure next to the recommendation and `rel="sponsored"` on paid outbound links.

Test the normal award, replayed webhook, self-referral, window expiry, coupon override, and refund in a sandbox. [Google outbound link guidance](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links) and [FTC endorsement guidance](https://www.ftc.gov/business-guidance/resources/ftcs-endorsement-guides-what-people-are-asking).
