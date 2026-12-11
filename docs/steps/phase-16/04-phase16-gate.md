# 04 — Phase 16 gate

**Goal:** The review-speed additions are measured.

**To do**
- `scripts/gate_phase16.py` -> evals/phase16_gate.json: reference board T1 wall time (with kicad-cli DRC) under 10 s (D-094); same findings with concurrent DRC; `diff` on the HDI fixture before/after one seeded fault; HTML with verdicts round trip; gates 5 and 8-15 pass and are fresh (scripts/run_gates.py).
- Phase report; archive phase 16; propose the next phase; list the open data item (Vivado `pkg_delays.csv`, D-095) in the report risks.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
