# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-26/04-phase26-gate](steps/phase-26/04-phase26-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-20-phase-25-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25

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
| 26 | Fly-by | 4 | active |

## Phase 26 — Fly-by

| Step | State | Commit |
| --- | --- | --- |
| [01-flyby-fixture](steps/phase-26/01-flyby-fixture.md) | done | 4 DRAMs, 2 seeded faults, DRC clean |
| [02-per-device-endpoints](steps/phase-26/02-per-device-endpoints.md) | done | fixture: only the seeded U4 stub flagged |
| [03-ck-to-dqs](steps/phase-26/03-ck-to-dqs.md) | done | fixture DQS3 at U5 flagged (UG586 0-1600 ps) |
| [04-phase26-gate](steps/phase-26/04-phase26-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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

### 01-flyby-fixture — done (a1ad162)
- What exists: scripts/make_flyby_fixture.py (build(), project(), --check; TRUNK, DRAMS, LONG_STUB, DQS_EXTRA) -> boards/flyby-fixture/flyby-fixture.kicad_pcb/.kicad_pro (committed), tests/test_flyby_fixture.py, boards/README.md row
- Next step will use: skewgate/constraints/init.py (_ranks, RANK_SHARE, _group_lines), DDR3_ net names (ddr3 pack: ADDR_CMD rel DDR3_CK, CK_pair), U1 FPGA value "FPGA" (no family: init notes no fpga pack)
- Run: uv run pytest -q tests/test_flyby_fixture.py
- Decision: D-133; lengths: CK to U2-U5 34.1/49.1/64.1/79.1 mm, CK - DQS +8/+8/+8/-4 mm, A2 at U4 +8 mm stub
- Open/problem: x8 DRAMs share no lane nets, so D-130's lane-pad rank test does not see them; 02 must find devices from the address bus
