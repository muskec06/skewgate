# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-57/04-phase57-gate](steps/phase-57/04-phase57-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-25-phase-56-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56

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
| 50 | Third round, release 0.11.0 | 5 | done (gate PASS) |
| 51 | DDR4 and x8 by the balls | 4 | done (gate PASS) |
| 52 | LPDDR4 | 4 | done (gate PASS) |
| 53 | PolarFire and an LPDDR4 board | 4 | done (gate PASS) |
| 54 | PolarFire DDR and 0.12.0 | 4 | done (gate PASS) |
| 55 | Other FPGA makers | 4 | done (gate PASS) |
| 56 | What the report says first | 4 | done (gate PASS) |
| 57 | Measured without a limit | 4 | active |

## Phase 57 — Measured without a limit

| Step | State | Commit |
| --- | --- | --- |
| [01-stubs-without-limit](steps/phase-57/01-stubs-without-limit.md) | done | d972844 |
| [02-init-to-do](steps/phase-57/02-init-to-do.md) | done | a3938a2 |
| [03-second-look](steps/phase-57/03-second-look.md) | done | 8d0c543 |
| [04-phase57-gate](steps/phase-57/04-phase57-gate.md) | pending | |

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

### 03-second-look — done (8d0c543)
- What exists: board/load.py `_plies` (addsublayer), delay.py `_weighted` (unknown if one sheet is), via_stub.py `unmeasured`, `NO_THICKNESS`
- Next step will use: docs/triage/blind-runs.md problems 27-29; scripts/gate_phase56.py as the model of the gate
- Run: uv run pytest -q tests/test_board_load.py tests/test_via_stub.py
- Decision: D-253 (sheets of a dielectric; no thickness is no result)
- Checked: longest stub of 2701 nets on 46 public boards equal to an own count; findings of the nine boards here unchanged
- Open/problem: findings change on boards with dielectrics of several sheets: needs a release note (0.14.0)

### 02-init-to-do — done (a3938a2)
- What exists: constraints/init.py `ToFill(str)`, `InitResult.lines(more)`; the CLI prints `fill:` lines before `check:` lines
- Next step will use: `longest_stubs` (via_stub.py) and `farthest` (return_via.py); docs/triage/blind-runs.md for the numbers
- Run: uv run pytest -q tests/test_constraints_init.py
- Decision: D-252 (two kinds of notes, not the three planned)
- Checked: 105 public boards: written files the same, every line kept (docs/triage/blind-runs.md)

### 01-stubs-without-limit — done (d972844)
- What exists: `SkipCheck(reason, note)`; via_stub.py `longest_stubs`, `stub_span`; return_via.py `farthest`, `_changes`; `LISTED` in registry.py
- Next step will use: skewgate/constraints/init.py, the notes that `build` collects and the CLI prints as "check: ..."
- Run: uv run pytest -q tests/test_via_stub.py tests/test_return_via.py
- Decision: D-251 (a skipped check may carry a note of what it measured)
- Checked: own findings of the nine boards unchanged; 673 return-via findings at a trial limit of 0.3 mm equal to the old code's
- Open/problem: a skipped check still shows 0 s run time; on a dense 12-layer board the return-via note costs about 3 s
