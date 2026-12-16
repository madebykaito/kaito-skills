# Personas, profile pictures and account names

## Two ways to make a persona
| | Option 1: the paragraph method | Option 2: the JSON method |
|---|---|---|
| Use it for | a talking-head start frame, an influencer look | the same person in many photos, a real phone colour grade, profile pictures |
| How | one flowing paragraph of words: person, place, surroundings, clothes, framing, light, "no text" | a real photo's look written as a detailed JSON (camera, light, colour grade, hex palette) + an invented person. Image A becomes the face reference for every later image |
| Model | `ugc-image-1`, 9:16, 4K, $0.09, about 4 min | `nano-banana-pro`, 9:16, 2k, $0.04 |
| Gives | styled creator frames with strong light. The best VidLab 1.5 start frames | real phone colour, prettier faces, the face holds across images. Skin a bit too even |
| Files | `prompts/persona-paragraph.txt`, `scripts/personas/paragraph.py` | `prompts/persona-json-method.txt`, `prompts/persona-json-example.json`, `scripts/personas/json_method.py` |

Prices seen Dec 2026. You can combine them: write the paragraph, and take the room, light and camera angle from a real photo you like.

## Character sheet: the same face every time
Make one sheet per persona right after you pick her: six views on plain gray (full body front, side, back on top, face close-ups front, side, back below).
Attach it as the reference for every later image and video of her. Without it the face drifts a little in each new shot.
- Prompt: `prompts/character-sheet.txt`. Script: `scripts/personas/sheet.py persona.jpg sheet.png` (gpt-image-2, about $0.03).
- Write her clothes into the prompt if you want a fixed outfit. Keep "real skin with pores, no retouching" or the sheet comes back plastic.
- Re-roll if the face changes between views, a view is missing, or text appears.

## Make it look like a real person (the edits that fixed it)
The first personas looked like a model shoot. The words that caused it: "glam makeup", "glowing skin", "glossy lips slightly parted", "voluminous", cropped or fitted tops, posed head tilts, golden or coloured light. That gave smooth even skin, pouty mouths and model faces.
What passed instead: an ordinary person in an ordinary moment. An exact ordinary age, laugh lines, uneven skin, a real smile, a plain tee, a lived-in room, flat light.
- Drop every beauty word.
- Write the age you want them to look (`ugc-image-1` makes people look younger, `nano-banana-pro` makes them look older).
- Bare face or light makeup. "Unretouched skin with pores, fine lines and slightly uneven tone".
- Plain loose clothes. Head straight. A closed-mouth smile.
- A messy everyday place. Flat daylight.
- Men: "good-looking in an ordinary way, natural skin". Never "glam" or "glowing". A man in a cropped tank top in a gym mirror read as feminine.
- Never describe or copy the real person in a reference photo. Invent a different person. Do not copy the exact outfit.

Re-roll when you see: text or letters, a drawn-on app interface or story header, light stripes over the eyes, plastic skin, bad hands, skin that is two different tones on the face, neck and hands. One added line, "not a screenshot of an app or a story", CAUSED story headers in every image of a batch: keep the plain last sentence from the template.

## Turning a persona into a talking start frame
Best: a real creator's frame 0 with only the person swapped (`prompts/start-frame-swap.txt`, gpt-image-2). It keeps a real room, light and lens. Or use a paragraph-method image directly, resized to 720x1280.
Bare skin, hair worn down, no props, no hands, mouth closed or about to speak.

## Profile pictures for the accounts
The same person as in her clips: attach her reference image + a clean frame from her clips (gpt-image-2 held faces best).
Square 1:1, an ordinary phone photo, face centred for the circle crop, a different place in each picture of a set, no text or logos. Check each one next to frames from her clips.

## Account names and bios
- A pattern people already use: `<name>.<topic>` or `<name>_<topic>`, with two backups each.
- You cannot check if a handle is free without logging in. Say so.
- Bio: one short line in a real creator's voice, at most one emoji, no claims beyond what the product does.
