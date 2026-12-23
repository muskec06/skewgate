# 03 — Crosstalk on branched nets

**Goal:** nets with stubs, loops or more than 8 pads still count all coupled pieces as if in one place (D-161).

**To do**
- Count on the trial boards how many victims fall under this and how much of their noise it adds.
- Give each piece its delay along the branch it lies on where the net is a tree; a loop keeps the bound.
- Sum per driver and receiver as for a plain route; the result never goes below the piece-wise solve of that path.

**Done when:** the counts before and after are in docs/triage/pack-sources.md; tests for a tee and a loop; pushed. If the
count is too small to matter, record that and stop there.

**Out of scope:** reflections at branches.
