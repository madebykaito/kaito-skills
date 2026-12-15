# Bengali and Hindi notes

- Write Indic words in native script and English words in Latin script. Do not romanise Bengali or Hindi ("chai" in Latin letters inside a Bengali line is wrong; চা is right). `lint` SCR-11 fails a line with no native script.
- Keep one Indic script per line. Bengali uses U+0980 to U+09FF and Devanagari U+0900 to U+097F; the danda `।` (U+0964) is shared and ends a sentence in both.
- End sentences with `।`, not a full stop. Questions keep `?`.
- Never pass text through a filter that drops non-ASCII letters or combining marks. Save files as UTF-8 with `ensure_ascii=False`. Text must be unchanged by NFC normalisation; type `য়` as য plus nukta if your editor offers both.
- Numbers: on screen use the form the audience reads (৩০ or 30, pick one per brand). In `vo.provider_text` write numbers the way the voice engine should say them, usually as words in the script of the language ([voiceover](../../voiceover/SKILL.md) section 1).
- Caption lines hold at most 42 characters and 2 lines. Count characters after shaping, not bytes.
- No published words-per-second rate exists for Bengali or Hindi. The rates in [speech-rates.json](speech-rates.json) are provisional. Plan with them, then fit the shots to measured audio with `retime`.
- Code-mixing (`code_mix`) follows how the audience talks in comments. When it is `none`, avoid English words that have a common native word.
