# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-48/03-phase48-gate](steps/phase-48/03-phase48-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-24-phase-47-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47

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
| 48 | Release 0.10.0 | 4 | active |

## Phase 48 — Release 0.10.0

| Step | State | Commit |
| --- | --- | --- |
| [01-seven-series](steps/phase-48/01-seven-series.md) | done | 6613e0c |
| [02-release-0-10](steps/phase-48/02-release-0-10.md) | done | 3c222c8 |
| [02b-open-pins](steps/phase-48/02b-open-pins.md) | done | 2cbe12b |
| [03-phase48-gate](steps/phase-48/03-phase48-gate.md) | pending | |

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

### 02b-open-pins — done (2cbe12b)
- What exists: board/open_pins.py `open_pin_nets`; t2.fpga_pins leaves these nets out (115 I/O pins of the XC7K160T); scripts/gate_phase48.py written, not run in the chain; `shared_runs.within`; tests/data/findings-0.9.0.json (flyby-fixture, code of 0.9.0)
- Next step will use: python3 scripts/run_gates.py 5 and 8-48 after rm -rf out/shared-runs
- Run: uv run pytest -q tests/test_fpga_pins.py
- Decision: D-222
- Open/problem: gate 36 hid this: its XDC named the open pins as ports

### 02-release-0-10 — done (3c222c8)
- What exists: version 0.10.0; CHANGELOG entry; README names the FPGA families; findings.json written by the code of 0.9.0 is read by diff and --previous (artix-dc-scm and zynq7035-som T1: 37 same each; zynq7035-som T2: 43 changed, all plane errors that became warnings, 0 new, 0 gone); package test 1 passed
- Next step will use: scripts/gate_phase44.py `release` and its 0.8.0 reader as model; `shared_runs.timed` for gates 37, 38, 41
- Run: uv run skewgate --version
- Decision: none
- Open/problem: none

### 01-seven-series — done (6613e0c)
- What exists: rules/7series.yaml (kintex7, virtex7, spartan7; UG471 v1.10 Table 1-55 read again, 79 of 79 equal); init.py `FAMILIES` with XC, XA and XQ forms; data-center-dram-tester includes it; check.sh runs the tests in three groups at once
- Next step will use: CHANGELOG.md "Unreleased"; docs/steps/phase-44/03-release-0-9.md
- Run: uv run pytest -q tests/test_zynq7_family_pack.py
- Decision: D-221
- Open/problem: t2.fpga_pins has nothing to judge on data-center-dram-tester without an XDC
