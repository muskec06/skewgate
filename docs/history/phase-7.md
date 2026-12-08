# Phase 7 — handoff notes moved from STATUS

### 05-phase6-gate — partial (942debf)
- What exists: scripts/gate_phase6.py (equivalence, IPC reader, Altium golden, watch) → evals/phase6_gate.json; phase-7 step files
- Next step will use: skewgate/report (`summary`, `write_report`, Report model) for the HTML report
- Run: uv run python scripts/gate_phase6.py
- Decision: D-049 (phase 6 closed with its gate open: no kicad-cli here)
- Open/problem: FAIL here only on reader equivalence (not run); the other three parts pass
- Left: run the gate where kicad-cli (KiCad 8+) exists
