# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-50/03b-release-0-11](steps/phase-50/03b-release-0-11.md)
**Report counter:** 3/5 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-24-phase-49-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49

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
| 38 | Solve instead of screen | 4 | done (gate PASS) |
| 39 | Every section solved | 4 | done (gate PASS) |
| 40 | Solved on every change | 4 | done (gate PASS) |
| 41 | Tolerance and ranking | 4 | done (gate PASS) |
| 42 | What would meet the limit | 4 | done (gate PASS) |
| 43 | Planes as filled | 4 | done (gate PASS) |
| 44 | Release 0.9.0 | 4 | done (gate PASS) |
| 45 | Sound input | 4 | done (gate PASS) |
| 46 | Planes to act on | 4 | done (gate PASS) |
| 47 | UltraScale+ | 7 | done (gate PASS) |
| 48 | Release 0.10.0 | 4 | done (gate PASS) |
| 49 | Blind runs | 9 | done (gate PASS) |
| 50 | Third round, release 0.11.0 | 5 | active |

## Phase 50 — Third round, release 0.11.0

| Step | State | Commit |
| --- | --- | --- |
| [01-resistor-arrays](steps/phase-50/01-resistor-arrays.md) | done | 9e8a2a9 |
| [02-third-round](steps/phase-50/02-third-round.md) | done | fe16869 |
| [03a-third-round-fixes](steps/phase-50/03a-third-round-fixes.md) | done | 6bea04a |
| [03b-release-0-11](steps/phase-50/03b-release-0-11.md) | pending | |
| [04-phase50-gate](steps/phase-50/04-phase50-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk judges no committed board (D-158, D-161): no cited DDR noise limit; with a rise time alone it lists the largest noise (D-197). Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03a-third-round-fixes — done (6bea04a)
- What exists: constraints/pairs.py (`_low_forms`, `complement(net, names)`), balls.py `aliases` (second prefix), init.py `_controller`, packs.py `own_base`; board/model.py SERIES_OHM 51, split terminations; tests/test_third_round.py
- Next step will use: CHANGELOG "Unreleased", tests/data/findings-0.9.0.json as the model for 0.10.0
- Run: uv run pytest -q tests/test_third_round.py
- Decision: D-230
- Open/problem: none; the boards here keep init text and findings

### 02-third-round — done (fe16869)
- What exists: docs/triage/blind-runs.md "Third round": 23 boards, problems 11 to 16; DDR3 data 448 of 448, strobes 54 of 56, commands 503 of 518
- Next step will use: problems 11-16; constraints/pairs.py, balls.py `aliases`, init.py `_controller`, `_tied_buses`, rules/ddr4.yaml, model.py SERIES_OHM
- Run: none (boards stay outside the repo)
- Decision: none
- Open/problem: no ball table for DDR4; one DDR4 x16 board read by names

### 01-resistor-arrays — done (9e8a2a9)
- What exists: board/model.py `_elements` (resistors of an array), `Zone.teardrop`; balls.py `_at_dram`; init writes lane groups on the nets at the DRAM
- Next step will use: `skewgate constraints init`, tier 2; boards not run before (search: `gh api -X GET search/code`)
- Run: uv run pytest -q tests/test_resistor_arrays.py
- Decision: D-229
- Open/problem: none
