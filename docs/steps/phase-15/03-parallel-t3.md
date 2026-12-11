# 03 — T3 sections solved in parallel

**Goal:** T3 wall time drops on multi-core machines without changing findings or their order.

**To do**
- field_solve: own-solver sections (2D solve, stub) run in a ProcessPoolExecutor (stdlib); openEMS sections keep their subprocess, at most one at a time unless `t3.workers` says more; results gathered in the chosen order (deterministic output).
- `t3.workers` (default: CPU count, 1 disables) in the constraints schema; the time budget still applies.
- Run time recorded with scripts/runtimes.py (artix-dc-scm, DDR4 board); a test that 1 and 2 workers give identical findings.

**Done when:** tests pass; runtimes.json shows the T3 time; pushed.

**Out of scope:** GPU or distributed solving.
