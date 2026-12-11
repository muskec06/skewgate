# 01 — kicad-cli DRC alongside skewgate's own checks

**Goal:** T1 wall time on the reference board drops toward max(own checks, kicad-cli DRC) instead of their sum (today 5.4 s + 8.8 s = 14.2 s), whatever the owner decides on D-079.

**To do**
- skewgate/checks/registry.py `run_checks`: start the kicad.drc subprocess first in a background thread (it is an external process, the GIL is free while it runs), run the own checks, then join; findings and CheckRun entries keep today's order (deterministic output).
- Record per run the wall time next to the per-check seconds (Report field or CheckRun note) so scripts/runtimes.py can report `t1_wall`.
- Tests: identical findings/order with and without the thread (kicad-cli faked); runtimes.json gets `t1_wall` for every board.

**Done when:** tests pass; reference board `t1_wall` recorded; pushed.

**Out of scope:** moving KiCad DRC to another tier (owner decision, D-079).
