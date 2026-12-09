# 01 — T3 budget per section kind

**Goal:** Every section kind that has a solver gets solved on a real board: the T3 budget is no longer taken by one kind with high scores (on the DDR4 board the 55 differential sections rank below the 5-section budget, D-069).

**To do**
- sim/select.py or t3/field_solve.py: pick the best-scored section of each solvable kind first, then fill the rest of `max_sections` by score; deterministic order kept.
- The note lists how many sections of each kind were candidates and solved.
- Gate 5 board: triage the T3 findings that appear (differential pairs).

**Done when:** tests green; gate 5 PASS with 0 false; pushed.

**Out of scope:** new solvers; changing scores.
