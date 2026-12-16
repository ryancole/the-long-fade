# The Long Fade

Working title for a military science fiction series.

Status: Book One fully drafted and revised (24 chapters and an epilogue), with draft EPUB and audiobook builds. The bible covers only the premise and the world's lore.

## Contents

- `bible/01-series-bible.md`: premise, deep history (the Mars–Earth–Mars cycle), cause of the collapse, tone, themes
- `bible/02-factions.md`: Mars Concordat, the Homeward, the Stayers
- `bible/03-world.md`: Earth and Mars in the present (physical conditions, the Stayers, Concord, the Homeward, the fragment)
- `bible/04-relic-black-box.md`: the relic (the Martian black box) and its stakes
- `bible/06-open-questions.md`: decisions still pending
- `planning/book-one.md`: Book One decisions (kept separate from world lore)
- `planning/book-one-outline.md`: Book One chapter outline
- `planning/book-one-continuity.md`: Book One continuity sheet (style, setting, cast, hard rules)
- `planning/book-one-new-facts.md`: book-specific facts set in the draft
- `planning/book-one-but-therefore-audit.md`: scene-link audit
- `manuscript/book-one/`: chapter drafts, one file per chapter (`ch01.md`, `ch02.md`, ...). Each starts with `# Chapter N: Title` and a `POV: Name` line.
- `tools/build_cover.py`: renders the cover art (`exports/cover-ebook.jpg`, `exports/cover-audiobook.jpg`) with headless Edge and ffmpeg; run it before the other builds
- `tools/build_epub.py`: builds the draft EPUB into `exports/` (with the cover, if present)
- `tools/build_audiobook.py`: builds a chaptered `.m4b` audiobook into `exports/` with Azure AI Speech (copy `.env.example` to `.env`, which git ignores, and fill in your key and region; needs ffmpeg). It embeds the cover by default; `--set-cover` swaps the cover into an existing `.m4b` without re-synthesizing)

## Conventions

- Files are Markdown.
- The bible records settled lore. Anything undecided goes in `06-open-questions.md`.
