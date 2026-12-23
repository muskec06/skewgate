# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-40/03-triage-upkeep](steps/phase-40/03-triage-upkeep.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-23-phase-39-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39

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
| 40 | Solved on every change | 4 | active |

## Phase 40 — Solved on every change

| Step | State | Commit |
| --- | --- | --- |
| [01-impedance-in-tier-2](steps/phase-40/01-impedance-in-tier-2.md) | done | 280a2d5 |
| [02-crosstalk-under-mask](steps/phase-40/02-crosstalk-under-mask.md) | done | 389c351 |
| [03-triage-upkeep](steps/phase-40/03-triage-upkeep.md) | pending | |
| [04-phase40-gate](steps/phase-40/04-phase40-gate.md) | pending | |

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

### 02-crosstalk-under-mask — done (389c351)
- What exists: sim/microstrip.py `pair_kb`; `CoupledLine.mask/mask_eps_r` (sim/noise.py `piece_line`, `_kb`); `PartLines(board, mask)`; KB_TABLE bare and masked; impedance and crosstalk read `solder_mask` of the constraints
- Next step will use: report/baseline.py `load_triage`, `compare`; the `triage` commands in cli.py; scripts/compare_triage.py; docs/triage/*.yaml; docs/review.md
- Run: uv run python3 scripts/calibrate_crosstalk.py --check
- Decision: D-193
- Open/problem: outer broadside pieces are solved without mask

### 01-impedance-in-tier-2 — done (280a2d5)
- What exists: checks/t2/impedance.py (`impedance`, `for_openems`, `subject`, `shared`); sim/select.py `impedance_sections`, `via_stub_sections`; checks/t3/field_solve.py without process pool; 42 triage rows renamed; gates 11, 18, 19, 38, 39 follow
- Next step will use: sim/noise.py `cross_section`, `solve_part`, `kb_bound`; sim/microstrip.py `_capacitance(section, odd, air, level)`, `outer_section(..., gap)`; scripts/calibrate_crosstalk.py; scripts/gate_phase38.py `solved_crosstalk`
- Run: uv run skewgate check <board> --tier 2 --constraints <c.yaml>
- Decision: D-192
- Open/problem: gates not run on this code yet (40/04)

### 04-phase39-gate — done (3d192aa)
- What exists: scripts/gate_phase39.py -> evals/phase39_gate.json PASS; run times renewed; phase-40 step files; report docs/reports/2026-12-23-phase-39-phase-end.md
- Next step will use: checks/t3/field_solve.py `field_solve`, `_solve_own`, `_subject`; sim/select.py `select_sections`; checks/registry.py `check`; report/explain.py; docs/triage/*.yaml
- Run: python3 scripts/run_gates.py 39
- Decision: D-191 (phase 40)
- Open/problem: 39 rows of docs/triage/data-center-dram-tester.yaml are history (limit 5 -> 10 ps, D-065); step 40/03
