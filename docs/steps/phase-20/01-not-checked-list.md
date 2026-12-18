# 01 — "Not checked" list in the summary and the HTML report

**Goal:** A clean run says plainly what it did not look at, so nobody reads it as sign-off (PROJECT.md section 10).

**To do**
- Report gets a `not_checked` list built from the run alone: skipped checks with their reason, T3 candidates left out by the budget (count and kinds), groups without a limit for a check, nets in constraints that the board does not have.
- summary.txt prints it under one heading (at most 8 lines, then "N more in findings.json"); html.py shows it as a section.
- Tests on the bus fixture and the HDI fixture; goldens updated.

**Done when:** tests pass; goldens updated; pushed.

**Out of scope:** new checks; changing any limit.
