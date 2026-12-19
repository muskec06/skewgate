# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-23/04-phase23-gate](steps/phase-23/04-phase23-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-19-phase-22-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22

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
| 23 | Second FPGA vendor | 4 | active |

## Phase 23 — Second FPGA vendor

| Step | State | Commit |
| --- | --- | --- |
| [01-ecp5-pack](steps/phase-23/01-ecp5-pack.md) | done | butterstick: 5 of 6 pack groups equal the hand-written ones |
| [02-init-ecp5](steps/phase-23/02-init-ecp5.md) | done | butterstick: ecp5-ddr3, all 7 group names as committed |
| [03-butterstick-from-pack](steps/phase-23/03-butterstick-from-pack.md) | done | 362 T2 findings identical; 2 board groups left |
| [04-phase23-gate](steps/phase-23/04-phase23-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-butterstick-from-pack — done (5b2b759)
- What exists: boards/butterstick/constraints.yaml (includes ecp5-ddr3; board groups ADDR_CMD rank 0, DDR3_T2), tests/data/butterstick-hand-written.yaml (old file), tests/test_butterstick_pack.py (equal T2 findings), docs/triage/butterstick.md note
- Next step will use: scripts/gate_phase22.py (pattern), tests/test_butterstick_pack.py, rules/ecp5-ddr3.yaml, cli `constraints init --compare`, scripts/run_gates.py
- Run: uv run pytest -q tests/test_butterstick_pack.py
- Decision: D-122; finding sources differ only in "file header" -> "pack header"
- Open/problem: --compare on butterstick: ADDR_CMD rank-1 nets and DDR3_T2 RST remain (documented)

### 02-init-ecp5 — done (1fd9ced)
- What exists: skewgate/constraints/init.py FAMILIES (Family: label, part, pack, memory), vendor memory pack swap (ecp5 ddr3 -> ecp5-ddr3), no fpga entry without a family pack; tests in test_constraints_init.py (butterstick, forced pack), test_constraints_compare.py GROUPS butterstick; docs/constraints.md pack table
- Next step will use: boards/butterstick/constraints.yaml, cli `constraints init --compare`, `skewgate check --tier 2`, docs/triage/butterstick.md
- Run: uv run pytest -q tests/test_constraints_init.py tests/test_constraints_compare.py
- Decision: D-121; scripts/gate_phase22.py accepts ddr3 or ecp5-ddr3 for butterstick (behaviour moved on)
- Open/problem: butterstick --compare: 2 group lines left (ADDR_CMD rank 1 nets; DDR3_T2 lists RST, the pack does not)

### 01-ecp5-pack — done (cd03884)
- What exists: rules/ecp5-ddr3.yaml (templates dq_lane, dqs_lanes, dqs_pairs, addr_cmd, ck_pairs; FPGA-TN-02038 rev 2.1), DeriveMember.lane_names + {lane_name} in relative_to (skewgate/constraints/schema.py, packs.py derive_groups), tests/test_ecp5_pack.py
- Next step will use: skewgate/constraints/init.py (FPGA_PARTS, MEMORY_PACKS, memory_pack, build), tests/test_constraints_init.py butterstick case, tests/test_constraints_compare.py
- Run: uv run pytest -q tests/test_ecp5_pack.py
- Decision: D-120
- Open/problem: pack ADDR_CMD takes both ranks (CS1/CKE1/ODT1); butterstick's file measures rank 0 only, step 03 keeps that as a board entry
