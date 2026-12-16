# Caption & Audio Spec

Apply these exact settings in ChatCut after cutting the clips to the voice transcript. Restyling captions and re-exporting uses **0 credits**.

## 2-word yellow captions (exact settings from our worked run)

- **Display mode:** Whole card at once (`reveal: all`), **NOT** word-by-word animated reveal (word-by-word reveal pushes the visible words off-center).
- **Words per card:** `2` (`wordsPerPage: 2`).
- **Case & punctuation:** Sentence case, keep punctuation.
- **Text color:** Mustard yellow `#F4C430` (apply to main text, active token, and stacked active style so every word stays uniform yellow).
- **Outline / stroke:** Black `#111111`, stroke width `6` (plus subtle drop shadow if available).
- **Font:** Heavy geometric sans-serif, `fontSize: 76` on a `1080x1920` canvas.
- **Position:** Horizontally centered, low in frame at roughly **80% height** (`track layout top: 1490`, `height: 111` on `1080x1920`).
- **Start & end timing:** First caption appears immediately on second 0 (`~0.08 s`); last caption clears as the final word ends, and the video ends within 0.5 to 1.0 s after.

## Voice & music mix

- **Voice:** Calm British documentary narrator at **`1.08x`** speed (targets ~160 words/min, ~20% natural pause).
- **Music bed:** Quiet tonal stereo instrumental underneath the voice so gaps between words never drop to dead silence.
- **Loudness target:** Around `-14` to `-16 LUFS` integrated (our final Wojtek master sits at `-14.1 LUFS`).
