# 01 — kicad-cli DRC alongside skewgate's own checks

**Goal:** T1 wall time on the reference board drops toward max(own checks, kicad-cli DRC) instead of their sum (today 5.4 s + 8.8 s = 14.2 s), so the T1 budget can count the wall time including DRC (D-094).

**To do**
- skewgate/checks/registry.py `run_checks`: start the kicad.drc subprocess first in a background thread (it is an external process, the GIL is free while it runs), run the own checks, then join; findings and CheckRun entries keep today's order (deterministic output).
- Record per run the wall time next to the per-check seconds (Report field or CheckRun note) so scripts/runtimes.py can report `t1_wall`.
- Tests: identical findings/order with and without the thread (kicad-cli faked); runtimes.json gets `t1_wall` for every board.

- If the reference board's `t1_wall` stays above 10 s, move kicad.drc to tier 2 in this step (D-094).

**Done when:** tests pass; reference board `t1_wall` recorded and under 10 s (or kicad.drc in T2); pushed.

**Out of scope:** speeding up kicad-cli itself.
