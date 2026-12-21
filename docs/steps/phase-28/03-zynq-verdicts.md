# 03 — Verdicts on zynq7035-som

**Goal:** the 14 undecided findings on zynq7035-som get true/false verdicts, or a recorded reason
why the measurement cannot decide them.

**To do**
- Compare our segment lengths with the designer's KiCad readings on the same nets (the -2.5 ps
  mean, 4.2 ps s.d. spread of D-140): find what makes the spread (arcs, pad-entry, via length,
  layer delay) with a short script; fix it in skewgate/board/ if it is ours, with a test.
- Re-screen; triage each finding with measured value, limit and what was looked at.

**Done when:** spread explained and recorded; findings triaged; pushed.

**Out of scope:** new checks; changes to the packs' limits.
