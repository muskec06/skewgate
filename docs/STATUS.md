# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-27/01b-net-tie-chains](steps/phase-27/01b-net-tie-chains.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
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
| 27 | Fly-by II | 6 | active |

## Phase 27 — Fly-by II

| Step | State | Commit |
| --- | --- | --- |
| [01a-public-flyby-board](steps/phase-27/01a-public-flyby-board.md) | done | zynq7035-som: 4 DRAMs, 2 buses, net-tie split |
| [01b-net-tie-chains](steps/phase-27/01b-net-tie-chains.md) | pending | |
| [01c-flyby-board-screen](steps/phase-27/01c-flyby-board-screen.md) | pending | |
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

### 01a-public-flyby-board — done (268b7b2)
- What exists: scripts/fetch_boards.sh zynq7035-som (yangbrea/zynq7035-hardware som/ @793bfe36), boards/README.md row, docs/triage/zynq7035-som.md (search record, net-tie layout), tests/test_zynq7035_som.py, step files 01b/01c
- Next step will use: skewgate/board/ KiCad reader (footprint `net_tie_pad_groups`, 108 NT* ties), skewgate/checks/t1/skew.py _members (pad-to-pad delay between endpoints)
- Run: uv run pytest -q tests/test_zynq7035_som.py
- Decision: D-138 (board chosen; step 01 split into 01a/01b/01c)
- Open/problem: kicad-cli 9 cannot load the KiCad 10 file (DRC skipped); PL DQ lanes 0-1 +15..+18 ps vs 5 ps without package delay (untriaged until 01c)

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
