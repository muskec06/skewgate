# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-10/04-phase10-gate](steps/phase-10/04-phase10-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-09-phase-9-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8, 9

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
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | active |

## Phase 10 — Coverage

| Step | State | Commit |
| --- | --- | --- |
| [01-differential-impedance-solve](steps/phase-10/01-differential-impedance-solve.md) | done | fb59ca9 |
| [02-outer-broadside-solve](steps/phase-10/02-outer-broadside-solve.md) | done | ca42b59 |
| [03-hdi-fixture-board](steps/phase-10/03-hdi-fixture-board.md) | done | 94f8109 |
| [04-phase10-gate](steps/phase-10/04-phase10-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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
