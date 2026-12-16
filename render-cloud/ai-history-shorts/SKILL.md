---
name: ai-history-shorts
description: Make an AI history Short (75 to 105 s, 9:16 painted 2D animation) from any true historical story using Claude and ChatCut Desktop. Use when the user says "make an AI history Short", "make a history Short", "turn this true story into an animated Short", or asks to build a painted history video in ChatCut.
---

# AI History Shorts (ChatCut Workflow)

## Accounts (set up before the first run)

- A ChatCut account with credits. ChatCut Desktop is a free download from `https://chatcut.io/desktop`; sign in to the app before the first run. Frames, clips, voice and music use credits.
- No environment variable: the kit drives ChatCut Desktop through the agent, and the agent must have ChatCut's tools connected (Step 0).
- A 76 second Short cost about 52 credits (about $13).

This kit is not part of the engine-only render flow: `render-flow` never runs it, and it cannot make a video without the accounts above. Nothing here has been rendered on this repo's test machine.

Build a finished 75 to 105 second vertical (`1080x1920`, 9:16) painted 2D animated history Short from any true story, driven directly from chat through ChatCut Desktop.

Works the same in Claude Code, Antigravity, Codex, Cursor, or Manus. Any true history story works; Wojtek the bear is included in `prompts/` as the worked example.

## Hard rules (never break these)

1. **Permission prompts stay untouched:** Every download, shell step, or install must go through the host's normal permission prompt. Never skip, auto-approve, or bypass prompts, never add permission rules, and never use any installer other than ChatCut's official page (`https://chatcut.io/desktop`).
2. **Ask before every paid ChatCut step:** Before generating character sheets, frames, video clips, voice, or music, show the user the exact plan (counts and settings) and the quoted credit cost, then **wait for their explicit OK**. Never spend credits silently.
3. **Never post or publish:** Stop at the exported `.mp4` file (plus optional title ideas). Never post, upload, or publish to any platform.
4. **Fact-check every line:** Never invent historical facts. Back every script line from a real source page first, and prefix any debated or legendary claim with `"They say"`.

---

## Step 0: Automatic ChatCut Desktop setup

As soon as this skill loads, check whether ChatCut's tools are already connected in this session.

- **If ChatCut tools are already connected:** go straight to Step 1.
- **If ChatCut tools are NOT connected:** start the setup immediately without waiting to be asked:
  1. Tell the user in one plain line: `Installing ChatCut Desktop now (free download; generating the video requires a ChatCut account with credits).`
  2. Run the official setup flow:
     `Read https://chatcut.io/desktop to install ChatCut`
     Read `https://chatcut.io/desktop` and follow its official steps to download, install, and connect ChatCut Desktop to this session, going through the host's normal permission prompts at each step.
  3. Once ChatCut Desktop is connected (and the user has signed into their ChatCut account when prompted by the app), continue straight into Step 1 in this same chat.
  4. If the ChatCut tools still don't show up after the install finishes, tell the user to reload the tools (or open a new chat) and type `continue`; then pick up at Step 1. If ChatCut asks them to sign in or pick a plan, let them do that in the ChatCut app first, since Credit gate 1 needs an account with credits.

---

## Step 1: Pick and verify the story (the 3 checks)

If the user named a story, test it against the 3 checks below. If they said "you pick", propose 3 candidates that pass all 3 checks and let them pick one:

1. **It is true:** backed by a reliable reference page (such as Wikipedia or a historical archive).
2. **Almost nobody knows it:** skip textbook staples everyone has seen a hundred times.
3. **One moment sounds impossible:** a single visual beat that stops a viewer cold at second 0 (worked example: a bear carrying artillery shells into battle while soldiers eat nearby).

---

## Step 2: Write the fact-checked script and shot table

Read `prompts/script_prompt.md` and `prompts/shot_table.md`, then read the subject's Wikipedia page (or primary historical source) live before drafting.

Every script must obey all **9 format rules**:

1. **Length:** 75 to 105 seconds (220 to 250 spoken words, present tense, short punchy sentences averaging 7 to 9 words).
2. **Second 0 drop-in:** Start mid-scene on the most surprising moment with zero intro, zero logo, and zero title card inside the video.
3. **Visual rhythm:** Plan a fresh framing or camera move every 1.5 to 3 seconds (about 29 to 32 shots for an 80-second Short) so no frame sits still.
4. **Narrator pace:** One calm narrator at about 160 words per minute (roughly 20% natural pause between sentences).
5. **Captions:** 2-word mustard-yellow captions with a thick black outline, shown whole (both words at once) and centered low in the frame (details in `prompts/caption_spec.md`).
6. **Second-15 curiosity beat:** Place a sharp question or reveal pivot around 15 to 18 seconds in to carry viewers into the middle act.
7. **Hold the hero's name:** Introduce the person or animal's name roughly a third of the way in (or keep it out of the title completely).
8. **Hard-stop ending:** Close on one line of irony, modern tie-in, or moral, then end the video within 1 second of the last word. No outro, no "follow for more", no end card.
9. **Title formula:** Deliver 3 title options at the end: 5 to 8 words, Title Case, one emoji at the end, never naming the hero (example: `"The Bear Who Fought In World War II 🐻"`).

Output:
- Save the approved script, source notes, and full shot table (`# | line | frame | motion`) in the working folder.
- **Fact-check gate:** Show the user the script, flag any `"They say"` debated lines, and wait for their OK before moving to Step 3.

---

## Step 3: Lock the look with 2 character sheets

AI frames drift if you generate 30 shots cold. Before generating any scene frame, build **2 character sheets** in ChatCut so every shot shares one consistent artist and cast:

1. **Sheet 1 (Lead):** The main figure across key stages/expressions (worked example: Wojtek as a cub and as a grown bear in a beret).
2. **Sheet 2 (Supporting cast):** The 2 to 4 recurring people around them (worked example: the 3 soldiers he lives with).

Read the exact style line in `prompts/style_line.md`. Keep the style description word for word, swapping only the cast reference sentence (`Keep the bear and the soldiers exactly as in the reference sheets.`) to match your story's sheets.

- **Credit gate 1:** Show the 2 character-sheet prompts and their quoted ChatCut credit cost. Wait for the user's OK before generating.
- Inspect both sheets with the user and confirm they match the painted cel-shaded look before generating scene frames.

---

## Step 4: Generate frames, 3-second clips, voice, and music in ChatCut

Create a `1080x1920` (9:16), `30 fps` project in ChatCut, then run the 4 generation passes in order. **Stop and get the user's OK with the credit quote before each paid pass:**

1. **Painted frames (1 per shot, typically 29 to 32 frames):**
   - Pass both character sheets as image references plus the exact style line from `prompts/style_line.md` on every frame.
   - Generate in 9:16 portrait. Avoid blood, gore, and text inside the artwork (`No text, no letters, no captions, no watermark.`).
   - *Credit gate 2:* Show frame count + quoted credits -> wait for OK.
   - Review the frames grid with the user; regenerate only any clearly broken frame before animating.

2. **3-second video clips (image-to-video, 1 per frame):**
   - Animate each approved frame into a 3-second `9:16` `720p` clip using the `motion` column from the shot table (pushes, subtle action, drift, reactions; keep motion simple so faces hold).
   - *Credit gate 3:* Show clip count + quoted credits -> wait for OK.

3. **Voiceover track:**
   - Generate the approved script with a calm British documentary narrator voice at **`1.08x`** speed (targets ~160 words/min).
   - *Credit gate 4:* Show character/word count + quoted credits -> wait for OK.
   - Pull the word-timed transcript in ChatCut so every cut aligns with natural pauses between lines.

4. **Quiet music bed:**
   - Generate a subtle cinematic/documentary instrumental bed that sits quietly under speech (no vocals, no sudden loud drops).
   - *Credit gate 5:* Show prompt + quoted credits -> wait for OK.

*(Reference cost from our worked 76-second Wojtek run: **52 credits total**, about **$13** on ChatCut's **$25/month Plus plan** -> 32 clips `43.52`, pictures `6.86`, voice `1.11`, music `0.22`; about 35 minutes from first frame to finished file.)*

---

## Step 5: Assemble the cut and apply the 2 pacing + caption fixes

Place the voice track on frame 0 (`0.00 s`), lay the quiet music bed underneath (ducked cleanly under speech, target finished loudness around `-14` to `-16 LUFS`), and cut each 3-second clip onto its matching spoken line's pauses.

Apply the **2 fixes** that separate a rough cut from the finished format:

1. **Long-line pacing fix (lines over 3 seconds):**
   - Never hold a frozen final frame on a line that runs past 3 seconds.
   - Either add a brief extra bridging frame + 3-second clip (asking credit OK first if generating new ones), OR gently slow the clip down to as low as **`0.83x`** (in our Wojtek run: 3 extra shots added, 5 clips slowed between `0.83x` and `0.95x`, and a 2.8-second callback reuse of the promotion clip on the final line).

2. **2-word centered captions fix:**
   - Do **not** use word-by-word animated reveal, which pulls visible words off-center.
   - Apply the exact spec in `prompts/caption_spec.md`: whole-card **2-word captions**, mustard yellow `#F4C430`, black stroke `#111111` width `6`, font size `76`, centered horizontally and positioned low in the frame (~80% down, `top: 1490` on `1080x1920`).
   - Re-styling captions and re-exporting in ChatCut costs **0 credits**.

---

## Step 6: Side-by-side QA and export (no posting)

Before handing over the final file, inspect the rendered export (and compare it side-by-side against a benchmark Short in the same format if the user supplies one):

- Second 0 opens mid-action with the first spoken line starting immediately and first caption on screen right away.
- Every shot changes cleanly every 1.5 to 3 seconds with no frozen holds or black frames.
- Captions show 2 words at a time, centered low in frame, legible over both bright and dark scenes, with every historical name spelled right.
- Voice sits clear above the quiet music bed with no dead-air drop-outs.
- Video stops dead within 1 second of the last spoken word.

Export the finished `1080x1920`, `30 fps` `.mp4` locally and present 3 title options (5 to 8 words + 1 emoji, hero unnamed). Do not post or publish anything.

---

## Optional Step 7: Schedule a week on ChatCut's calendar

If the user asks to turn this into a weekly schedule (for example 2 true stories a day split into Fact Check, Script, Frames, Clips, Voice, and Side-by-Side QA blocks), read `prompts/week_calendar_prompt.md`.

Every scheduled paid block MUST be set to **"Ask every time"** and include the mandatory safety line:
`Before any paid generation, show me the plan and the cost and wait for my OK. Do not post or publish anything.`

Remind the user that ChatCut scheduled tasks run only while ChatCut Desktop is open and the computer is awake.
