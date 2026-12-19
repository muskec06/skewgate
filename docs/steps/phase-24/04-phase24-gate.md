# 04 — Phase 24 gate

**Goal:** ECP5 pin screening is measured.

**To do**
- `scripts/gate_phase24.py` -> evals/phase24_gate.json: ecp5 pack validates with sourced VCCIO values; LPF reader parses the fixture with no unknown lines; the pinout bank map reads the fixture; init on butterstick writes `family: ecp5`; t2.fpga_pins runs (or skips with the named reason) on butterstick; gates 5 and 8-23 pass and are fresh.
- Phase report; archive phase 24; propose the next phase.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
