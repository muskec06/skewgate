# 05 — Phase 0 gate

**Goal:** Prove the foundation and prepare phase 1.

**To do**
- `scripts/gate_phase0.py`: load every fixture, run the empty check runner, write the report; fail on any exception; record load time and peak memory for a generated 5,000-segment board in evals/phase0_gate.json.
- If `kicad-cli` is available: open one generated fixture with `kicad-cli pcb drc` to confirm KiCad accepts our written files (marker `kicad`).
- Phase report (docs/reports/, TEMPLATE.md).
- STATUS: move phase 0 table and old handoff notes to docs/history/phase-0.md; build the phase 1 table from docs/steps/phase-1/; write phase 2 step files from PROJECT.md section 6.
- Update "Current phase" in CLAUDE.md.

**Done when:** gate script passes; report committed; STATUS points to phase-1/01; pushed.

**Out of scope:** new features.
