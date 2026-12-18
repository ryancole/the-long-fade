# The Long Fade: notes for Claude

See `README.md` for the layout and conventions, and `planning/book-one-continuity.md` for style and hard rules.

## Tell Ryan what is waiting on him

Ryan does not run the dashboard (`tools/dashboard.py`), so he will not see its Review tab. Report pending items in chat instead.

At the start of a session, and again at the end of any turn that changes `bible/`, `planning/` or `manuscript/`, check for these and list what you find:

1. **Draft details awaiting review:** lines carrying a `**[draft detail]**` or `**[draft detail: why]**` marker in `bible/` or `planning/`. Search with `grep -rn "\*\*\[draft detail" bible planning`. Give the count and the file, and quote any that are marked as needing a decision.
2. **Open points in the draft:** the "Open Points in This Draft" list at the end of `planning/book-one-outline.md`.
3. **Known manuscript fixes:** anything you noticed while working that the manuscript still needs (a continuity slip, a chapter outside its length range, a contradiction with an approved fact) and did not fix in that turn.

If all three are empty, say so in one line. Keep the report short: counts first, then only the items that need a decision.

When you invent a detail that would become canon, add it to the right planning file with a `**[draft detail]**` marker, then include it in this report. To approve one, remove the marker; to reject one, delete the line, log it in `planning/review-log.md`, and fix the manuscript to match.
