# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-13/01-user-docs](steps/phase-13/01-user-docs.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-11-phase-12-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8, 9, 10, 11, 12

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
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | active |

## Phase 13 — Release readiness

| Step | State | Commit |
| --- | --- | --- |
| [01-user-docs](steps/phase-13/01-user-docs.md) | pending | |
| [02-version-and-wheel](steps/phase-13/02-version-and-wheel.md) | pending | |
| [03-ci-end-to-end](steps/phase-13/03-ci-end-to-end.md) | pending | |
| [04-phase13-gate](steps/phase-13/04-phase13-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase12-gate — done (a9e71a3)
- What exists: scripts/gate_phase12.py -> evals/phase12_gate.json (via kinds equal on 3 boards, table interior check 0.84, screen/solve 3.4-8.9x, artix T1 own 6.1 s, gates 5/8-11), tests/test_reader_equivalence.py via-kind check, report docs/reports/2026-12-11-phase-12-phase-end.md, docs/steps/phase-13/01-04
- Next step will use: docs/workflows.md, README.md, decisions D-057..D-079, skewgate/checks/t3/field_solve.py docstring, evals/runtimes.json
- Run: uv run python scripts/gate_phase12.py (after gates 5, 8-11 and scripts/runtimes.py)
- Decision: D-080 (phase 13 = Release readiness)
- Open/problem: Vivado pkg_delays.csv still missing (D-062); remote branch wip/12-02-screen-calibration-bands can be deleted by the owner

### 03-tier-runtime-record — done (1d0a308)
- What exists: scripts/runtimes.py -> evals/runtimes.json (per board: load, kicad.drc, T1/T2/T3 with and without kicad-cli, slowest checks)
- Next step will use: evals/runtimes.json reference_within_budget, evals/phase{5,8,9,10,11}_gate.json, out/ipc-cache exports for the via-kind comparison, crosstalk calibration --check
- Run: uv run python scripts/runtimes.py (about 9 min)
- Decision: D-079
- Open/problem: artix T1 6.1 s own + 15.2 s kicad-cli DRC; DDR4 T2 via_stub 25.7 s (slowest own T2 check); T3 artix 249 s field solve

### 02-screen-calibration-bands — done (25a42f0)
- What exists: scripts/calibrate_crosstalk.py (672-point grid in screen ratios, 4 processes, --check), skewgate/checks/t2/crosstalk_table.py (generated KB_TABLE), crosstalk.kb_bound / Coupling.outer, evals/crosstalk_calibration.json (table + rows)
- Next step will use: skewgate.pipeline.run_pipeline (report.checks with seconds?), scripts/gate_phase5.py tier timing, boards/* paths, kicad-cli presence
- Run: uv run python scripts/calibrate_crosstalk.py --check
- Decision: D-078
- Open/problem: DDR4 DQ screen/solve ratio 3.4x (was 3.1-3.5x): their cell stays at 0.39; wide traces gain 30-40 %; code went through wip/12-02-screen-calibration-bands (remote branch left, delete needs the owner)
