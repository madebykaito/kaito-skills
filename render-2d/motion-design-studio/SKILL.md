---
name: motion-design-studio
description: Direct, animate, render and quality-check short product films, app launches, kinetic typography, 3D brand reveals and interface demos. Use for code-driven motion design, adapting a cut to another aspect ratio, or refining timing and sound on an existing spot.
---

# Motion Design Studio

Deliver the playable movie when the user asks for a video. If they ask only for a storyboard, prompt, source file or critique, stay within that scope. Match their language and preserve approved choices through revisions.

This file works on its own. The optional ZIP adds an editable ten-second example and a frame checker. If only this Markdown file is present, implement the process below in the project using the available renderer.

To use it with a skill-aware agent, place the folder `motion-design-studio` in the agent's skills directory with `SKILL.md` at its root. With only this file, create that folder first. You can also attach the file to a coding session and ask the agent to follow it for a single project.

## Start with the change the viewer should see

Write the premise in one line. For example, a creator turns a design into a paid order. Pick the object the viewer will track from first frame to last. A file can become a product card, dock into checkout, then reappear as a thumbnail on the receipt. Each pose has a reason to exist.

1. Inspect the reference movie, available fonts, logo geometry, product copy and existing project before choosing a renderer. Carry forward requested duration, aspect, frame rate, sound and the parts the user liked.
2. Identify one action and one visible consequence. Choose one visual signature, such as a chrome surface, a folded sheet or a moving aperture. Tie it to the product. For an editing tool, animate a selection becoming the finished export. For analytics, let the selected range become the chart.
3. Default to an editable local render when practical. Keep type, numbers, logos, cursors and fine UI as separate vector or text layers. Use a scene graph, a mesh or a shader for objects that rotate in depth. Use an existing project stack where it works.
4. Distinguish an illustrative screen from a documented product flow. Use approved copy and prices for real offers. If the brief is a concept, keep any fictional values consistent and mention them at handoff.
5. For a loosely specified short ad, start at 10 seconds, 60 fps, 1920 x 1080 for landscape or 1080 x 1920 for mobile. State any material assumptions briefly and proceed.

## Block the edit before polish

Give each beat a landing frame, a direction of travel and a sound cue. The table is a worked example for a ten-second product film. Scale or replace it for a different story.

| Time | Picture and movement | What must read | Sound |
| --- | --- | --- | --- |
| 0.00–0.43 | Start close on a rotating detail. Pull back as the product edge enters. | Shape and material | Dry contact |
| 0.43–1.95 | Fan the other cards behind the hero. Reveal two lines through separate masks. | The promise | Two small, offset card taps |
| 1.95–2.74 | Send the side cards away. Carry the hero along an arc to its checkout slot. | Same product | One latch when it seats |
| 2.74–3.80 | Settle the price. Move the pointer in from the edge and compress the button. | Name, price, action | Click at contact |
| 3.80–4.42 | Expand a circle from the pointer tip. Swap the scene at full coverage. | Acknowledgement | Brief, rounded impact |
| 4.42–5.65 | Reveal paper from a stationary slot. Keep numbers readable. Pull back the audio before impact. | The outcome is pending | Sparse roller ticks |
| 5.65–7.23 | Stamp the receipt. Release a few physical particles with gravity. | Confirmed result | Strongest transient, then short decays |
| 7.23–8.19 | Carry the accent color across frame with staggered diagonal planes. | Direction into brand | One restrained landing |
| 8.19–10.00 | Assemble the mark, reveal the wordmark, then hold the final pose. | Brand and next step | Decay into a clean end |

At 60 fps the click lands on frame 228 and the stamp on frame 339, counting from zero. Place events in seconds and convert once. Render frame `i` at `i / fps`, ending at `round(seconds * fps) - 1`. Seed particles once so a still, a partial rerender and the same frame of a full export agree.

## Design the motion

- **Timing.** Separate anticipation, travel, impact and settle. Start a 60 fps button press with 4 frames of compression, 3 of rebound and 6 of settle. Start secondary objects 3–6 frames apart. Give small details shorter travel than the main object.
- **Curves.** Clamp `u = (t - start) / (end - start)` to 0–1. Use `u*u*(3-2*u)` for camera travel, `1-(1-u)^4` for a fast entrance, and `1 + 2.32*(u-1)^3 + 1.32*(u-1)^2` for a light overshoot. Keep the final mark geometrically exact. Apply spring motion to the carrier, with crisp text inside it.
- **Continuity.** When a layer changes parents, compute its new local transform as `inverse(new_parent_world) × old_world` at handoff. Animate toward its destination from there. For an arc, interpolate endpoints and subtract `height * sin(pi*u)` from screen Y. Test both sides of the handoff.
- **Depth.** Rotate real geometry and transform its normals. Keep the studio lighting stable so highlights move across the surface. Start with one broad key, a narrow rim, a dark reflection band and a weak accent bounce. Use depth testing for intersecting surfaces. Keep contact shadows tight and cast shadows wider as the object rises.
- **Typography.** Animate clipped baselines or words. Measure the actual typeface at final scale, including accents and descenders. Check the longest price, product name and CTA after any copy change. Keep cursor tips on target while the cursor body clears the label. Use a shaping engine for scripts that need it.
- **Detail.** Add a moving reflection where the material turns, a small scale reaction at contact, or a release of particles from the impact point. For each new detail, check whether it helps identify material, motion or consequence. Reduce the opacity or count where it competes with the claim.
- **Speed.** Preview the fastest move frame by frame. For judder, sample the moving object at 3–5 subframes over about half a frame interval and average in linear light. Keep the text pass sharp. For costly renders, cache static backgrounds, geometry and shadow masks.

## Choose a technique for the hardest shot

Prototype the most demanding two seconds before committing the full render. Use one of these recipes where it serves the brief.

**Chrome object on print.** Sample a closed 3D curve. At each sample build a local frame from the tangent and a perpendicular vector. Sweep a circle around the curve and join adjacent rings. Rotate the positions and normals together. Use the reflected view direction to sample narrow and wide light bands. Keep a dark band next to a highlight so the surface still reads as metal on a small screen. Render the mesh separately from the cover type. For a curve whose tangent approaches the up axis, transport the previous frame to avoid sudden flips.

**Embossed token.** Start with a beveled cylinder. Rasterize an approved mark into a signed distance field. Raise it slightly on the face, bevel its edge and modulate the rim normal by angular position for fine ridges. Preserve the mark's aspect ratio. Animate the token toward camera, slow its spin as the face turns forward and match the mark's center to the final vector lockup. Switch to the vector when both silhouettes coincide. Use a neutral symbol when no approved logo is available.

**Interface to physical object.** Parent a product card to the checkout only after both share a pose. Put the paper behind the printer lip and reveal it through a fixed clip. Keep the barcode, amount and title in paper coordinates. On impact, compress the stamp, displace the paper a few pixels and let both recover. Use `x=x0+vx*t` and `y=y0+vy*t+0.5*g*t*t` for particles in a downward-positive canvas. Spawn them outside the amount's bounds and delay the second group by a few frames.

**Cinematic reveal.** For a camera tool, map the typed action to a real orbit around a lit 3D subject. Use near, middle and far objects so changes in perspective are obvious. Drive the camera transform and the orbit readout from the same angular parameter. Composite bright effects in linear light with a soft falloff. Check the brightest frame for clipped text, abrupt shader cutoffs or non-finite pixel values.

## Recompose for each format

Use anchors for headline, hero, interaction target and safe text area. Put landscape copy around the left third and the object around the right third. In portrait, stack the headline above the object, increase its relative size and move the click target clear of platform controls. Recompute travel distance, clipping masks and cursor positions. Derive a radial wipe's final radius from the farthest corner. Retain the approved event times.

Use the same timeline for all layouts. If the source is flattened and a clean reflow is impossible, describe that limitation and choose a faithful crop or a rebuilt layout according to the brief.

## Sound that follows the edit

- Keep music, foreground effects and voice on independent tracks. Respect silent briefs. If music is requested, work with an authorized supplied track or an eligible public-domain score and identify the source and adaptation. Keep track of recording rights separately. Keep third-party assets out of shareable source bundles unless redistribution is covered.
- Pick a few precise contacts and keep the gaps quiet. Trim leading silence from samples. Align the transient to the impact, with attack sample `round(event_seconds * sample_rate)`. Use restrained stereo placement matching the object's position. Listen in mono too.
- To build tension, narrow the sound during the setup, bring small details closer together, then duck the bed for 150–250 ms before the hero impact. Restore weight exactly when the result appears. Protect that pause from reverb tails. If the mix feels noisy, mute broad swishes, long mechanical loops and excessive bright ticks first.
- With a full music mix, try about -14 LUFS integrated and at most -1 dBTP as starting points. Sparse effects can sit much lower. Keep the quiet spaces. Check the decoded AAC for clipping, harsh transients and an abrupt tail.
- For an audio-only revision, preserve the picture stream. Prepare the replacement audio to the exact duration, then run `ffmpeg -n -i approved.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -movflags +faststart revision.mp4`. Compare the video hashes of both files with `ffmpeg -v error -i approved.mp4 -map 0:v:0 -c:v copy -f hash -hash sha256 -`, substituting each filename.

## Render and verify

1. Review the hook, most crowded frame, interaction, result and end card. Also inspect the frame before and after each cut. Check at phone size and at actual output resolution.
2. Make a low-resolution motion proof. Watch for objects that teleport, shadows left behind, type that crosses a mask and particles covering price or logo. Inspect the audio against the same picture.
3. Export to a fresh filename. A broadly useful delivery is H.264, yuv420p, Rec.709, constant frame rate, fast start and 48 kHz stereo AAC when sound is present.
4. Decode the finished file end to end. Compare dimensions, cadence, frame count, duration and audio presence with the brief. Inspect isolated spikes in frame differences and near-black blocks. A legitimate flash may also trigger a detector. Review the adjacent frames before changing it.
5. Keep the approved previous version. Deliver the movie with a short note on material choices and anything unverified. Only claim tests actually run. When sharing a project, keep paths relative and exclude credentials, machine-specific paths, caches and unrelated or restricted assets.

## Optional working example

The ZIP includes a fictional storefront, sample prices, a procedural 3D object, short contact sounds and an export checker. It works offline after setup. Run the following in a writable copy of the skill folder. The tested setup uses Python 3.12 with FFmpeg and ffprobe on PATH, including libx264 and AAC support. The example uses a locally installed sans serif. No GPU, account, model or paid service is required.

```sh
python -m pip install -r requirements.txt
python scripts/render.py --still 1.4 --size 540 --out hero.png
python scripts/render.py --size 540 --fps 30 --out proof.mp4
python scripts/render.py --layout wide --out wide.mp4
python scripts/render.py --layout tall --out tall.mp4
python scripts/audit.py wide.mp4 --size 1920x1080 --fps 60 --seconds 10 --audio yes
python scripts/audit.py tall.mp4 --size 1080x1920 --fps 60 --seconds 10 --audio yes
```

- Copy `example.json` to a project file and pass `--config project.json`. Partial overrides work. Use short Latin-script copy, a two-line headline and a six-digit RGB accent. For a silent export add `--mute` and check with `--audio no`.
- Edit `scripts/render.py` for beats, anchors, typography, UI, timing and contact sounds. Edit `scripts/sculpture.py` for the mesh, normals and highlights. The example uses a fixed ten-second timeline and sorted triangles for this single object. Adapt the scene code to a new brief. A color and copy swap alone rarely explains a different product.
- Run `scripts/audit.py` on any local MP4. It samples a small grayscale image from every decoded frame, reports frame indices for inspection, and checks optional expectations. It cannot judge type, factual claims or whether sound fits the scene.

## Example request

> Use $motion-design-studio to make a ten-second landscape launch for a photo editor. A stack of prints folds into the crop tool. A click locks the crop and a clean print slides out. Use an ivory background, cobalt accents and precise paper sounds. Build tension just before the print appears. Deliver a 60 fps MP4 and an editable project.
