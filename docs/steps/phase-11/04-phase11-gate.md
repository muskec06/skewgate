# 04 — Phase 11 gate

**Goal:** Solver reach is measured: each solvable kind solved on the DDR4 board, stub resonance checked, kicad.drc on the HDI fixture.

**To do**
- `scripts/gate_phase11.py` -> evals/phase11_gate.json: DDR4 board T3 solves at least one section of each kind with a solver, 0 false; stub resonance test case within 1 % of the hand value; kicad.drc ran on the HDI fixture; gates 5, 8, 9 and 10 still pass.
- Phase report; archive phase 11; propose the next phase; remind the owner about Vivado `pkg_delays.csv`.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
