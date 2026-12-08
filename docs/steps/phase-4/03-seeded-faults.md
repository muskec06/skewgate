# 03 — Seeded-fault evaluation

**Goal:** Measure detection: known faults injected into the reference board are found.

**To do**
- `skewgate/eval/seed.py`: copy the board model / file and inject faults with known ground truth: lengthen one DQ net, cut a track (open), move a track over a plane gap, squeeze two traces together, add a via stub, swap two FPGA pins in the XDC.
- `skewgate eval <board> --constraints c.yaml --seeds N`: for each seeded variant, run the tiers and record hit/miss and extra findings; write evals/seeded_<board>.json.
- Report detection rate per fault type and any extra findings caused by the seeding.

**Done when:** evaluation runs; results committed; tests green; pushed.

**Out of scope:** new checks (record misses as rule gaps).
