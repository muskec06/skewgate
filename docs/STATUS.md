# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-38/03-crosstalk-on-branched-nets](steps/phase-38/03-crosstalk-on-branched-nets.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-23-phase-37-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate PASS with the owner's pkg_delays.csv, D-096) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | done (gate PASS) |
| 14 | Coverage II | 4 | done (gate PASS) |
| 15 | Workflow | 4 | done (gate PASS) |
| 16 | Review speed | 4 | done (gate PASS) |
| 17 | Review in CI | 4 | done (gate PASS) |
| 18 | Speed II | 4 | done (gate PASS) |
| 19 | Repeatability | 4 | done (gate PASS) |
| 20 | Transparency | 4 | done (gate PASS) |
| 21 | Onboarding | 4 | done (gate PASS) |
| 22 | Onboarding II | 4 | done (gate PASS) |
| 23 | Second FPGA vendor | 4 | done (gate PASS) |
| 24 | ECP5 pins | 5 | done (gate PASS) |
| 25 | Two ranks | 4 | done (gate PASS) |
| 26 | Fly-by | 4 | done (gate PASS) |
| 27 | Fly-by II | 7 | done (gate PASS) |
| 28 | DIMM and naming | 4 | done (gate PASS) |
| 29 | Outer-layer delay | 4 | done (gate PASS) |
| 30 | Stackup tolerance | 4 | done (gate PASS) |
| 31 | Release 0.4.0 | 4 | done (gate PASS) |
| 32 | Crosstalk along the route | 4 | done (gate PASS) |
| 33 | Rules in KiCad | 5 | done (gate PASS) |
| 34 | Release 0.5.0 | 4 | done (gate PASS) |
| 35 | Field validation II | 4 | done (gate PASS) |
| 36 | One signal, Zynq pins | 4 | done (gate PASS) |
| 37 | Release 0.6.0 | 4 | done (gate PASS) |
| 38 | Solve instead of screen | 4 | active |

## Phase 38 — Solve instead of screen

| Step | State | Commit |
| --- | --- | --- |
| [01-own-outer-impedance](steps/phase-38/01-own-outer-impedance.md) | done | bad3d3f |
| [02-solved-crosstalk-in-tier-2](steps/phase-38/02-solved-crosstalk-in-tier-2.md) | done | 6a0cc21 |
| [03-crosstalk-on-branched-nets](steps/phase-38/03-crosstalk-on-branched-nets.md) | pending | |
| [04-phase38-gate](steps/phase-38/04-phase38-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit. Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 02-solved-crosstalk-in-tier-2 — done (6a0cc21)
- What exists: sim/noise.py (Piece, `add_up`, `solve_part`, `piece_line`, moved out of t2/crosstalk.py, sim/select.py and t3/field_solve.py); checks/t2/crosstalk.py `solved_sum`, `PartLines`; `strongest_window` with arrays; crosstalk_table.py now in sim/
- Next step will use: board/length.py `route_times`, `signal_times`; checks/t2/crosstalk.py `_Routes`; `Piece.arrival` None = route not known
- Run: uv run pytest -q tests/test_crosstalk_sum.py
- Decision: D-185
- Open/problem: sim/select.py `crosstalk_candidates` is only used by gates and tests now

### 01-own-outer-impedance — done (bad3d3f)
- What exists: sim/microstrip.py `line_z0`, `Section.outer`, field_solve `_solve_outer`; `t3.openems` brings openEMS back; doctor needs openEMS only then; gate 19 solves one openEMS line twice; comparison table in docs/t3.md
- Next step will use: checks/t3/field_solve.py `solve_part`, checks/t2/crosstalk.py `crosstalk`, `sum_parts`; sim/select.py `piece_line`
- Run: uv run pytest -q tests/test_microstrip.py tests/test_t3_select.py
- Decision: D-184
- Open/problem: evals/runtimes.json and its table in docs/t3.md still show openEMS times; renew them in 38/04

### 04-phase37-gate — done (c7e5225)
- What exists: scripts/gate_phase37.py -> evals/phase37_gate.json PASS; phase-38 step files; report docs/reports/2026-12-23-phase-37-phase-end.md
- Next step will use: sim/coupled.py `single_line`, checks/t3/field_solve.py `_solvable`, `_own_solver`, `_solve`; sim/openems.py; scripts/gate_phase5.py
- Run: python3 scripts/run_gates.py 37
- Decision: D-183 (phase 38)
- Open/problem: none
