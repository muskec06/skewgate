# 04 — Phase 33 gate

**Goal:** KiCad's own DRC and skewgate agree on the limits both hold.

**To do**
- `scripts/gate_phase33.py` -> evals/phase33_gate.json: on the public boards every net KiCad flags for a skew rule is
  flagged by t1 too, or the difference is explained by the recorded method; T1 under 10 s and T2 under 5 min on
  the reference board; no untriaged finding; gates 5 and 8-32 fresh.
- Phase report; archive phase 33; propose the next phase.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
