# 01 — Finding what touches, faster

**Goal:** the question "which copper of a net touches" takes half the time on the largest boards, with the same answers.

**To do**
- Measure first: tier 1 and tier 2 of the nine boards by function. Known from gate 67: `touches`, `zones_overlap`, `inside` and `_ring_dist`
  in board/graph.py take most of it, with areas of copper against many small items.
- Ask cheap questions first (boxes, points against one ring at once); keep what several checks ask again.
- Compare old and new code in separate checkouts (the run prints which package it loaded): findings of the nine boards, and joined pads,
  shorts and stubs of the public files.

**Done when:** same results everywhere; times before and after in the handoff note; tests; pushed.

**Out of scope:** other checks; answers that differ; new dependencies.
