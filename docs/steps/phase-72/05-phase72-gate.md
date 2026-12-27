# 05 — Phase 72 gate

**Goal:** TI's limits are applied as written; FPGA and STM32MP boards are judged as before.

**To do**
- `scripts/gate_phase72.py` -> evals/phase72_gate.json: gate 71's `limits` for the TI packs (each limit from both sides, delays worked out in the
  gate), boards as before against the code of 0.27.0, release 0.28.0, the earlier parts, triage OK, tests of the phase, times, gates 5 and 8-71 fresh.
- Phase report. Ask the owner: a third family (NXP needs an account), a pilot, or stop.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** a third family.
