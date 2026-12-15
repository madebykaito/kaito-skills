# Critic rubric

The agent scores the draft after `lint` passes. Score each item 1 to 5. Revise every item below 3, run `lint` again, and score again. Stop after two loops and show the user what is still below 3.

| Item | 1 | 5 |
|---|---|---|
| Hook specificity | Could open any video in the niche | Names a place, number, object or moment only this video has |
| Single subject and question | Two topics or no question | One subject, one question the viewer can say back |
| But/therefore flow | Beats could be reordered without loss | Each line turns (but) or follows (therefore) from the one before |
| Payoff delivers the hook's promise | The hook's question is not answered | The payoff answers it in plain words, before the CTA |
| Loop | The last line is a dead end | The last line sends the viewer back to the first (needed for `loop`) |
| Creator's voice | Reads like an ad agency | Sounds like the voice profile in `brief.voice_profile`, or like one real person talking |
| Audience phrase | No words from `research.json` | At least one phrase used word for word where it lands hardest |
| Transcreated, not translated | Word order and idioms of English | Written in the language: its idioms, rhythm and examples |
| Sendability | Nobody in particular would get it | You can name the friend someone would send it to, and why |

Write the scores and one-line reasons in your reply to the user, not in the project files. For general cuts use [stop-slop](../../../stop-slop/SKILL.md).
