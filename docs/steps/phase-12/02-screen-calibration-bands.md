# 02 — Crosstalk screen calibration per w/h band

**Goal:** The calibrated T2 crosstalk screen (D-064) stays an upper bound of the 2D solve but over-reports less: one KB_MAX per w/h band instead of one constant (today 3-9x above the solve on the DDR4 board).

**To do**
- scripts/calibrate_crosstalk.py: max of Kb (1 + (S/H)^2) per w/h band (for example 0.5-1, 1-2, 2-3) from the same 200 sections (or more), + 15 % margin; evals/crosstalk_calibration.json keeps the bands.
- t2/crosstalk.py: band lookup; outside the calibrated range the D-032 bound stays.
- Gate 5 part 3 and gate 9 part 2 still show screen >= solved; record the new ratios.

**Done when:** tests green; screen >= solve on every solved section; pushed.

**Out of scope:** new solver features.
