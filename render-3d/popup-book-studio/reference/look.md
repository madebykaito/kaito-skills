# The look

A paper pop-up book lying on a wooden table, filmed from very close. The stills in `reference/look/` are frames from this skill's own tested render (the 7 Wonders book). Open them before you draw.

| still | what it shows |
|---|---|
| `look/01_closed_book.jpg` | frame 0: the shut book seen from above, the title on the cover, a small paper world in the arched window, the paper plane parked on the cover, a pencil and paper offcuts on the table |
| `look/02_spread_great_wall.jpg` | a spread at the moment its tag is readable: the low camera, the layers, the tag, the plane in the sky |
| `look/03_page_turn.jpg` | a page in the air: the camera has pulled back above the open book; left of the page the old scene is closing like a fan into the spine, right of it the next scene is opening out of the spine; the tag is gone |
| `look/04_spread_taj_mahal.jpg` | another spread: a different palette, a different sky piece (a low dawn sun), water strips, a peacock in front |
| `look/05_paper_close_up.jpg` | full-size crop: paper grain, the light rim on every cut edge, soft shadows between pieces |
| `look/06_back_cover.jpg` | the last frame: the book shut again, back cover up, the title on it |

## Everything is cut paper
- **Flat coloured sheets.** Each shape is one flat colour of paper with a visible grain. No gradients that read as airbrush, no outlines, no gloss, no plastic.
- **Hand-cut edges.** Edges are slightly uneven and every cut edge shows a thin lighter rim: the paper's core. The toolkit does both for you (`jit` and `rim`).
- **A soft shadow from every piece** onto whatever is behind it: small pieces glued on a layer cast a tight shadow, whole layers cast a wider one onto the layer behind.
- **Shapes are simple and a little chunky.** A tree is a trunk and three or four blobs. A person is 8 to 10 rectangles and a round head with no face. A mountain is one ridge with two or three lighter facets. Detail comes from many simple pieces, not from fine drawing.

## A spread is one place in 8 to 14 layers
From back to front (see `look/02_spread_great_wall.jpg`):
1. **The sky card**, taller and wider than everything else, with rounded top corners. Two or three bands of sky colour, a few glued clouds, and the sky piece on wires in front of it: a sun that turns, clouds and birds that sway on thin wires.
2. **Far shapes:** distant hills or mountains, pale and cool, small.
3. **The landmark in 3 to 5 layers** so it has real depth: what is behind it, its main body, the parts that stand in front of the body. Its silhouette alone must say what it is, in one second, at thumbnail size.
4. **Near ground:** a slope, a wall, a lawn, a road, with mid-size trees or buildings.
5. **The front layers, nearest the lens:** bushes, big leaves, rocks, and the living things: tiny paper people (hikers, a guide with a flag, someone taking a picture), animals (a llama, camels, a toucan, a cat).

Layers overlap like stage flats. Each one hides the foot of the one behind it. Nothing floats: every piece stands on its layer's bottom edge or is glued to something that does.

## It moves like paper
- It opens sideways, like a real side-bound pop-up book. Every layer is a folded card glued across the spine. As the cover or a page comes over, the cards rise out of the spine and their two halves swing open like wings; the scene is standing, flat, exactly when the page lands, rocks back a little and settles. A soft pop marks that moment. Nothing rises after the page is down.
- When the next page lifts, the same happens backwards: the standing scene folds into the spine as the page goes over it, while the next scene opens on the other side of the page.
- After that small mechanisms keep moving: clouds and birds sway on their wires, a sun turns, strips of water or mist slide sideways, flags flutter, animals bob, a scooter drives off, butterflies flap.
- The fact tag slides up out of a slot at the front of the page, last of all, and slides back down before the page turns.
- One traveller links the spreads: a folded paper plane. It takes off from the cover as it opens, crosses every spread through the sky and lands on the back cover at the end.

## The tag
A cream paper luggage tag with a stitched border in the spread's accent colour and a punched hole. Line 1: the place's name in small capitals. Then 2 or 3 short lines of hand lettering; the line with the number is big and in the accent colour. It must be readable on a phone for at least 1.5 seconds.

## Colour
Every spread has its own 4 or 5 colour families so the book never looks the same twice: green hills and peach sky; rose rock under a dusk-blue sky; warm stone under an amber sunset; white marble under a pink dawn; jungle green under turquoise. The table is warm wood. The light is a warm key from the upper left. The cover is deep teal with a cream title, an orange numeral and gold corners (all settable).

## Camera
It starts above the shut book. The cover opens and the first scene fans out of the spine with it; it is standing 0.6 seconds in. For each spread the camera dives low into the scene, drifts slowly across it while the tag is up, then pulls back above the whole open book just far enough to show a real book with two pages while the page turns. Shallow depth of field: the sky card is soft, the table beyond is blurred. It is never still. It ends above the shut book, back cover up.

## Sound
A light music-box tune (two bars per spread), a paper swish that travels across the stereo field with every page turn, tiny paper ticks while a scene unfolds, a soft pop as it locks open when its page lands, a rustle as it folds away, a soft thud when the book closes. All of it is computed; nothing is sampled or downloaded.

## What it must never look like
Photos or photo textures, smooth 3D plastic, glossy shine, black outlines, AI-generated pictures, flat vector art without shadows, a slideshow of flat pages. If a still could be mistaken for a flat illustration, it lacks depth: add layers between the landmark and the lens and let them overlap.
