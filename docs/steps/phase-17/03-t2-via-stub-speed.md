# 03 — Faster t2.via_stub on large boards

**Goal:** The slowest T2 check on the DDR4 tester (t2.via_stub 26.1 s in evals/runtimes.json) runs at least 2x faster with the same findings.

**To do**
- Profile t2.via_stub on boards/data-center-dram-tester (cProfile summary to /tmp, top 10 lines only).
- Fix the hot path (spatial index or caching per via, no change to results); findings byte-identical before/after on all four boards.
- Rerun scripts/runtimes.py.

**Done when:** DDR4 tester t2.via_stub at most half of today's time; identical findings; pushed.

**Out of scope:** other checks; changing the via-stub limit or model.
