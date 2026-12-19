# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-23/01-ecp5-pack](steps/phase-23/01-ecp5-pack.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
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
| [01-ecp5-pack](steps/phase-23/01-ecp5-pack.md) | pending | |
| [02-init-ecp5](steps/phase-23/02-init-ecp5.md) | pending | |
| [03-butterstick-from-pack](steps/phase-23/03-butterstick-from-pack.md) | pending | |
| [04-phase23-gate](steps/phase-23/04-phase23-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase22-gate — done (92d7fd0)
- What exists: scripts/gate_phase22.py -> evals/phase22_gate.json (butterstick init ddr3 + /FPGA-DDR3L/, compare DDR4 0 / artix 1 group line, doctor exit 0, quick start 6/6, gates 5/8-21 fresh), report docs/reports/2026-12-19-phase-22-phase-end.md, docs/steps/phase-23/
- Next step will use: rules/ddr3.yaml (templates, derive), skewgate/constraints/schema.py DeriveMember/Derive/PackFile, skewgate/constraints/packs.py derive_groups + match_net, boards/butterstick/constraints.yaml (Lattice values and sources)
- Run: uv run python scripts/run_gates.py 22
- Decision: D-119 (phase 23 = Second FPGA vendor)
- Open/problem: none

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
