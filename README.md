# Daftari Studio

My study-with-me video maker for the Daftari Notes YouTube channel. It runs on GitHub's computers, so my laptop can be off.

## What it does

A **look** is a background plus the colours that match it (timer papers, ink, dots). From a look the studio makes **pieces**:

| piece | length | what's in it |
|---|---|---|
| intro | 6.5 s | "study with me" paper cutouts |
| focus | N min | the hedgehog studying + a paper timer counting down, a star stepping each second |
| break | M min | the hedgehog resting on a sofa, sipping tea from a cup and saucer, with "break time" and a hopping tea mug |
| end | 5 s | "that's the hour, you did it!" |
| outro | 22 s | "thanks for studying with me" + the app message |

Then it joins them: intro, (focus, break) x rounds, end, outro. The sound is made fresh for the whole video: quiet room ambience, a 2-note bell when focus starts, a 3-note bell when a break starts and at the end, soft pops for the paper pieces.

## The studio page

https://daftari-notes.pages.dev/studio.html (needs my GitHub key once, kept only in my browser).
Pick a look, set the minutes and rounds, press **Make preview pictures** to see one picture of each part (about 2 minutes), then **Approve and build**. **New look** uploads a background and picks matching colours.

## How to make a video without the page

1. Open the repo on GitHub, go to **Actions**, pick **Build a study-with-me video**.
2. Press **Run workflow**, choose the look, minutes and rounds, and run it.
3. When it finishes, the video is in the **Daftari Studio** folder in Google Drive. (Before the Drive key is added, it is at the bottom of the run's page under **Artifacts**, kept 7 days.)

Rough times: a 1-hour video takes about 25 to 35 minutes to build.

## Styles

- **Paper plaid**: the cutout letters and the big hedgehog on a plaid background (the looks below).
- **Simple**: a plain colour, a small hedgehog inside a ring that empties as time passes, and the time counting down. Pick a layout (corner, center, side, bottom bar) and a colour (sage, rose, night, cream, lavender, butter, sky, clay). The look name is `simple-<layout>-<colour>`, e.g. `simple-center-sage`. More colours go in `studio/simple/palettes.json`.

- **Fireplace**: a brick fireplace with a fire on its logs, sparks, candles and steam, coloured to match the chosen colour (each colour in `studio/simple/palettes.json` has a `fire` set: bricks, mortar, hearth stone, flames). The small hedgehog ring and the countdown sit in the corner or along the bottom. Look name `fire-<corner|bottom>-<colour>`. The 3D scene is `studio/web/hearth3d.html`.
- **Cozy cabin**: looking in through a cabin window at night. The hedgehog studies at her desk, seen from the side, in a plaid shawl, with her lamp on; a big lamp glows, fairy lights twinkle, rain or snow falls outside, and the timer is a ring on the log wall. Look names `cabin-rain`, `cabin-snow`. Code in `studio/cabin.py`, scene in `studio/web/cozy3d.html` and `studio/web/rain.html`, colours in `studio/cabin/brown.json`.
- **Calm** (built on focus research): focus is a plain screen with one quiet line and only a small ring with the hedgehog in the corner, moving slowly and smoothly; each break starts with a 20-second eye rest (a far-away view: look into the distance and blink), then a breathing guide (in 4 s, out 6 s) beside the hedgehog on her sofa. Any colour; look name `calm-<colour>[_<c|d>_<both|eyes|breathe>]` (add `-night` for the lamp). Focus `c` = nothing extra, `d` = progress strip and "round 2 of 4" (one focus piece per round, so it takes longer). Breaks: `both` = eye rest then breathing, `eyes` = the whole break on a slowly drifting green aura, `breathe` = breathing only. The eye rest is a soft green aura that drifts (30 s seamless loop). Code in `studio/calm.py`.
- **Sound mix** (studio page → Sound): layers from `studio/assets/sound/` (room, library, cafe, rain, fireplace, brown noise), each with a level (low, soft, medium, full) and a movement (steady, comes and goes, fades into the background). Breaks can use only the calm sounds (no library or cafe), the same mix, or their own. All sounds were prepared by `studio/make_sounds.py`: cleaned, shuffled into 6-minute seamless loops, and set to the same loudness; the cafe voices are muffled so words can't be made out. See `studio/mixer.py`.
- **Sound** (older build option): `room` (ambience, bells, pops), `bells` (bells and pops only, for adding your own sounds such as fire crackling), `none` (silent).

## Looks

- `pastel-plaid`: my pastel plaid, lavender and pink papers
- `green-plaid`: the green tartan from the first videos

Each look is a folder in `studio/looks/` with `look.json` and `background.jpg`.

## Coming next

1. YouTube uploads on a schedule, once Google approves the API audit

The hedgehog, drawings and stickers are my original work. Built with help from Claude (AI).
