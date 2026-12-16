# Examples

Two whole books to copy patterns from. Both passed every check.

## `extreme_earth/`: the skill's own test run
One request in an empty folder ("make a pop-up book about the most extreme places on Earth"), 6 spreads, 31.2 s. A fresh Claude Code session made it from this skill alone: `book.json`, one art file per spread, `cover.js`, `sources.md`.

What each spread shows how to do:

| file | place | worth copying |
|---|---|---|
| `art/01_everest.js` | Mount Everest | a mountain in layers (far range, the peak, a ridge in front), a string of prayer flags, tents, a yak, climbers |
| `art/02_challenger_deep.js` | Challenger Deep | a cut through the sea instead of a landscape: the sky card is the water, a ship on the surface, a paper Everest standing in the trench at its true height against the depth, a submersible with a lamp, jellyfish on wires |
| `art/03_death_valley.js` | Death Valley | an instrument as the landmark (a big thermometer), dunes and badlands, desert animals |
| `art/04_vostok.js` | Vostok Station | a night scene: aurora ribbons, moon and stars, snow, huts, a tracked vehicle, and `parka()`: a person in a hood built on `E.person` |
| `art/05_angel_falls.js` | Angel Falls | a waterfall in strips with mist and a paper rainbow, a tabletop cliff, a canoe, jungle in front |
| `art/06_dead_sea.js` | The Dead Sea | water as a layer, a bather floating on it, a sun that sinks (`rise` with a negative `v`), palms, a camel |
| `art/cover.js` | the cover window | six miniatures of 2 to 6 pieces each |

Its plane heights (`"plane": {"y78": ...}` in `book.json`) show both choices: over the landmark's top (17.6 to 19.2) and in front of its foot (8.4).

## The 7 Wonders book
It is the starter: `../starter/` (and `example/` in every book folder). Seven built landmarks: a wall with towers, a rock-cut temple in a gorge, an arena, a stepped pyramid, a mountain city, a domed tomb with a garden pool, a statue on a peak.

## Using an example as a book
Copy its `book.json`, `sources.md` and `art/` into a book folder made with `new_book.py`, then `"$PY" engine/make.py stills`.
