# 02 — User documents against the current output

**Goal:** what the documents show is what 0.4.0 prints.

**To do**
- docs/review.md, docs/quickstart.md, docs/workflows.md: run every command shown on the committed boards and
  replace excerpts that changed (0.3.0 output: kicad.drc in tier 1, closed-form speeds, no DRAM table).
- README: scope, tiers and the outer-layer speed in one short paragraph; what a warning from the mask
  tolerance means for a reviewer.
- A test that keeps the shown commands and the version in step (extend tests/test_docs.py).

**Done when:** tests pass; pushed.

**Out of scope:** new features.
