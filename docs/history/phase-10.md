# Phase 10 history

## Phase 10 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-differential-impedance-solve | done | fb59ca9 |
| 02-outer-broadside-solve | done | ca42b59 |
| 03-hdi-fixture-board | done | 94f8109 |
| 04-phase10-gate | done (gate PASS) | 681f84a |

### 02-outer-broadside-solve — done (ca42b59)
- What exists: sim/coupled.py `_grid` (sep without top: dielectric up to strip 2, air above), select.coupled_line_from_board outer branch (inner strip = strip 1, B.Cu mirrored), field_solve kind "broadside microstrip"
- Next step will use: tests/fixtures/builder.py BoardBuilder (via span=, planes=, write()), checks/t2/via_stub.via_stubs, docs/triage/*.yaml format, scripts/gate_phase5.py triage loop
- Run: uv run pytest -q tests/test_coupled.py
- Decision: D-070 (D-066 outer-layer part replaced)
- Open/problem: DDR4 board has no outer broadside pair (In1/In10 are GND planes); gate 5 unchanged (11 true / 0 false)

### 01-differential-impedance-solve — done (fb59ca9)
- What exists: sim/select.py (differential_candidates, cross_section, target_for(differential=)), t3/field_solve.py `_solve_differential`, coupled.ZDIFF_SOURCE, tests/test_diff_impedance.py
- Next step will use: sim/coupled.py `_grid` (sep requires top today), select.coupled_line_from_board broadside branch (returns None without `above`)
- Run: uv run pytest -q tests/test_diff_impedance.py && uv run python scripts/gate_phase5.py
- Decision: D-069
- Open/problem: on the DDR4 board the 55 pair sections rank below the 5-section T3 budget (gate 5 unchanged, 11 true / 0 false); worst: DQS17 In7.Cu 2.5 mm breakout run, Zdiff 70 vs 86 ohm
