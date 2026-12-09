# Phase 9 history

## Phase 9 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-crosstalk-screen-calibration | done | 670b26f |
| 02-segment-impedance-targets | done | 49d1870 |
| 03-broadside-coupling | done | 414c0af |
| 04-hdi-board | deferred (D-067) | fe191d4 |
| 05-phase9-gate | done (gate PASS) | fe191d4 |

### 05-phase9-gate — done (fe191d4)
- What exists: scripts/gate_phase9.py -> evals/phase9_gate.json (calibration, screen vs solve, gates 5/8, HDI deferred), report docs/reports/2026-12-09-phase-9-phase-end.md, docs/steps/phase-10/01-04
- Next step will use: sim/coupled.py CoupledResult.z_odd, sim/select.py Section/target_for, rules/ddr4.yaml differential targets, t3/field_solve.py
- Run: uv run python scripts/gate_phase9.py (after gate_phase5.py and gate_phase8.py)
- Decision: D-068 (phase 10 = Coverage)
- Open/problem: screen/solve ratio 3.1-8.9x (one constant over all w/h); Vivado pkg_delays.csv still missing (D-062)

### 04-hdi-board — deferred (fe191d4)
- What exists: nothing new; via_type blind/micro/buried already parsed (board/load.py, board/ipc2581.py) and tested
- Next step will use: phase-10/03 synthetic HDI fixture board instead
- Decision: D-067
- Open/problem: antmicro lpddr4/ddr5/lpddr5 testbeds (Apache-2.0) use through vias only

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


### 01-crosstalk-screen-calibration — done (670b26f)
- What exists: scripts/calibrate_crosstalk.py → evals/crosstalk_calibration.json (200 sections, max c 0.340), crosstalk.py KB_MAX 0.40 / Coupling.calibrated, numpy red-black SOR in sim/coupled.py (20x faster)
- Next step will use: skewgate/constraints/schema.py ImpedanceTarget, rules/ddr4.yaml impedance, sim/select.py `_target`
- Run: uv run pytest -q tests/test_crosstalk.py tests/test_coupled.py
- Decision: D-064
- Open/problem: screen still 2.7-3.5x above the solve on DDR4 DQ (one constant for all w/h, t/h); no board enables t2.crosstalk yet
