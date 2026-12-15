# Media: images, video, brand assets

Generated images, video, audio and brand systems. Video built from HTML is [video.md](video.md); a poster image is `minimal-zine-poster` ([visual-styles.md](visual-styles.md)); images then code is `image-to-code` ([frontend.md](frontend.md)).

## Higgsfield (cloud)

Every `higgsfield-*` skill needs a Higgsfield account with credits: say so before the first run, and offer a local route if one fits.

| Cluster | Default | By name |
|---|---|---|
| Images, video, sound | `higgsfield-generate` (one asset, an edit, an ad or UGC clip) | `higgsfield-soul-id` (train a face for consistent identity), `higgsfield-faceless-video` (finished narrated video from a topic), `higgsfield-video-explainer` (only when named or continuing its workflow) |
| Product and channel art | `higgsfield-product-photoshoot` (product photos anywhere but a listing) | `higgsfield-marketplace-cards` (listing images), `higgsfield-youtube-thumbnail` |
| Brand and hosting | `higgsfield-brandkit` (working brand files: SVG marks, palette, PPTX or PDF brandbook) | `higgsfield-websites` (only when the site lives on Higgsfield) |

## Local (this Mac)

A Reel made on this Mac from one project folder follows the Local Reel recipe in [recipes.md](../recipes.md). One heavy model runs at a time across every agent; engines and weights are installed by hand. Run `keyframes doctor` and `local-video bench` before promising a time.

| Skill | Use when |
|---|---|
| `video-script` | A Reel, Short or vertical ad needs its brief, hooks, script and lint, shot list, voiceover lines or retiming to real audio. |
| `art-direction` | One consistent look: `look.json`, a look board, character or packshot sheets. |
| `keyframes` | Stills made locally (mflux), per shot in a Reel or alone; the user wants local, free or a repeatable seed. |
| `local-video` | Clip takes from approved stills, a parallax or Ken Burns move, trim, clip sound, upscale. Offer a move on a still before a generated clip. |
| `shot-judge` | Judging stills, clips or the final cut, a retry plan, "does this look like AI slop". It screens; a person approves each shot and the final with `shot-judge gate`. |
| `music` | Instrumental background music takes (ACE-Step), levelled and fitted. |
| `reel-assemble` | Approved shots, voice, captions and music into `out/final-N.mp4`; delivery spec checks. Refuses while a shot is unapproved. |
| `media-cleanup` | A finished studio folder full of takes; freeing disk. Dry run first, never deletes without a yes. |

H3 clips are under the MiniMax H3 Community License: `i2v` and `t2v` need `--license-ok`; check the work is not for a client or paid post first.

## Design images and GIFs

| Skill | Use when |
|---|---|
| `brandkit` | A brand board or identity deck as images to look at. Files to hand a team are `higgsfield-brandkit`. |
| `imagegen-frontend-web` | Design reference images for a website, one per section. By name: `imagegen-frontend-mobile` for app screens. |
| `slack-gif-creator` | A Slack GIF drawn from shapes and text in Python. A GIF cut from a clip starts with `higgsfield-generate` or `local-video`. |

Overlap: a narrated video from a topic is `higgsfield-faceless-video`; one composed from HTML is `hyperframes`. Script lint is `video-script`, prose tells are `stop-slop`.
