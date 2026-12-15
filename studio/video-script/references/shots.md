# Shot list rules

One shot is one cut. The shot list is the one file that drives generation, so each shot must make sense to a model that sees only that shot.

## Timing

- One or more shots per script line. Split a line across shots with `share`; the shares of a line sum to 1.
- A visual change every 2 to 4 s. No shot over 4 s unless it is real footage.
- Vary shot lengths. Equal lengths read as a slideshow.
- On-screen text stays up long enough to read: characters / 17 seconds at least.

## Each shot

- `first_frame` and `last_frame` are pictures at rest: who, where, what is in frame, where the subject sits. No action in them.
- `motion` holds only the subject's movement ("subject: she lifts the tea bag out"). No camera words.
- `camera` is one move from the contract list. One move per shot.
- Each shot is independent: never "the same woman as before" or "continues". Name characters by visible traits (hair, clothes, build) and point at their sheet in `characters` and `references`.
- Plan `subject_position` and a clean `text_zone` per shot, so the still leaves room for the overlay. Text and logos are added in the edit, never generated.
- `description` says what the viewer must understand from the shot.

## Visual type

| Use | `visual.type` |
|---|---|
| Motion is the point (a pour, a gesture, a reaction) | `generated_video` |
| A still is enough | `generated_image` |
| Product or still life with depth | `parallax` |
| Product, document or photo with a slow move | `kenburns` |
| The brief has real footage of it | `footage` |
| Words only | `text_card` |

When real anchors exist, keep generated video near a third of runtime or less. Real packshots are composited, not generated (`art-direction`). Set `ai_label: true` when any shot shows a realistic generated person, place or event.

Prompt craft for the motion line: [motion-video-ads.md](../../../growth/ad-creative/references/motion-video-ads.md) (motion prompt formula and gotchas). A worked schema with first and last frames: [higgsfield-faceless-video](../../higgsfield-faceless-video/SKILL.md) and its `validate_motion_script.py`. Storyboard approval: [storyboard.md](../../hyperframes/references/storyboard.md).
