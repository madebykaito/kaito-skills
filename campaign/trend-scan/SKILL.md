---
name: trend-scan
description: Finds what is working on the internet right now for one buyer and message: formats, hooks, sounds, hashtags and topics, each with source links, the date it was seen and a number read from a source. Uses web search and public pages, with no API key. Use before a launch plan or a batch of posts, when the user asks what is trending, what format to copy, which sounds or hashtags to use, or how competitors' posts are doing.
pillars: [entities]
---

# trend-scan

A dated, sourced list of what is working now for this buyer. It expires after 7 days.

Input: `<campaign>/brief.md` only. Output: `<campaign>/trends/<date>.json`. Shape and rules: [campaign contract](../campaign/references/contract.md).

## Steps

1. Read `brief.md`. Write down the buyer, the category and the channels. Search for those, not for trends in general.
2. Search each source below with the host's web search and page fetch. Run the searches in one batch.
3. For each candidate, open the page and read the number yourself. A search snippet is not a source.
4. Write the rows to a file and store it: `python3 ../campaign/scripts/campaign.py trends add --campaign <dir> --file <rows.json>`. It refuses rows that break the rules.
5. Report the five strongest rows in one line each. Do not paste the file.

## Where to look

| What | Source |
|---|---|
| Formats and hooks | The platform's own trend page (TikTok Creative Center, YouTube Trending and Shorts, Instagram's professional dashboard notes), then the top posts of three accounts the buyer follows |
| Sounds | The platform's trending audio list. Record the name, tempo and mood |
| Hashtags and topics | Google Trends for the category terms, the platform's hashtag pages, and the communities named in the PMF findings |
| Proven formats | `python3 ../format-pick/scripts/pick.py seeds --q "<category words>"`: a list of formats with past view counts. Check the account is still posting before using a row |

## Rules

- A row is `verified` only with two sources and a metric you read on one of them. With one source it is `unverified`. With none it is not a row.
- Every source has the date you saw it. A row older than 7 days is stale: scan again before planning.
- `why_it_works` names the mechanism: what the viewer feels or does in the first three seconds, and why they stay.
- A trend is a reference for structure, pacing, tempo and mood. Never download a clip or a song to reuse it, never copy a creator's footage, script or face. A trending sound is added in the platform's own editor when the post is made, or a new bed is made with `music` at the same tempo.
- Skip a trend that does not fit the buyer, even a big one. Say why in the report.
- Keep 8 to 15 rows. More than that is noise for the planner.
- Platform numbers change by the hour. Write the number as read and the date, and never round it up.
