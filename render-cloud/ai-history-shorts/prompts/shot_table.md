# Shot Table Format & Pacing Rules

Build one row for every **2 to 3 seconds** of spoken narration (roughly 29 to 32 rows for an 80-second Short).

## Table columns

```markdown
| # | line | frame | motion |
|---|---|---|---|
| 01 | exact spoken words for this shot | 9:16 visual scene description (subject, setting, lighting, camera angle; no blood/gore, no text in frame) | simple 3-second motion cue (camera push, gesture, smoke drift, reaction) |
```

## Pacing & timeline rules

- **Target clip length:** 3 seconds per shot (`9:16`, `720p`, `30 fps`), animated from its matching painted first frame.
- **Cut on natural pauses:** Use ChatCut's word-timed transcript of the voice track so every shot cut lands cleanly in the pause between spoken lines.
- **Lines longer than 3 seconds:** Never freeze the last frame. Either insert 1 extra bridging shot (new painted frame + 3 s clip, after credit OK) OR slow the clip gently down to **`0.83x`** at the slowest.
- **Ending callback:** Reusing 2 to 3 seconds of your strongest middle-act climax clip on the final punchline adds payoff for 0 extra credits.

## Worked example excerpt (Wojtek, 29 base shots + 3 added bridge shots + 1 callback = 33 cuts, 76.5 s)

| # | line | frame | motion |
|---|---|---|---|
| 01 | A bear is carrying artillery shells into a battle | adult Wojtek upright, hugging a wooden ammo crate, walking through smoke on a rocky Italian hillside, explosions far behind | he strides toward camera, smoke drifts, a far flash |
| 02 | and the soldiers around him don't even look up | three soldiers sit on crates eating from tins, the bear's legs pass behind them | they keep eating, one yawns; the bear walks past behind |
| 03a | Two years earlier, in Iran, | wide dusty Iranian road at sunset, a barefoot boy walking along the shoulder | slow drift across the road, golden dust |
| 03 | a boy finds a tiny cub | dusty Iranian roadside at sunset, a barefoot boy kneels by a tiny cub in dry grass | the boy reaches out, the cub lifts its head |
| 04 | Hunters shot his mother | two hunters with rifles walk away along a ridge at dusk, silhouettes (no blood, no body) | they walk off, dust blows |
| 14 | So the soldiers make him one of them | an officer at a field desk stamps a paper, the bear sits beside the desk wearing a beret | the stamp comes down |
| 15 | A rank. A number. A pay book. | close-up: a small brown pay book opened on a desk, a big bear paw print in ink on the page | slow push-in |
| 21 | Then he picks one up | the bear lifts a crate over his head easily, soldiers gasp | the lift, jaws drop |
| 25 | And he's promoted to corporal | a general pins stripes on the bear's arm, soldiers applaud | the bear puffs his chest |
| 29 | Today, a bronze Wojtek walks beside a soldier | bronze statue of a bear walking beside a soldier in a city park, people walking past on phones | slow push-in on the bronze bear |
| 30 | in the middle of Edinburgh. Most people walking past | close-up of the bronze bear, two people walk past looking down at their phones | people pass in soft focus |
| 33 | have no idea he was a corporal. | reuse 2.8 s of clip 25 (stripes pinned on Wojtek's arm) as a visual callback | ends dead within 1 s of last word |

*Pacing fixes used on the full 33-cut Wojtek timeline:* 3 bridging shots added (`03a`, `27a`, `30`) and 5 clips slowed slightly (`0.95x`, `0.93x`, `0.83x`, `0.89x`, `0.93x`) so no shot froze.
