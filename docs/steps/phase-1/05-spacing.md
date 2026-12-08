# 05 — Spacing

**Goal:** Fast screen for traces of different groups running too close in parallel.

**To do**
- Spatial index over segments per layer (grid buckets; no new dependency).
- Check `t1.parallel_spacing`: pairs of segments from different nets, same layer, parallel within 5 degrees, edge gap below `min_gap_mm` (or `k × trace width`) for longer than `min_run_mm`; one finding per net pair with total coupled length and the worst location.
- Constraints: per group `min_gap_mm` or `gap_factor`, `min_run_mm`; pairs inside one differential pair are exempt.
- Fixture `tight_parallel` gives one finding; `bus_matched` none.
- Run time on the generated 5,000-segment board recorded; must stay under 2 s.

**Done when:** tests green; check clean; pushed.

**Out of scope:** adjacent-layer coupling and crosstalk estimates (phase 3).
