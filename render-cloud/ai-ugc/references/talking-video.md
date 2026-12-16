# Talking-head AI UGC video: the recipe

A persona says your script and looks and sounds like a real creator filming herself on a phone.
This is the version that passed. Every value below was measured against 13 real creators (TikToks filmed on an iPhone front camera). Where a value comes from a failed test, it says so.
Cost: about $4 for a 35 to 42 s video (5 clips x 2 takes), $4.80 to $5.60 for 40 to 50 s with a re-roll (prices seen Dec 2026).

## 0. The whole run

One folder per video:
```
my_video/
  start.jpg       720x1280 start frame (section 1)
  script.txt      the full script (optional, for the word check)
  clips.json      one entry per 10 s clip (sections 2 and 3)
```
Then, from the skill folder:
```
python3 scripts/talking/prompts.py my_video                     # prompt_<clip>.txt, checks the rules
python3 scripts/talking/gen.py my_video --quote                 # price, spends nothing
python3 scripts/talking/gen.py my_video                         # 2 takes per clip -> raw/
python3 scripts/talking/scribe.py my_video                      # word times -> tr/
python3 scripts/talking/check_takes.py my_video --write-picks     # uses face_landmarker.task in the skill folder
#   look at qa/*_sheet.jpg, edit picks.json if you disagree, re-roll rejected clips: gen.py my_video c3_t3
python3 scripts/talking/voice.py my_video --voice <ELEVENLABS_VOICE_ID>
python3 scripts/talking/endpitch.py my_video/work/c1_t1_sts.wav my_video/tr/c1_t1.json   # every picked take
python3 scripts/talking/build.py my_video                       # pause cuts -> work/face.mov
python3 scripts/talking/finish.py my_video --hook "the hook text"    # -> out/final.mp4 + out/cover.jpg
```

## 1. The persona and the start frame
- The persona is an ordinary person, not a model (see personas.md). Bare skin or light makeup, plain clothes, an ordinary room.
- **The trick that makes it look real:** take frame 0 of a REAL creator's phone video (the room, the light, the lens angle, the framing) and swap only the person in with gpt-image-2 ($0.03). Prompt and checks: `prompts/start-frame-swap.txt`. A paragraph-method image (personas.md) also works.
- The start frame: 720x1280 JPEG, front camera, chest-up, eyes on the lens, mouth closed or about to speak, no hands in frame.
- **No props in the frame.** A book or Bible in the start frame "looks mounted". It also stays in every take.
- gen.py uploads it once and reuses the same URL for every take.

## 2. The script
- **22 to 38 words per 10 s clip.** 39 or more runs out of time (the last word gets cut off). Under about 22 gives halting bursts and more joins. VidLab spreads any line over 8 to 9.5 s, so 30 to 38 words come out faster, closer to the real 253 words per minute.
- **Real full stops.** Never write sentence breaks as commas. Measured: the takes rose +2.15 semitones on a comma used as a break, in 89% of 18 takes. It sounds like she is asking a question the whole time. A genuine mid-sentence comma is fine.
- **Cut call-to-action lines** ("hit like and share this video", "the algorithm", "so lock in, here we go", "comment X and send this"). 16 of 18 takes tipped the head past 8 degrees on them, and they pulled a smile.
- **Spell for the voice.** A name said as letters is written as letters ("U G C" for "UGC"), and BEATS says it is three quick separate letters. Numbers as words ("ten nine"). American spelling: a British spelling made VidLab stumble and speak prompt words in both takes. No quote marks inside the line.
- A quote stays inside one clip when it fits. A long one may split at its own comma.
- A full video is 30 to 50 s (about 170 to 190 words). Use a real script that already worked, word for word. If you cut lines, list every cut.
- Plain words. No claims about the product that are not true.

## 3. clips.json
```json
[
 {"id": "c1",
  "line": "I stopped scrolling at night and started reading before bed. Ten pages a night. In one month I finished three books, and I sleep so much better now.",
  "tone": "like telling a friend a habit that really changed her month",
  "ends": "\"bed\", \"night\" and \"now\"",
  "beats": "\"stopped scrolling\" firm and louder; \"at night and\" quick; she punches \"reading\" and \"bed\" drops low. ...",
  "small": "\"at night and\", \"in one\" and \"I sleep\"",
  "round": "\"scrolling\", \"books\" and \"so\""}
]
```
The filled prompt for exactly this clip: `prompts/talking-direction-example.txt`.

## 4. The direction prompt (`prompts/talking-direction.txt`)
One template for every clip. Only the slots change:
- `{TONE}`: the "like ..." clause ("like telling a friend something that really matters to her").
- `{ENDS}`: the last word of every sentence in the clip, quoted. If the clip's last sentence goes on in the next clip, end the line with a comma and add: `; the sentence goes on in her next clip, so on "X" her voice stays level`.
- `{BEATS}`: word by word, written from the real-creator word study (real-creator-numbers.md):
  - the key words of the topic "louder" (NOT "higher": real creators stress them by loudness)
  - emotional words "louder" or "heavier"
  - a name said in letters "firm, three quick separate letters: U, G, C"
  - numbers and references "clear and steady"
  - runs of small words "quick" or "fast and flat"
  - the last word of each sentence "falls", "drops low" or "settles low"
  - at most one "she slows on ..." per clip
- `{SMALL}`: 3 runs of small words that stay small in the mouth. `{ROUND}`: 3 words with rounded lips. `{LINE}`: the clip line.
- The fixed lines stay as they are: "Every sentence is a plain statement, never a question...", "Her face stays calm, serious and mostly still, eyebrows level; the voice carries the emphasis, not the face. No smiling, no grinning.", "HEAD: upright and centred, no tilting or leaning. A small quick nod on each stressed word...", the camera line, "Audio: only her voice, close and dry."
- **VidLab's limit is 2,000 characters.** prompts.py stops above it. Trim BEATS first.
- For a man: he/his instead of she/her, and "Warm and natural" instead of "Warm and feminine".

Banned, with what happened:
| Wording | What it did |
|---|---|
| "tilt" or "lean" (positive) | came out about 3x too big. Only "no tilting or leaning". |
| a smile on a word ("at most a faint smile on X") | the head tilted 8.5 to 21 degrees on X, 4 of 4 lines |
| "calm", "soft", "under-acted", "small quick mouth" for the VOICE | flat, even, mumbly delivery |
| brow lifts, "her face turns serious" | faces changed 2 to 3x more than real creators, worried raised brows |
| a book or Bible in the camera line | VidLab ADDED a Bible to a frame that had none |
| per-persona movement lines ("turn your head", "lively", "point at the lens") | more tilt |
| warm sign-offs ("bless you", "love you guys" style goodbyes) | a lean or a tilt with a smile, 3 of 3 takes, even with no smile line |

## 5. Generate (`gen.py`)
- Model `vidlab-video-flash` (VidLab 1.5) in **start frame + prompt mode** (not the "talking video from text" mode, which reframes the shot).
- Input `{prompt, accent: "American", aspect_ratio: "9:16", images: [start frame url]}`, max cost $0.45. $0.40 per take: 10 s, 720x1280, 24 fps, with its own audio.
- **2 takes per clip** (up to 4), all at once. Quote first, check the balance first. VidLab allows about 20 starts per 10 s. gen.py spaces them and retries 429s (not charged). Takes come back within minutes.
- VidLab always pauses at full stops and leaves silence at the end. It also adds a mirrored strip at the right edge. build.py fixes both.

## 6. Pick takes (`scribe.py` + `check_takes.py`, then look)
Reject a take when:
- a word is missing, added or wrong (numerals and spelled letters are normalised, check US/UK spelling by eye)
- an audio event (sigh, gasp, laugh, snore) sits inside the speech (one right after the last word is outside the cut, that is fine)
- the last word ends after 9.9 s
- a sentence end sits more than +1 semitone above its own phrase (a question sound)
- the head tilts more than 15 degrees, or more than 0.5 s past 8 degrees
- in the hook clip: a tilt over 8 degrees or eyes wide over 0.35 in the first 1.2 s

Rank the rest: sentence ends at or under -1 semitone first, then less tilt. Then **look at the contact sheets**: hands, objects moving, the face drifting.
Typical re-roll causes: VidLab drops small words in long references ("chapter", "verses": 4 of 4 takes), sign-offs tilt (4 of 4), very short sentences ("That's it.") end high, "App Store." ends high.
In a batch: re-take only hard rejects (wrong words, cut off, sounds in the speech, tilt over 20 degrees). For soft ones (a small end rise, tilt 8 to 15 degrees) use the least-bad take and say so.

## 7. Voice (`voice.py`)
Each picked take: its OWN VidLab audio -> Audio Isolation only if the take has room sound -> ElevenLabs speech-to-speech into your voice -> aligned back to the take.
- **Room gate:** the level 100 ms after a word followed by a 0.2 s+ pause, under that word's peak. Above -28 dB: isolate first. Drier takes go direct (isolating a dry take only cost pitch range). `voice.py --room-only` prints it without any API call.
- **Speech-to-speech:** `eleven_multilingual_sts_v2`, stability 0.0, similarity 0.75, style 1.0, speaker boost on, `remove_background_noise` on when the input was NOT isolated. Measured lag after alignment: 0 to 2 ms.
- Speech-to-speech copies VidLab's melody. Expression comes from the direction prompt, never from these settings (they moved the pitch range by about 1 semitone at most).
- **Voices differ.** One cloned voice lifted sentence ends by about 3.5 semitones and flattened pitch between words (1.56 vs real 2.32 st). Two others kept the falls. Test a new voice on one take with `endpitch.py` before a batch.
- **Stability 0 varies run to run.** It sometimes turns a falling sentence end into a rise (found in 6 of 20 videos: "-4.1 -> +2.4 st", and a plain re-run gave -4.1). Run `endpitch.py work/<take>_sts.wav tr/<take>.json` on every take. Where a fall (under -1 st) came out above +0.5 st, delete `work/<take>_sts.mp3` and run voice.py for that take again (up to 4 tries).

## 8. Edit (`build.py`)
- A pause is cut down to (source time): sentence 0.22 s, comma 0.12 s, inside a phrase 0.08 s.
- Output-time pauses are ALWAYS cut above: sentence 0.48, comma 0.50, in-phrase 0.33 s. They MAY be cut (longest first) above 0.40 / 0.36 / 0.28 s while the budget lasts.
- **Budget: about 2.3 jump cuts per 10 s** (real creators: 0 / 2.0 / 2.7), clip joins counted. Jump cuts are normal for real creators. Too many read as edited.
- Speed per clip 1.00 to 1.20x toward 245 words per minute, picture and sound together. Every piece is a whole number of 30 fps frames, so nothing drifts.
- Each cut sits where the frames before and after look most alike (the smallest visible jump).
- The video starts 0.10 s before the first word and ends 0.25 s after the last word. Fades of 8 to 10 ms at every cut.

## 9. Sound and finish (`finish.py`)
- **Dry chain:** 90 Hz high-pass, a small presence lift (+1.5 dB around 2.5 to 5 kHz). **NO compressor** (it flattened stressed words by 1.4 to 5.4 dB). **NO reverb, NO room tone.** -14 LUFS, true peak -1.5 dB.
- Then the iPhone mic model on the voice stem only (once).
- Music is optional, about 17 dB under the voice while she talks, ducked by her voice. Use only music you may use. Also keep the version without music, so the sound can be added in the app.
- **Hook text on top for the whole video**, inside the safe zone (x 120 to 960, y 230 to 1480). No word-by-word captions needed.
- The real app or product, if you show one: a recording of the released build, as an inset or a cut-in. Never a mock.
- The iPhone filter runs **once over the whole composed frame** (hook text included). Never twice: grain and sharpening double.
- Cover = the frame at 0.7 s of the finished file.

## 10. Measure and report
Report, against the real numbers (real-creator-numbers.md): words vs script, words per minute, first word and end, jump cuts per 10 s, sentence ends vs phrase, head tilt, blinks, lips following the voice, pitch range on the voice stem. Say what you measured. You cannot hear or watch, so never say it "sounds" or "looks" good.

Three full videos made with this recipe (the ones that passed):
| | length | wpm | jump cuts | sentence ends vs phrase (share above) | loudness SD between words | pitch SD | head tilt SD / max | nods per 10 s | blinks per min | lips follow voice |
|---|---|---|---|---|---|---|---|---|---|---|
| video A | 45.1 s | 237 | 12 | -1.63 st (27%) | 5.05 dB | 2.01 st | 3.3 / 15.0 deg | 10.7 | 61 | 0.28 |
| video B | 44.8 s | 238 | 11 | -2.73 st (29%) | 5.67 dB | 2.44 st | 3.0 / 11.9 deg | 15.0 | 63 | 0.24 |
| video C | 44.2 s | 230 | 11 | -2.52 st (33%) | 4.45 dB | 2.01 st | 2.5 / 10.7 deg | 12.7 | 58 | 0.32 |
| real creators | | 257 | 0 to 2.7 per 10 s | -2.12 st (30%) | 5.78 dB | 2.32 st | 1.2 to 8.1 deg | 9 to 14 | 4 to 60 | 0.21 |

Still above real after this recipe: blinks (58 to 80 per minute, real max 60), big expression changes (1.4 to 2.5 per second, real 0.54), the mouth on small words (0.17 to 0.31, real 0.14), nods (13 to 18 per 10 s, real 9 to 14). Heads are a little stiller than real.

## 11. Other routes tested
- **Voice first, then lip sync** (the most expressive: 10.9 st pitch range): an ElevenLabs `eleven_v3` line with the pauses cut (about 240 wpm), then a lip-sync model on a VidLab take (HeyGen lip sync, about 1 credit). VidLab has no audio-driven lip sync. Wan 2.7 lip sync opened the mouth wider than any real creator.
- **Motion transfer from a real creator** (`reactions/reaction.py --seconds 10 --voice ID`): the persona in the real clip's frame 0, Motion Control driven by the real clip, the real audio voice-swapped. Human cadence, lips within a few ms. But the script is whatever the real creator said. Kling 3.0 Motion Control was best ($1.30 per 10 s), Kling 2.6 $0.70.
- **Wan 3.0 Prime and MAGI-2 native talking:** looser lips and over-acting. Not used.

## 12. Mistakes that led here
1. **Room sound.** A fake car reverb and room tone added while finishing. "It sounds like it's in a room." Removed for good. VidLab also bakes in a little room: hence the isolation gate and "Audio: only her voice, close and dry".
2. **Flat delivery.** Caused by the direction words ("calm", "soft", "under-acted", "small quick mouth"), not by ElevenLabs. The compressor was the only processing step that flattened it.
3. **The "18 semitones" mistake.** Real creators were first measured with their music underneath, and the pitch tracker followed the music. With the music removed they span 4.9 / 6.8 / 10.1 semitones. Always measure pitch on the voice alone.
4. **Too many jump cuts** (3.4 per 10 s) from short lines of 15 to 27 words. Fixed with 22 to 38 word lines and the cut budget.
5. **A sassy head tilt or wide eyes in the first second.** Calm first words, "eyes normal size, never widening", "no tilting or leaning", re-roll.
6. **The question sound.** Commas as sentence breaks plus call-to-action lines. Fixed with real full stops, the ENDS slot and the endpitch check.
