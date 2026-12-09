# Phase 10 history

## Phase 10 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-differential-impedance-solve | done | fb59ca9 |
| 02-outer-broadside-solve | done | ca42b59 |
| 03-hdi-fixture-board | done | 94f8109 |
| 04-phase10-gate | done (gate PASS) | 681f84a |

### 04-phase10-gate — done (681f84a)
- What exists: scripts/gate_phase10.py -> evals/phase10_gate.json (Cohn Zdiff 0.01 %, outer broadside plate 1.2 %, HDI fixture 4 true / 0 false, gates 5/8/9), report docs/reports/2026-12-09-phase-10-phase-end.md, docs/steps/phase-11/01-04
- Next step will use: sim/select.py select_sections (unique per kind and net, sorted by score), t3/field_solve.py `_solvable`, T3Budget.max_sections
- Run: uv run python scripts/gate_phase10.py (after gates 5, 8, 9)
- Decision: D-072 (phase 11 = Solver reach)
- Open/problem: Vivado pkg_delays.csv still missing (D-062); kicad.drc cannot load fixtures

### 03-hdi-fixture-board — done (94f8109)
- What exists: scripts/make_hdi_fixture.py (build(), --check) -> boards/hdi-fixture/{hdi-fixture.kicad_pcb, constraints.yaml}, docs/triage/hdi-fixture.{md,yaml}, BoardBuilder.via(kind=), tests/test_hdi_fixture.py
- Next step will use: run_pipeline(BOARD, 3, CONSTRAINTS) + triage loop as in scripts/gate_phase8.py third_board(); evals/phase{5,8,9}_gate.json
- Run: uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 --constraints boards/hdi-fixture/constraints.yaml
- Decision: D-071
- Open/problem: kicad-cli 9 cannot load BoardBuilder output ("Failed to load board"), so kicad.drc does not run on the fixture; via_stub sections still have no T3 solver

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
