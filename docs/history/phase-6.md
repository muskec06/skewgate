# Phase 6 — handoff notes moved from STATUS

### 05-phase5-gate — partial (96038a2)
- What exists: scripts/gate_phase5.py (openEMS validation, T1-T3 on the DDR4 board, triage, crosstalk vs solved) → evals/phase5_gate.json
- Next step will use: phase-6/01: the board model in skewgate/board/model.py and the loader pattern of skewgate/board/load.py
- Run: uv run python scripts/gate_phase5.py  (needs bash scripts/fetch_boards.sh)
- Decision: D-046 (phase 5 closed with its gate open: no openEMS here)
- Open/problem: FAIL here: openEMS validation not run, t3.field_solve skipped; T3 solves no coupled pairs yet; source build of openEMS was not allowed in this session
- Left: run the gate where openEMS is installed; add coupled-pair solving for the crosstalk comparison

### 01-ipc2581-reader — done (158e862)
- What exists: skewgate/board/ipc2581.py (`load_ipc2581`, `is_ipc2581`, `Ipc2581Error`), `load_board` dispatch by content, `Board.layer_aliases`, tests/data/four_layer.xml
- Next step will use: `load_board(<export>.xml)`; tests/test_ipc2581.py `_pads` comparison pattern
- Run: uv run pytest -q tests/test_ipc2581.py
- Decision: D-047 (y negated, copper renamed by stack order, aliases kept)
- Open/problem: format limits: no die length, pin function or net classes; zones are the exported contours; not yet tried on a real KiCad/Altium export
