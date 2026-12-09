# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-12/01-via-kind-from-span](steps/phase-12/01-via-kind-from-span.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-09-phase-11-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8, 9, 10, 11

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
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | active |

## Phase 12 — Hardening

| Step | State | Commit |
| --- | --- | --- |
| [01-via-kind-from-span](steps/phase-12/01-via-kind-from-span.md) | pending | |
| [02-screen-calibration-bands](steps/phase-12/02-screen-calibration-bands.md) | pending | |
| [03-tier-runtime-record](steps/phase-12/03-tier-runtime-record.md) | pending | |
| [04-phase12-gate](steps/phase-12/04-phase12-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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
