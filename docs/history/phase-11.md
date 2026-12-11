# Phase 11 history

## Phase 11 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-t3-budget-per-kind | done | d2ec492 |
| 02-via-stub-resonance | done | 832c403 |
| 03-kicad-loadable-fixtures | done | dd3539e |
| 04-phase11-gate | done (gate PASS) | 0ee2a50 |

### 04-phase11-gate — done (0ee2a50)
- What exists: scripts/gate_phase11.py -> evals/phase11_gate.json (DDR4 budget takes diff_impedance, impedance, via_stub; stub hand value 0 %; kicad.drc ok on HDI fixture; gates 5/8/9/10), report docs/reports/2026-12-09-phase-11-phase-end.md, docs/steps/phase-12/01-04
- Next step will use: skewgate/board/load.py `_via` (line ~226), skewgate/board/ipc2581.py via kind (line ~491), tests/test_hdi_fixture.py test_via_kinds, the reader equivalence test of phase 6
- Run: uv run python scripts/gate_phase11.py (after gates 5, 8, 9, 10)
- Decision: D-076 (phase 12 = Hardening)
- Open/problem: Vivado pkg_delays.csv still missing (D-062)

### 03-kicad-loadable-fixtures — done (dd3539e)
- What exists: BoardBuilder (buried written as blind, `edge`, zone `priority`), boards/hdi-fixture/hdi-fixture.kicad_pro (HDI rules), tests/test_hdi_fixture.py test_kicad_drc_loads_fixture (kicad marker), triage notes for 4 kicad.* artefacts
- Next step will use: scripts/gate_phase10.py pattern, run_pipeline(..., 1, ...) report.checks (rule_id, status), evals/phase{5,8,9,10}_gate.json
- Run: uv run pytest -q -m kicad tests/test_hdi_fixture.py
- Decision: D-075
- Open/problem: KiCad reader reads a "blind" via with two inner ends as blind, IPC-2581 reader says buried; kicad-cli 9 has no zone refill, so GND micro vias show as dangling

### 02-via-stub-resonance — done (832c403)
- What exists: sim/stub.py (stub_resonance_hz, STUB_MARGIN 2, STUB_SOURCE), Section.stub/.eps_r, StackupDelays.dielectric_between, field_solve `_solve_stub`, tests/test_stub_resonance.py
- Next step will use: tests/fixtures/builder.py BoardBuilder.text() (VERSION 20241229), kicad-cli pcb drc, skewgate/board/kicad_drc.py, scripts/make_hdi_fixture.py --check
- Run: uv run pytest -q tests/test_stub_resonance.py
- Decision: D-074
- Open/problem: no stub finding on any board (DDR4 CKE0/ODT0 25.6 GHz, HDI DQ7 53.5 GHz vs 10 GHz); gate 5 PASS 11 true / 0 false (stub slot replaces one impedance slot)

### 01-t3-budget-per-kind — done (d2ec492)
- What exists: t3/field_solve.py `choose(sections, n, solvable)`, per-kind note "(diff_impedance 1/20, impedance 4/144); no solver here: via_stub (2)", tests/test_t3_select.py test_budget_per_kind
- Next step will use: t3/field_solve.py `_solvable` + dispatch, sim/select.py via_stub_candidates (Section.detail "stub X mm"), board/delay.StackupDelays (via_length, dielectric_sides), T3Budget.f_max_ghz
- Run: uv run python scripts/gate_phase5.py
- Decision: D-073
- Open/problem: DDR4 T3 now 4 impedance + 1 pair finding (DQS17 pair 70 vs 86 ohm breakout, true); gate 5 PASS 13 true / 0 false
