# 03 — Triage files that match the run

**Goal:** a triage file says which of its rows the run no longer reports. The DDR4 tester's file holds 39 such rows since
the verified limit went from 5 to 10 ps, so `compare_triage` reads FAIL there although nothing is wrong.

**To do**
- A way to retire such rows (moved, never silently dropped) with a reason; `--baseline` still fails on a true row that
  goes missing without one.
- Rows whose subject only got a new name (as in D-188) are offered as a match, not guessed into a verdict.
- Bring the seven committed files up to date; docs/review.md.

**Done when:** every committed board's run compares OK with its triage file; tests; pushed.

**Out of scope:** new verdicts.
