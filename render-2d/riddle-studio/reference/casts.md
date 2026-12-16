# Casts and worlds

The riddle is logic; the cast is the hook. Famous characters people know in the first second of a muted autoplay make the same riddle twice as watchable, so every riddle gets a **world**: a place and a cast of three.

## The rule: public domain only
- **Only characters whose original book is public domain**, and only as the original book and its own old illustrations show them.
- **Never a film, TV or game version.** Those designs belong to their studios even when the book is free.
- **Never modern owned characters** (Mario, SpongeBob, Marvel, Pokémon, Harry Potter, anything from a living franchise), and never a real person's likeness. A takedown kills the video and the account that posted it.
- When you're not sure, pick a different cast.

## Ready worlds (`new_short.py --world <name>`)
| world | cast | place | answer moment | example |
|---|---|---|---|---|
| `wonderland` (default, bright) | the Hatter, the Cheshire Cat, the Queen of Hearts; you are Alice | a sunny hall of doors (striped rose wallpaper, painted doors, sky windows), a clear pool of tears rising (chapter 2) | the right door swings open onto the rose garden | `examples/wonderland/` |
| `temple` (the dark night look) | three hooded metal guardians (gold, silver, bronze); you carry a lantern | a flooded stone temple at night | the stone door sinks, daylight floods in | `examples/sinking_temple/` |

**Every new world is bright** (daylight, the coloured-edition palette, `window.THEME = "bright"`), whatever the cast: Olympus in sunshine, Oz in emerald and yellow, Sherlock's Baker Street on a clear morning. Use the dark look only when the user asks for night or horror.

**Wonderland** (Lewis Carroll, 1865; John Tenniel's illustrations, and his 1890 coloured "Nursery Alice"):
- The Hatter: tall top hat with the "10/6" price ticket, a big head, a spotted bow tie, a teacup.
- The Cheshire Cat: a striped tabby (not pink), the enormous grin, and it can fade until only the grin is left.
- The Queen of Hearts: a playing-card queen: crown, red-and-ivory robe with hearts, a heart sceptre. She points and accuses.
- Alice: long fair hair, a blue ribbon, a yellow dress with a white pinafore (the 1890 colours), not a blue dress.
- Lettering: `window.LETTERING = "fell"` (IM Fell English SC, old book print). Digits stay hand-lettered.

## Other casts that are safe, and what to watch
Build these yourself from the Wonderland scenes (keep `room()`, `finish()`, the shot functions; redraw the place and the three characters):
- **Oz** (L. Frank Baum, 1900; W. W. Denslow's pictures): Dorothy, the Scarecrow, the Tin Woodman, the Cowardly Lion. Her shoes are **silver** in the book; the ruby slippers are the 1939 film's.
- **Greek gods**: Zeus (lightning), Poseidon (trident), Hades (helm, dark robes) at three gates of Olympus or the Underworld. Draw them from Greek vase painting, not from any film.
- **Gothic novels**: Dracula (1897: an old man with a long white moustache, dressed in black), Frankenstein's creature (1818: tall, long black hair, yellow skin, no flat head and no neck bolts, which are the 1931 film's), Dr Jekyll and Mr Hyde (1886).
- **Sherlock Holmes** (Arthur Conan Doyle; Sidney Paget's illustrations): the deerstalker, the cape, the pipe, with Watson and Moriarty. Use only the original stories' details.
- **King Arthur, Merlin and the Lady of the Lake**; **Robin Hood, Maid Marian and the Sheriff**: legends, free to use. Draw them medieval, not from a film.
- **Pinocchio** (Carlo Collodi, 1883): his nose may grow as a gag, but **never** on a line that would give the answer away. The riddle must still be solvable by logic alone.

## Avoid
- Peter Pan (special UK rights), Winnie-the-Pooh and Mickey Mouse (the early versions are public domain in the US only, the later looks and the trademarks are not), Tarzan, Zorro and Conan (trademarks), and anything from the last hundred years.

## How a cast changes a riddle (and how it doesn't)
- **The logic never changes.** Keep `riddle/model.py` and its proof; rename the speakers (`GUARDS`), the doors and the claims, then run `prove.py` again. The result must be the same: the same number of worlds, the same single answer.
- **Map each speaker to a character who fits the role.** The one who accuses fits a character who accuses (the Queen of Hearts says "the Cat is lying"). The honest one can be a surprise (the Cheshire Cat).
- **The punchline comes from the character** ("The Queen just likes calling people liars.").
- **The stakes come from the world** (a pool of tears instead of a flooding temple; the Underworld gates closing; the clock striking midnight).
