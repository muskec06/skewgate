# 04 — Phase 28 gate

**Goal:** DIMM and naming work holds on the committed boards.

**To do**
- `scripts/gate_phase28.py` -> evals/phase28_gate.json: a `_T`/`_C` board gets pair skew and
  clock lag; data-center-dram-tester is judged with the cited DIMM window and every finding is
  triaged; zynq7035-som has no finding without a reason; gates 5 and 8-27 pass and are fresh.
- Phase report; archive phase 28; propose the next phase.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
