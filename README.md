# Daftari Studio

My study-with-me video maker for the Daftari Notes YouTube channel. It runs on GitHub's computers, so my laptop can be off.

## What it does

A **look** is a background plus the colours that match it (timer papers, ink, dots). From a look the studio makes **pieces**:

| piece | length | what's in it |
|---|---|---|
| intro | 6.5 s | "study with me" paper cutouts |
| focus | N min | the hedgehog studying + a paper timer counting down, a star stepping each second |
| break | M min | the same with "break time" and a hopping tea mug |
| end | 5 s | "that's the hour, you did it!" |
| outro | 22 s | "thanks for studying with me" + the app message |

Then it joins them: intro, (focus, break) x rounds, end, outro. The sound is made fresh for the whole video: quiet room ambience, a 2-note bell when focus starts, a 3-note bell when a break starts and at the end, soft pops for the paper pieces.

## How to make a video

1. Open the repo on GitHub, go to **Actions**, pick **Build a study-with-me video**.
2. Press **Run workflow**, choose the look, minutes and rounds, and run it.
3. When it finishes, the video is in the **Daftari Studio** folder in Google Drive. (Before the Drive key is added, it is at the bottom of the run's page under **Artifacts**, kept 7 days.)

Rough times: a 1-hour video takes about 25 to 35 minutes to build.

## Looks

- `pastel-plaid`: my pastel plaid, lavender and pink papers
- `green-plaid`: the green tartan from the first videos

Each look is a folder in `studio/looks/` with `look.json` and `background.jpg`.

## Coming next

1. Save finished videos to Google Drive
2. An interface page (pick a look, minutes, rounds, press Build)
3. "New look": upload a background, it matches the colours and makes the pieces
4. YouTube uploads on a schedule, once Google approves the API audit

The hedgehog, drawings and stickers are my original work. Built with help from Claude (AI).
