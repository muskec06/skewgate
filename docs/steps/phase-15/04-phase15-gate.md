# 04 — Phase 15 gate

**Goal:** The workflow additions are measured.

**To do**
- `scripts/gate_phase15.py` -> evals/phase15_gate.json: return-via check finds the seeded case and no false finding on the committed boards' triage; `triage init` + `--baseline` round trip on the HDI fixture; parallel T3 gives identical findings and its run time is recorded; gates 5 and 8-14 pass and are fresh (D-087).
- Phase report; archive phase 15; propose the next phase; remind the owner about Vivado `pkg_delays.csv`, publishing and D-079.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
