# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-22/04-phase22-gate](steps/phase-22/04-phase22-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-18-phase-21-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21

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
| 22 | Onboarding II | 4 | active |

## Phase 22 — Onboarding II

| Step | State | Commit |
| --- | --- | --- |
| [01-hierarchical-nets](steps/phase-22/01-hierarchical-nets.md) | done | butterstick: ddr3 pack, 4 of 7 committed group names |
| [02-init-compare](steps/phase-22/02-init-compare.md) | done | DDR4 0 group lines, artix 1 (DDR3_CS, deliberate) |
| [03-doctor](steps/phase-22/03-doctor.md) | done | container: every tier can run (kicad-cli 9.0.9) |
| [04-phase22-gate](steps/phase-22/04-phase22-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-doctor — done (4f182f1)
- What exists: skewgate/doctor.py (diagnose(constraints, out) -> [Item], Item.line, kicad_version), cli `doctor [--constraints] [--out]`, tests/test_doctor.py, docs/quickstart.md doctor block (tests/test_quickstart.py patches the tool lookups)
- Next step will use: scripts/gate_phase21.py (pattern; quickstart() runs the page's blocks), tests/test_constraints_compare.py GROUPS, cli `constraints init --compare`, scripts/run_gates.py
- Run: uv run pytest -q tests/test_doctor.py tests/test_quickstart.py
- Decision: D-118
- Open/problem: the container's kicad-cli is 9.0.9 while CLAUDE.md names KiCad 10; doctor prints the version but does not judge it

### 02-init-compare — done (2d8cec7)
- What exists: skewgate/constraints/compare.py (compare(ours, theirs, nets) -> lines; GROUP_FIELDS, LAYER_FIELDS), cli `constraints init BOARD --compare FILE` (_init_compare; exit 0/1/2), tests/test_constraints_compare.py, docs/constraints.md section
- Next step will use: skewgate/board/kicad_drc.py find_kicad_cli, skewgate/sim (openEMS lookup), skewgate/sim/cache.py (cache dir), cli app, tests/test_quickstart.py blocks(), docs/quickstart.md
- Run: uv run pytest -q tests/test_constraints_compare.py
- Decision: D-117; step 04 text: artix keeps one deliberate line (DDR3_CS has no FPGA pin), DDR4 none
- Open/problem: DDR4 tester layers In3/In8/In10 list only GND (VPP) in the file; init sees more plane nets (reported, not changed)

### 01-hierarchical-nets — done (92f5c09)
- What exists: skewgate/constraints/packs.py match_net(rx, net) -> (match, prefix) (sheet path before the prefix), used by derive_groups and init._dq_prefixes; init note "N nets under prefix ... fit no <pack> pattern"
- Next step will use: skewgate/constraints/init.py build(), packs.resolve(), tests/test_constraints_init.py (PACKED, butterstick case), cli constraints_app
- Run: uv run pytest -q tests/test_constraints_init.py
- Decision: D-116
- Open/problem: butterstick init vs committed groups: same DQ_lane0, DQ_lane1, ADDR_CMD, DDR3_T2, endpoints [U4, U11]; committed only DQS_lanes, DQS_pairs, CK_pairs (LDQS/UDQS, LDM/UDM fit no ddr3 pattern); init only CK_pair. Pack limits are Xilinx MIG; the committed file keeps Lattice limits
