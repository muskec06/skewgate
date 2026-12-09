# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-9/04-hdi-board](steps/phase-9/04-hdi-board.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-09-phase-8-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate accepted, D-062) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | active |

## Phase 9 — Accuracy

| Step | State | Commit |
| --- | --- | --- |
| [01-crosstalk-screen-calibration](steps/phase-9/01-crosstalk-screen-calibration.md) | done | 670b26f |
| [02-segment-impedance-targets](steps/phase-9/02-segment-impedance-targets.md) | done | 49d1870 |
| [03-broadside-coupling](steps/phase-9/03-broadside-coupling.md) | done | 414c0af |
| [04-hdi-board](steps/phase-9/04-hdi-board.md) | pending | |
| [05-phase9-gate](steps/phase-9/05-phase9-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-broadside-coupling — done (414c0af)
- What exists: CoupledLine.sep (sim/coupled.py), Coupling.agg_layer/offset (t2/crosstalk.py), select.coupled_line_from_board broadside branch, gate 5 part 3 also solves top broadside sections
- Next step will use: scripts/fetch_boards.sh, boards/README.md, skewgate/board/load.py via parsing (via_type), docs/triage/*.yaml format
- Run: uv run pytest -q tests/test_coupled.py && uv run python scripts/gate_phase5.py
- Decision: D-066
- Open/problem: DDR4 board has one broadside section (DQ43 vs 3V3_SYS: screen 0.47 % vs solved 0.05 %); outer-layer broadside not solved

### 02-segment-impedance-targets — done (49d1870)
- What exists: ImpedanceTarget.nets/.breakout/.specificity (schema.py), select.target_for + pad-edge distance, ddr4 pack L0/L1/L2 targets, docs/constraints.md
- Next step will use: sim/coupled.py `_grid`/`_solve` (two strips, one height today), select.coupled_line_from_board (dz > 0 returns None)
- Run: uv run python scripts/gate_phase5.py
- Decision: D-065
- Open/problem: differential targets still not solved (pair members are judged single-ended); DDR4 T3 now 3 true findings vs 50 ohm breakout
