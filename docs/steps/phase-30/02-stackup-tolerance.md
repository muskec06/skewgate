# 02 — Findings that hang on the mask tolerance

**Goal:** the report says when a delay finding, or a pass, depends on where the mask is in its tolerance.

**To do**
- Range for mask thickness and eps_r in the same constraints key (min, max, source).
- t1.skew, t1.pair_skew, t1.clock_lag: evaluate at the corners as well; a finding present at every corner is
  reported as today, one that flips says so with its value range; nets that only fail at a corner are
  counted in the note, not reported as errors. Decide the severity of a flipping finding (D-).
- zynq7035-som with 0.0127 to 0.0254 mm at eps_r 3.5: 10 steady and 26 flipping expected (D-152).
- Measure the added T1 time: each corner solves its own sections; budget 10 s on the reference board.

**Done when:** tests pass; no range given: output unchanged; T1 budget met; pushed.

**Out of scope:** tolerances of dielectric height, trace width and eps_r of the laminate.
