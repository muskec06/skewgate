# 01 — Crosstalk screen calibration

**Goal:** The T2 crosstalk screen stays an upper bound but is less than 4x above the 2D solve on the reference boards.

**To do**
- Solve a grid of same-layer cross-sections (w, gap, h, eps_r, microstrip and stripline) with `skewgate.sim.coupled.solve_extrapolated`; fit a bound K(D/H, stripline?) with a margin so screen >= solve on every grid point.
- Keep the fit table in data (rules or a module constant with its source = the solve grid, D-060), not hard-coded magic numbers.
- Re-run gate 5 part 3 and the three boards' triage; record how many t2.crosstalk findings change.

**Done when:** screen >= solve on the grid and on gate 5 part 3; triage updated; pushed.

**Out of scope:** broadside coupling (03); T3 changes.
