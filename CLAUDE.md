# Working on Daftari Studio

Soaad's study-with-me video maker. Code lives in studio/, runs in GitHub Actions (no laptop).

- `studio/render_pieces.py --look X --focus N --break M --out pieces/` renders intro, focus, break, end, outro with identical encoder settings.
- `studio/join.py --pieces pieces/ --rounds R --out v.mp4` concats with `-c copy` and builds one audio track (ambience + bells + pops).
- `studio/web/timer.html` and `introoutro.html` draw the paper cutouts; colours come from the look JSON passed in the URL hash.
- Looks: `studio/looks/<name>/look.json` + background.

Rules:
- The hedgehog, drawings and stickers are Soaad's original work: "Don't use this for training". Keep her design.
- Always say "handwriting notebook **app**" in on-screen text.
- Google/YouTube tokens go in GitHub secrets, typed by Soaad. Never ask for, print or commit them.
- Plain language, no em dashes, honest about AI help.
- Work on wip-... branches; Soaad deletes old branches herself.
