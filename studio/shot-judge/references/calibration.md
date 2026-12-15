# Calibrating the judge

The thresholds in `rubric.json` are starting values. Vision models agree poorly with people, so the owner tunes the judge on labelled takes on the machine that runs it (the 48 GB M5 Max).

## 1. Pick the vision model

Run `shot_judge.py doctor` first. Then try two or three Qwen3-VL MLX builds on the same 10 takes by setting `JUDGE_MODEL` and running `still --take N --rejudge`. Keep the build that answers in valid JSON every time and finishes a still in under a minute. A larger build is only worth it if it agrees with you more often in step 3.

## 2. Label takes

Judge at least 30 takes across stills and clips, with some you would ship, hold and block. Write one JSON line per take:

```
{"project": "/path/to/project", "target": "takes/s01/still-2.png", "human_verdict": "ship"}
{"project": "/path/to/project", "target": "takes/s02/clip-1.mp4", "human_verdict": "block"}
```

`project` can be left out when you pass `--project`. Decide each verdict before you read the judge file.

Every `gate` disagreement is already in `judge/feedback.jsonl`. Those lines are good labels too.

## 3. Run calibrate

```
python3 shot_judge.py calibrate --labels labels.jsonl --out ~/.kaito/shot-judge/thresholds.json
```

It judges each take again in memory (no judge files are written) and prints:

- `agreement`: how often the judge's verdict equals yours.
- `ship_agreement`: how often it agrees on ship or not ship.
- `rule.<id>`: how often the rule failed, its precision (when it failed, how often you did not ship) and its recall (of the takes you did not ship, how often it failed).
- `suggest.<key>`: the threshold that best separates your ship and not-ship labels for each measured rule, and `suggest.ship` for the score cut.

`--out` writes the suggestions to a new thresholds file. The judge reads `~/.kaito/shot-judge/thresholds.json` on every run, or the file named in `JUDGE_THRESHOLDS`, or `--thresholds FILE`.

## 4. Read the numbers with care

- A rule with low precision fails good takes. Loosen its threshold or lower its weight in `rubric.json`.
- A rule with low recall misses bad takes. A vision rule with low recall is common; keep the person at the gate.
- Thirty labels give a rough cut. Re-run after every 30 new labels and keep the old thresholds file to compare.
- Do not tune toward an aesthetic score. Those reward over-saturated images.
- When you change weights or rules, raise `version` in `rubric.json`. Judge files record the rubric version they used.
