# 03 — Copper without a net

**Goal:** t1.short names two nets that a piece of copper without a net joins.

**To do**
- On 102 public boards KiCad names 49 pairs with copper of no net (blind-runs.md, phase-65/02): solder jumpers and drawings. One net on such
  copper is harmless; two nets on the same connected piece are joined.
- Read tracks, areas and pads without a net into the search, join them among themselves, and give one finding per piece and pair of nets.
  A solder jumper that the footprint draws closed is meant: a warning, not an error.

**Done when:** tests; every new finding on the public boards looked at, table in docs/triage/blind-runs.md; pushed.

**Out of scope:** clearances.
