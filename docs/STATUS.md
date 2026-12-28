# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-74/05-phase74-gate](steps/phase-74/05-phase74-gate.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-28-phase-74-interim.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73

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
| 57 | Measured without a limit | 5 | done (gate PASS) |
| 58 | What the reader leaves out | 5 | done (gate PASS) |
| 59 | Files from other tools | 6 | done (gate PASS) |
| 60 | Everyday use with other tools | 4 | done (gate PASS) |
| 61 | Places, sizes, release | 4 | done (gate PASS) |
| 62 | Honest connections | 4 | done (gate PASS) |
| 63 | Copper that leads nowhere | 4 | done (gate PASS) |
| 64 | How close to the limit | 4 | done (gate PASS) |
| 65 | Files without a DRC | 4 | done (gate PASS) |
| 66 | Copper where the file has it | 4 | done (gate PASS) |
| 67 | Nothing left unread | 5 | done (gate PASS) |
| 68 | Faster on large boards | 5 | done (gate PASS) |
| 69 | Pads that meet, files read faster | 4 | done (gate PASS) |
| 70 | Corners of IPC-2581 pads | 3 | done (gate PASS) |
| 71 | First processor family: STM32MP | 6 | done (gate PASS) |
| 72 | Second processor family: TI AM6x | 5 | done (gate PASS) |
| 73 | The right limits | 6 | done (gate PASS) |
| 74 | Pilot: Marble | 6 | active |

## Phase 74 — Pilot: Marble

| Step | State | Commit |
| --- | --- | --- |
| [01-pilot-board](steps/phase-74/01-pilot-board.md) | done | c51bd98 |
| [02-first-report](steps/phase-74/02-first-report.md) | done | 68d3eb1 |
| [03-design-history](steps/phase-74/03-design-history.md) | done | 068f481 |
| [04a-honest-reports](steps/phase-74/04a-honest-reports.md) | done | 92ce2b0 |
| [04b-readable-reports](steps/phase-74/04b-readable-reports.md) | done | 66f7bf3 |
| [05-phase74-gate](steps/phase-74/05-phase74-gate.md) | partial | d6850b1 |

## Open items

- **From the owner, for the pilot:** Vivado's package delays for xc7k160tffg676-2 (`write_csv`, as for artix-dc-scm); 38 skew findings on Marble cannot be decided without.
- init writes the series resistors as `endpoints` when the nets on their two sides have names with nothing in common (gate 73).
- No check judges via stubs against UG863's demand for blind or back-drilled vias (LPDDR5); DDR5 is not read by its balls (D-307).
- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk judges no committed board (D-158, D-161): no cited DDR noise limit; with a rise time alone it lists the largest noise (D-197). Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- ST's package lengths for STM32MP are in zips whose terms could not be read (st.com did not answer on 2026-12-27); nothing downloaded.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 05-phase74-gate — partial (d6850b1)
- What exists: scripts/gate_phase74.py; its new parts pass when run by themselves (`sheets` on two boards). Never run as a whole, no evals/phase74_gate.json.
  `gate_phase71.same_as` allows for D-310 and counts what it changes; gate 65 counts the shorts that a project excludes, as artix-dc-scm does with two.
- Next step will use: a first run of the chain: gates 5 to 64 passed, 65 to 73 failed by those two shorts alone. Gate 65 is fixed, the chain not run again.
- Run: python3 scripts/run_gates.py 5 $(seq 8 73), then python3 scripts/run_gates.py 74
- Open/problem: that run took 29.6 of 30 min (24.9 in phase 73).
- Left: (1) shorten the chain first: `same_as` of gates 71 to 74 runs the nine boards twice each; the reports of an old commit and of the present code
  can be stored once. (2) The chain and gate 74. (3) Phase report, docs/history/phase-74.md, the page for the owner in Turkish.

### 04b-readable-reports — done (66f7bf3)
- What exists: version 0.30.0 (not published). A line on AMD's package delays at the head; `other_sheet` and `follow` (report/baseline.py) keep findings and
  verdicts when a net's sheet changes, also in `diff` and the HTML page; causes count findings less than 0.1 mm over; `cosmetic` for KiCad's own.
- Next step will use: `gate_phase71.same_as("872b7b2", fields)` for the nine boards; impedance and layer_role differ on purpose (D-310).
- Run: uv run pytest -q tests/test_findings_diff.py tests/test_missing_input.py
- Decision: D-311, D-312.
- Open/problem: findings a hair over the limit stay errors, as the limit is AMD's. A net renamed in any other way is still new and gone.

### 04a-honest-reports — done (92ce2b0)
- What exists: skewgate/report/coverage.py (`missing_input`), Report.missing_input, `MISSING:` lines at the head of the summary and the HTML page; Stackup.made_up;
  impedance on a made-up stackup or on 2 mm in all is listed as info; no layer_role finding for a track inside a via; excluded DRC violations counted.
- Next step will use: `missing_input(board, constraints, runs)` for the package delays; report/causes.py, report/diff.py, report/baseline.py.
- Run: uv run pytest -q tests/test_missing_input.py
- Decision: D-310.
- Open/problem: T3's field solve still warns about impedance on a made-up stackup. The exit code stays 0 when a main check did not run.
