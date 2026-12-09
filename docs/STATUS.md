# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-9/01-crosstalk-screen-calibration](steps/phase-9/01-crosstalk-screen-calibration.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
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
| [01-crosstalk-screen-calibration](steps/phase-9/01-crosstalk-screen-calibration.md) | pending | |
| [02-segment-impedance-targets](steps/phase-9/02-segment-impedance-targets.md) | pending | |
| [03-broadside-coupling](steps/phase-9/03-broadside-coupling.md) | pending | |
| [04-hdi-board](steps/phase-9/04-hdi-board.md) | pending | |
| [05-phase9-gate](steps/phase-9/05-phase9-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 05-phase8-gate — done (f0b7831)
- What exists: scripts/gate_phase8.py (gate 4 acceptance rule) → evals/phase8_gate.json PASS; all 21 limits verified/accepted; phase 9 step files; report docs/reports/2026-12-09-phase-8-phase-end.md
- Next step will use: skewgate/sim/coupled.py `solve_extrapolated`, skewgate/checks/t2/crosstalk.py `Coupling.estimate_pct`, scripts/gate_phase5.py part 3
- Run: uv run python scripts/gate_phase8.py
- Decision: D-062 (owner-delegated acceptance), D-063 (phase 9 = Accuracy)
- Open/problem: 33 package-delay rows undecided on artix-dc-scm

### 01-pack-source-check — done (b06ec1e)
- What exists: docs/triage/pack-sources.md, rules/{ddr3,ddr4,artix7}.yaml verified/corrected from vendor PDFs
- Decision: D-061

### 03b-coupled-line-solver — done (b3031f2)
- What exists: skewgate/sim/coupled.py (CoupledLine, solve_extrapolated → kb), select.coupled_line_from_board, t3.field_solve crosstalk findings
- Decision: D-060
