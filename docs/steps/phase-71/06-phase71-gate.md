# 06 — Phase 71 gate

**Goal:** ST's limits are applied as written, and FPGA boards are judged as before.

**To do**
- `scripts/gate_phase71.py` -> evals/phase71_gate.json: an STM32MP fixture of our own with seeded faults just inside and just outside each
  limit, limits in length against lengths worked out in the gate, FPGA boards unchanged, release 0.27.0, the earlier parts, triage OK, tests
  of the phase, times, gates 5 and 8-70 fresh.
- Phase report with an answer for the owner: what one family cost, and whether a second one is worth it. Ask: next family, pilot, or stop.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** a second family.
