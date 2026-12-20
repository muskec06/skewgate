# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-27/01-public-flyby-board](steps/phase-27/01-public-flyby-board.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-20-phase-26-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26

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
| 27 | Fly-by II | 4 | active |

## Phase 27 — Fly-by II

| Step | State | Commit |
| --- | --- | --- |
| [01-public-flyby-board](steps/phase-27/01-public-flyby-board.md) | pending | |
| [02-ddr4-ck-to-dqs](steps/phase-27/02-ddr4-ck-to-dqs.md) | pending | |
| [03-per-device-summary](steps/phase-27/03-per-device-summary.md) | pending | |
| [04-phase27-gate](steps/phase-27/04-phase27-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase26-gate — done (a3fd972)
- What exists: scripts/gate_phase26.py -> evals/phase26_gate.json (fixture --check, init per-device groups + compare clean, 3 seeded findings true, butterstick rank 1 unchanged, gates 5/8-25 fresh), report docs/reports/2026-12-20-phase-26-phase-end.md, docs/steps/phase-27/
- Next step will use: scripts/fetch_boards.sh (pinned fetch pattern), boards/README.md, constraints init, docs/triage/<board>.md/.yaml
- Run: uv run python scripts/run_gates.py 26
- Decision: D-136 (phase 27 = fly-by II), D-137 (flyby-fixture guesses verified against the script; gate 8)
- Open/problem: none

### 03-ck-to-dqs — done (fa71434)
- What exists: schema Group.clock/min_clock_lag/max_clock_lag, packs.derive_groups pick() for clock, skewgate/checks/t1/skew.py (_clock_lag, _named_delay; note "clock lag (clock minus group, ps)"), ddr3 template dqs_pair, ecp5-ddr3 DQS_pairs clock (note only), init _group_lines(clock, own sources), _rank1
- Next step will use: gate pattern scripts/gate_phase25.py, flyby-fixture triage (3 true findings), tests test_flyby_fixture/test_skew::test_clock_lag
- Run: uv run pytest -q tests/test_skew.py tests/test_flyby_fixture.py tests/test_butterstick_pack.py
- Decision: D-135; lags: fixture +37.2 x3 / -32.0 ps (U5), artix-dc-scm +17.3 / +34.1 ps, butterstick -28.9 to -13.3 ps (not judged)
- Open/problem: butterstick CK0 reaches U11 before its DQS pairs (no Lattice limit cited, reported only)

### 02-per-device-endpoints — done (ad68f7b)
- What exists: skewgate/constraints/init.py (_flyby, _refs_by_net, _natural; runs when _ranks finds none), boards/flyby-fixture/constraints.yaml (init output), docs/triage/flyby-fixture.md/.yaml (1 finding: A2 at U4, true), fixture fixed (lane pads at one x, whole lane 3 +12 mm, In2 GND), tests in test_constraints_init.py / test_flyby_fixture.py
- Next step will use: skewgate/checks/t1/skew.py (rank_branches, members per group), groups ADDR_CMD/_D<n>, CK_pair/_D<n>, DQS<n>_pair and endpoints per lane, rules/ddr3.yaml UG586 source
- Run: uv run pytest -q tests/test_flyby_fixture.py tests/test_constraints_init.py
- Decision: D-134; fixture CK - DQS: +6.4/+6.4/+6.4/-5.6 mm at U2-U5
- Open/problem: t1.skew note lists lane nets "not measured" for DDR3_T2 (no delay limit, endpoints "*")
