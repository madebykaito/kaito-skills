# Media: images, video, brand assets

Generated images, video, audio and brand systems. For video built from HTML see [video.md](video.md). For a poster image see `minimal-zine-poster` in [visual-styles.md](visual-styles.md).

## Higgsfield

Every `higgsfield-*` skill runs the Higgsfield CLI and needs a Higgsfield account with credits. Say so before the first run. Without them, say so and offer a non-Higgsfield route if one fits.

| Skill | Use when |
|---|---|
| `higgsfield-generate` | One image, video, 3D asset, sound or music clip; editing or animating an image; an ad or UGC clip. The default. |
| `higgsfield-soul-id` | Training a model on a person's face for consistent identity. Then `higgsfield-generate` uses it. |
| `higgsfield-product-photoshoot` | Brand product photos: studio, lifestyle, model holding the product, ad creative. |
| `higgsfield-marketplace-cards` | Marketplace listing images: main image, secondary cards, A+ modules. |
| `higgsfield-youtube-thumbnail` | A YouTube thumbnail or vertical video cover. |
| `higgsfield-faceless-video` | A finished narrated faceless video: explainer, documentary, story, kids' song. |
| `higgsfield-video-explainer` | Only when the user names it or continues its old workflow. New explainers go to `higgsfield-faceless-video`. |
| `higgsfield-brandkit` | A full brand system made with Higgsfield: palette, logo, type, mockups, brandbook PPTX or PDF. |
| `higgsfield-websites` | A site, app or game built and hosted on Higgsfield, or game art such as spritesheets. Only when the user wants Higgsfield hosting. |

## Local Reel (plan, look, judge)

A Reel made on this Mac from one project folder. The chain is the Local Reel recipe in [recipes.md](../recipes.md).

| Skill | Use when |
|---|---|
| `video-script` | A Reel, Short or vertical ad needs a brief, research, hooks, a script, a shot list or a storyboard plan before any image, voice or clip is made. Lints the script (SCR-1 to SCR-19), writes the voiceover lines and retimes shots to real audio. |
| `art-direction` | A Reel, ad or series needs one consistent look: `look.json`, a look board, a character or packshot sheet, realism rules for generated stills. |
| `shot-judge` | Judging still takes, clip takes or the final cut, picking the best take, planning a retry, or "does this look like AI slop" for an image or video. A person approves each shot and the final with `shot-judge gate`. |

## Local stills (mflux)

| Skill | Use when |
|---|---|
| `keyframes` | Stills made locally on this Mac. In a Reel project: still takes per shot with a contact sheet, then `keyframes finish` on the judged take, with the model picked per shot (Z-Image Turbo or FLUX.2 klein 4B; FLUX 3, Qwen-Image-2.1 and Krea 2 by override) and a character LoRA when the face drifts. Alone: a styled still or a same-face still. Needs mflux 0.24.0 and the weights; run `keyframes doctor` first; heavy, one model at a time. |

For cloud images use the Higgsfield skills above. `keyframes` is the route when the user wants local, free, or a seed that repeats.

## Local video and music (this Mac, no cloud)

The Mac is a 48 GB M5 Max. One heavy model runs at a time across every agent. Say so before the first run: the engines and model files are installed by hand, a run needs a lot of free RAM and takes the whole machine for minutes.

| Skill | Use when |
|---|---|
| `local-video` | Clip takes from approved stills (MiniMax H3 through ComfyUI, MLX or Metal; LTX-2 on MLX for drafts, first and last frame and lip sync), a depth parallax or Ken Burns move on a still, trim, clip sound, a SeedVR2 upscale, or a check of the backends with `local-video doctor` and `local-video bench`. The user wants it local or free of video API cost. |
| `music` | Instrumental background music or a bed, with several takes to choose from (ACE-Step), levelled and fitted to the piece. |
| `reel-assemble` | The approved shots, voice, captions and music of a Reel project cut into `out/final-N.mp4` with `out/edl.json`, or a delivery spec check. For an owner, `business` first ([business.md](business.md)). |

Rules:
- Offer a move on a still before a generated clip: `parallax` first, then `kenburns`. Both take seconds to minutes and need no video model. Generate a clip only when the shot needs real motion.
- H3 is under the MiniMax H3 Community License: it restricts commercial use and some countries. `i2v` and `t2v` print it and need `--license-ok`; check the work is not for a client or a paid post before passing it.
- Timings on this Mac are not measured yet. Run `local-video bench` and `keyframes doctor` before promising a time.
- Higgsfield above is the cloud route when the user has credits and wants speed or a model the Mac cannot run.

## Design reference images

| Skill | Use when |
|---|---|
| `imagegen-frontend-web` | Design reference images for a website, one image per section, for a coding model to rebuild. |
| `imagegen-frontend-mobile` | The same for mobile app screens. |
| `brandkit` | A brand-guidelines board or identity deck as images: logo concepts, type, mockups. |

## Slack GIFs

| Skill | Use when |
|---|---|
| `slack-gif-creator` | An animated GIF for Slack, as a custom emoji or a message GIF, drawn frame by frame in Python and checked against Slack's size limits. Needs Python 3 with Pillow, imageio and NumPy. |

Overlap rule: a GIF drawn from shapes and text is `slack-gif-creator`. A GIF cut from a generated video clip starts with `higgsfield-generate` or `local-video`.

## Cleanup

| Skill | Use when |
|---|---|
| `media-cleanup` | A studio job is done and its folder is full of takes, keyframes and intermediate clips; freeing disk space; emptying old trash; removing git worktrees that are clean and merged. Dry run first, moves to a dated trash, never deletes without a yes. |

Overlap rules:
- `brandkit` makes presentation boards to look at. `higgsfield-brandkit` makes working files: SVG marks, palettes, PPTX or PDF brandbooks. Boards or a moodboard: `brandkit`. Files to hand a team: `higgsfield-brandkit`.
- A product shot for a listing is `higgsfield-marketplace-cards`. Anywhere else it is `higgsfield-product-photoshoot`.
- A landing page in the user's own repo is [pages.md](pages.md). `higgsfield-websites` only when it lives on Higgsfield.
- A clip made on this Mac with no cloud is `local-video`; music for it is `music`. The same clip in the cloud is `higgsfield-generate`.
- A narrated video from a topic is `higgsfield-faceless-video`. A video composed from HTML is `hyperframes` in [video.md](video.md).
- A Reel script and shot list for the local chain is `video-script`. Story files for an HTML composition belong to `hyperframes`. A finished narrated video in the cloud is `higgsfield-faceless-video`.
- Script lint is `video-script`. Prose tells are `stop-slop`. Review of stills, clips and the final cut is `shot-judge`.
- The judge screens; it never ships. A person approves each shot (`shot-judge gate --shot`) before `reel-assemble`, and the final cut with `gate` before publishing.
- Images and then code to match is `image-to-code` in [frontend.md](frontend.md).
