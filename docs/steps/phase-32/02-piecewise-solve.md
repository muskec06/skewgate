# 02 — The same model in the tier-3 crosstalk solve

**Goal:** tiers 2 and 3 rest on the same pieces, so a screened net and a solved net can be compared.

**To do**
- sim/select.py and checks/t3/field_solve.py: solve Kb per distinct piece cross-section of the deciding window.
- Repeat the trial of docs/triage/pack-sources.md (50 ps, 5 %) on the four real boards: nets over the limit in
  the screen and in the solve, before and after; include zynq7035-som, whose solve did not finish in phase 31.
- Decide from the numbers whether a committed board can carry the screen; record it (D-158 or its successor).

**Done when:** screen >= solve on every compared net; trial table updated; pushed.

**Out of scope:** far-end crosstalk; IBIS edges.
