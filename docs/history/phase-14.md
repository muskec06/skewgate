# Phase 14 history

## Phase 14 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-inner-impedance-solve | done | 4c16ccc |
| 02-multi-aggressor-crosstalk | done | 6d0374f |
| 03-baseline-option | done | d7fc173 |
| 04-phase14-gate | done (gate PASS) | 9962b2d |

## Handoff notes

### 01-inner-impedance-solve — done (4c16ccc)
- What exists: skewgate/sim/coupled.py (single_line, ISOLATED_GAP, Z0_STRIPLINE_SOURCE), select.py (_stripline; inner impedance sections carry `coupled`, no `microstrip`), field_solve.py (_solve_stripline), tests/test_stripline_impedance.py (Cohn 1954 within 0.03 %)
- Next step will use: skewgate/checks/t2/crosstalk.py (Coupling, crosstalk_pairs, estimate_pct), select.crosstalk_candidates, field_solve._solve_crosstalk
- Run: uv run pytest -q tests/test_stripline_impedance.py
- Decision: D-084
- Open/problem: DDR4 T3 now solves A0/A1 on In9.Cu (48.3 vs 36 ohm, triaged true); the budget's impedance slots go to inner sections before the openEMS breakout ones (D-073 score order); gate 5 PASS 11 true / 0 false
