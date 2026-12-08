# 03 — Crosstalk screen

**Goal:** Rough coupled-noise estimate for parallel runs, ranking the worst aggressor/victim pairs.

**To do**
- Reuse the parallel-run search of `t1.parallel_spacing` (same layer) and add adjacent layers (broadside) using stackup distances.
- Closed-form backward/forward crosstalk coefficient estimate for microstrip and stripline from gap, height and coupled length, each formula with a cited source; saturation length from rise time (constraints `rise_time_ps` per group, cited).
- Check `t2.crosstalk`: findings where the estimate exceeds the group's `max_crosstalk_pct`; message states it is a screen, not a simulation.
- Tests against hand-calculated values; `tight_parallel` ranks A/B first.

**Done when:** tests green; check clean; pushed.

**Out of scope:** field-solver coupling (phase 5), eye diagrams.
