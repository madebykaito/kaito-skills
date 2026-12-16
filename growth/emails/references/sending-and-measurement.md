# Sending and measurement

- Separate transactional mail, permission-based newsletters and lifecycle mail, and prospect outbound into appropriate sender domains or streams and consent records. Use **cold-email** for outbound rules. Verify applicable laws and mailbox-provider rules for the actual recipients and send volume.
- Check SPF, DKIM, and DMARC alignment against the visible From domain on a received test message. Inspect bulk-sender unsubscribe headers and verify one-click behavior where required. Confirm the footer and preference links work and suppression propagates across campaigns.
- Record acquisition source and consent for opt-in mail. Suppress complaints and hard bounces. Define a re-engagement and sunset policy based on clicks and customer activity. Coordinate email and in-app reminders so a user does not receive duplicate prompts for the same event.
- Mail privacy proxies can trigger an open without a reader. Use delivered-to-click rate, activation, conversion, and attributed revenue as appropriate. Agree on UTM fields, cohort windows, and primary outcome ahead of the send.
- For each release, test the right subscription stream, event trigger, exit condition, landing links, and complaint or bounce monitors in the approved test audience.

[Google sender guidelines](https://support.google.com/mail/answer/81126), [Yahoo sender practices](https://senders.yahooinc.com/), and [RFC 8058 one-click unsubscribe](https://datatracker.ietf.org/doc/html/rfc8058).
