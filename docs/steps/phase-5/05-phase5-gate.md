# 05 — Phase 5 gate

**Goal:** T3 runs within hours on the DDR4 board and agrees with T2 where both apply.

**To do**
- `scripts/gate_phase5.py`: openEMS microstrip validation within tolerance; T3 on the selected sections of the DDR4 board within the time budget; T2 crosstalk screen never below the solved value (it is an upper bound); writes evals/phase5_gate.json. Runs with `-m slow`.
- Phase report.
- STATUS: archive phase 5; build the phase 6 table; write phase 6 step files from PROJECT.md section 6.
- Update "Current phase" in CLAUDE.md.

**Done when:** gate passes; report committed; STATUS points to phase-6/01; pushed.

**Out of scope:** new checks.
