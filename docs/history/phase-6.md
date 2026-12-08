# Phase 6 — handoff notes moved from STATUS

### 05-phase5-gate — partial (96038a2)
- What exists: scripts/gate_phase5.py (openEMS validation, T1-T3 on the DDR4 board, triage, crosstalk vs solved) → evals/phase5_gate.json
- Next step will use: phase-6/01: the board model in skewgate/board/model.py and the loader pattern of skewgate/board/load.py
- Run: uv run python scripts/gate_phase5.py  (needs bash scripts/fetch_boards.sh)
- Decision: D-046 (phase 5 closed with its gate open: no openEMS here)
- Open/problem: FAIL here: openEMS validation not run, t3.field_solve skipped; T3 solves no coupled pairs yet; source build of openEMS was not allowed in this session
- Left: run the gate where openEMS is installed; add coupled-pair solving for the crosstalk comparison
