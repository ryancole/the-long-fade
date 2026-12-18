# The Long Fade

Working title for a military science fiction series.

Status: Book One is being rewritten from scratch to match the revised bible: a man-made collapse, and the black box as the coalition's own stolen record. The first draft (24 chapters and an epilogue) was built on the dropped Mars-origin lore; it was deleted in December 2026 and remains in git history. The bible covers only the premise and the world's lore.

## Contents

- `bible/01-series-bible.md`: premise, cause of the collapse (the microbe release), the founding lie, tone, themes
- `bible/02-factions.md`: Mars Concordat, the Homeward, the Stayers
- `bible/03-world.md`: Earth and Mars in the present (physical conditions, the Stayers, Concord, the Homeward)
- `bible/04-relic-black-box.md`: the relic (the black box: proof of the microbe release) and its stakes
- `bible/06-open-questions.md`: decisions still pending
- `planning/book-one.md`: Book One decisions (kept separate from world lore)
- `planning/book-one-outline.md`: Book One chapter outline
- `planning/book-one-continuity.md`: Book One continuity sheet (style, setting, cast, hard rules)
- `planning/book-one-new-facts.md`: book-specific facts set in the draft
- `planning/book-one-but-therefore-audit.md`: scene-link audit
- `planning/book-one-cast.md`: Book One characters, one section each (side, role, fate, search words)
- `planning/book-one-places.md`: Book One places, with map coordinates for the Earth ones
- `planning/prequel.md`: idea for a prequel about the coalition, the ignored warnings, and how the black box came to be
- `planning/game-rts.md`: design notes for adapting Book One as a hero-led RTS campaign
- `planning/review-log.md`: decisions made in the dashboard (created on first use)
- `manuscript/book-one/`: chapter drafts (empty until the rewrite starts), one file per chapter (`ch01.md`, `ch02.md`, ...). Each starts with `# Chapter N: Title` and a `POV: Name` line.
- `tools/dashboard.py`: a local story dashboard (overview, review queue, story structure and arcs, who-appears-where, map of places, lore and open questions). Run `python tools/dashboard.py`; it opens http://127.0.0.1:8765/. Standard library only.
- `tools/build_cover.py`: renders the cover art (`exports/cover-ebook.jpg`, `exports/cover-audiobook.jpg`) with headless Edge and ffmpeg; run it before the other builds
- `tools/build_epub.py`: builds the draft EPUB into `exports/` (with the cover, if present)
- `tools/build_audiobook.py`: builds a chaptered `.m4b` audiobook into `exports/` with Azure AI Speech (copy `.env.example` to `.env`, which git ignores, and fill in your key and region; needs ffmpeg). It embeds the cover by default; `--set-cover` swaps the cover into an existing `.m4b` without re-synthesizing)

## Conventions

- Files are Markdown.
- The bible records settled lore. Anything undecided goes in `06-open-questions.md`.
- Anything not yet approved carries a `**[draft detail]**` marker (optionally `**[draft detail: why]**`) on its line in `bible/` or `planning/`. The dashboard's Review tab lists these: approving removes the marker; rejecting removes the line and logs it in `planning/review-log.md` so the manuscript can be checked.
