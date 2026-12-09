# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-11/03-kicad-loadable-fixtures](steps/phase-11/03-kicad-loadable-fixtures.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-09-phase-10-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8, 9, 10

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
| 11 | Solver reach | 4 | active |

## Phase 11 — Solver reach

| Step | State | Commit |
| --- | --- | --- |
| [01-t3-budget-per-kind](steps/phase-11/01-t3-budget-per-kind.md) | done | d2ec492 |
| [02-via-stub-resonance](steps/phase-11/02-via-stub-resonance.md) | done | 832c403 |
| [03-kicad-loadable-fixtures](steps/phase-11/03-kicad-loadable-fixtures.md) | pending | |
| [04-phase11-gate](steps/phase-11/04-phase11-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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

### 04-phase10-gate — done (681f84a)
- What exists: scripts/gate_phase10.py -> evals/phase10_gate.json (Cohn Zdiff 0.01 %, outer broadside plate 1.2 %, HDI fixture 4 true / 0 false, gates 5/8/9), report docs/reports/2026-12-09-phase-10-phase-end.md, docs/steps/phase-11/01-04
- Next step will use: sim/select.py select_sections (unique per kind and net, sorted by score), t3/field_solve.py `_solvable`, T3Budget.max_sections
- Run: uv run python scripts/gate_phase10.py (after gates 5, 8, 9)
- Decision: D-072 (phase 11 = Solver reach)
- Open/problem: Vivado pkg_delays.csv still missing (D-062); kicad.drc cannot load fixtures
