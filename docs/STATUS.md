# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-27/03-per-device-summary](steps/phase-27/03-per-device-summary.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-21-phase-27-interim.md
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
| 27 | Fly-by II | 7 | active |

## Phase 27 — Fly-by II

| Step | State | Commit |
| --- | --- | --- |
| [01a-public-flyby-board](steps/phase-27/01a-public-flyby-board.md) | done | zynq7035-som: 4 DRAMs, 2 buses, net-tie split |
| [01b-net-tie-chains](steps/phase-27/01b-net-tie-chains.md) | done | zynq7035-som fly-by measured through ties |
| [01c-flyby-board-screen](steps/phase-27/01c-flyby-board-screen.md) | done | hand-made constraints; 14 findings, all undecided (model spread) |
| [01d-init-tie-chains](steps/phase-27/01d-init-tie-chains.md) | done | zynq init: compare 0 differences, same 14 findings |
| [02-ddr4-ck-to-dqs](steps/phase-27/02-ddr4-ck-to-dqs.md) | done | ddr4 DQS vs CK -149..1796 ps; 16 findings true |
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

### 02-ddr4-ck-to-dqs — done (9bcf1fb)
- What exists: rules/ddr4.yaml template dqs_pair (clock CK|CK0|CLK|CLK0, -149..1796 ps, UG583 Table 26 p. 54), derive DQS{lane}_pair uses it; 16 t1.clock_lag findings in docs/triage/data-center-dram-tester.yaml (true)
- Next step will use: skew notes "clock lag (clock minus group, ps)", Member/endpoints per group (checks/t1/skew.py), summary.txt / report.html writers, fixtures flyby-fixture (U5) and butterstick (U11, U12)
- Run: uv run pytest -q tests/test_packs.py -k ddr4
- Decision: D-142 (DIMM window +/-150 ps, Table 43, not in the pack)
- Open/problem: clock pick matches only `_P`/`_N` pairs; `CK_T`/`CK_C` boards get the "clock lag not checked" note

### 01d-init-tie-chains — done (e40bf3f)
- What exists: rules/zynq-ps-ddr3.yaml (UG933), init: FAMILIES zynq7, PS_PACK, buses(), _chain_bases(), _tap(), _bus_pack(), _tied_buses(); packs.resolve drops notes of replaced groups; boards/zynq7035-som/constraints.yaml = init output (guesses verified)
- Next step will use: rules/ddr4.yaml dqs pair template + derive (clock field as ddr3), UG583 trace-length section, boards/data-center-dram-tester (DDR4 RDIMM)
- Run: uv run pytest -q tests/test_constraints_init.py tests/test_zynq7035_som.py
- Decision: D-141
- Open/problem: the one-bus path is unchanged (multi-bus only with a PS bus or tie-cut trunk); DDR4 tester has buses '' and HR_ that buses() would see

### 01c-flyby-board-screen — done (97fec3d)
- What exists: Pad.die_delay (load.py), skew.package_delays uses it, boards/zynq7035-som/constraints.yaml (22 groups, endpoints per DRAM, hand-made), docs/triage/zynq7035-som.md/.yaml (14 findings undecided), tests test_die_delay.py, test_zynq7035_som.py::test_screen_is_triaged, step 01d
- Next step will use: init build/_flyby/derive_groups, Board.tie_chains(), the committed zynq constraints as the compare target
- Run: uv run pytest -q tests/test_zynq7035_som.py tests/test_die_delay.py
- Decision: D-140; model vs designer KiCad segment readings -2.5 ps mean, 4.2 ps s.d.
- Open/problem: no limit or verdict can be firmer than that spread; +1V5_DDR_2 C259.1 open in our model, KiCad 10 DRC not available
