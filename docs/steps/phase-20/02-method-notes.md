# 02 — How each value was measured

**Goal:** A reviewer sees for each finding which method produced the measured value (e.g. "2D solver, 4 GHz", "openEMS, settled cut", "Manhattan length incl. die length").

**To do**
- Finding gets an optional `method` string filled by each check (short, fixed vocabulary listed in docs/t3.md and docs/checks.md or the nearest existing page).
- summary and HTML show it; findings.json carries it; `skewgate diff` ignores it when matching.
- Tests: every check that emits findings sets a method from the vocabulary.

**Done when:** tests pass; docs list the vocabulary; pushed.

**Out of scope:** new checks; changing measured values.
