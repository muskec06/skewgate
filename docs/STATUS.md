# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-25/02-init-ranks](steps/phase-25/02-init-ranks.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-20-phase-24-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24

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
| 25 | Two ranks | 4 | active |

## Phase 25 — Two ranks

| Step | State | Commit |
| --- | --- | --- |
| [01-second-rank-groups](steps/phase-25/01-second-rank-groups.md) | done | 22 rank-1 findings, all true by the rule |
| [02-init-ranks](steps/phase-25/02-init-ranks.md) | pending | |
| [03-branch-lengths](steps/phase-25/03-branch-lengths.md) | pending | |
| [04-phase25-gate](steps/phase-25/04-phase25-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 01-second-rank-groups — done (271ed4a)
- What exists: boards/butterstick/constraints.yaml (ADDR_CMD_R1, CK_pairs_R1; endpoints `*_R1`: [U4, U12] before `*`), docs/triage/butterstick.yaml/.md (22 rank-1 findings true: A/BA/RAS/CAS/WE +194..+357 mil vs CK1, CK1 P-N 17 mil), tests/test_butterstick_pack.py (_rank1, test_rank1_measured_and_triaged)
- Next step will use: skewgate/constraints/init.py (endpoints line, FAMILIES), packs derive (ADDR_CMD regex), tests/test_constraints_init.py and test_constraints_compare.py (the *_R1 exceptions to remove), scripts/gate_phase23.py rank1 filters
- Run: uv run pytest -q tests/test_butterstick_pack.py
- Decision: D-129 (triage key stays rule + net; shared nets' rows cover both ranks)
- Open/problem: t1.skew note still lists CS1/CKE1/ODT1/CK1 "not measured" for the rank-0 groups (DDR3_T2, CK_pairs) though ADDR_CMD_R1/CK_pairs_R1 measure them; gates 5/8-24 stale until 04

### 04-phase24-gate — done (e310d78)
- What exists: scripts/gate_phase24.py -> evals/phase24_gate.json (ecp5 28 cited IO_TYPEs, LPF fixture 0 unknown lines, pinout picks CABGA381, init family ecp5, butterstick t2.fpga_pins skipped with the named reason, gates 5/8-23 fresh), report docs/reports/2026-12-20-phase-24-phase-end.md, docs/steps/phase-25/
- Next step will use: boards/butterstick/constraints.yaml (endpoints per group), rules/ecp5-ddr3.yaml addr_cmd/ck_pairs, docs/triage/butterstick.md + butterstick.yaml, tests/test_butterstick_pack.py
- Run: uv run python scripts/run_gates.py 24
- Decision: D-128 (phase 25 = two ranks); gates 22/23 accept extra includes after the pack name
- Open/problem: none

### 03-butterstick-pins — done (7a0d197)
- What exists: init Family.pin_files + ecp5 pack (writes `fpga:` on ECP5), boards/butterstick/constraints.yaml (includes ecp5, fpga U4 family ecp5, no lpf), tests in test_butterstick_pack.py / test_constraints_init.py, report docs/reports/2026-12-20-phase-24-interim.md
- Next step will use: scripts/gate_phase23.py (pattern), scripts/run_gates.py, tests/test_lpf.py, tests/test_pinout.py, docs/PROJECT.md section 6
- Run: uv run pytest -q tests/test_butterstick_pack.py tests/test_constraints_init.py
- Decision: D-127; T2 findings 362 unchanged, t2.fpga_pins rows: 0 (skipped: no LPF upstream)
- Open/problem: gate 23 init check now accepts extra includes; gates 5, 8-23 stale until the gate reruns
