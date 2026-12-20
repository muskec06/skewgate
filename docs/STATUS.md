# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-25/04-phase25-gate](steps/phase-25/04-phase25-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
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
| [02-init-ranks](steps/phase-25/02-init-ranks.md) | done | butterstick compare: rank-1 line gone |
| [03-branch-lengths](steps/phase-25/03-branch-lengths.md) | done | butterstick U12 - U11 +82..+123 ps, reported |
| [04-phase25-gate](steps/phase-25/04-phase25-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-branch-lengths — done (8f0fc83)
- What exists: skewgate/checks/t1/skew.py (rank_branches(constraints, members) -> note lines; RANK_SUFFIX "_R1"; not_checked "branch G/G_R1: no limit ..."), tests/test_skew.py test_rank_branch_delay (T fixture), docs/rules.md, butterstick triage note
- Next step will use: scripts/gate_phase24.py (pattern), scripts/run_gates.py, evals/phase*_gate.json, tests/test_butterstick_pack.py, init --compare on butterstick
- Run: uv run pytest -q tests/test_skew.py tests/test_butterstick_pack.py
- Decision: D-131; butterstick ADDR_CMD: 22 shared nets, U12 - U11 +81.9 to +123.3 ps (A7 +123.3, BA1 +101.8, A10 +99.9)
- Open/problem: no cited branch limit, so reported only; gates 5/8-24 stale until the gate

### 02-init-ranks — done (82b774d)
- What exists: skewgate/constraints/init.py (_ranks, _group_lines, RANK_SHARE 0.9, LIMITS; endpoints `*_R1` line, "ranks:" note), boards/butterstick/constraints.yaml (CK_pairs rank-0 override), docs/constraints.md (two ranks), test exceptions for *_R1 removed; gate 23 GROUP_LINES = RST line only
- Next step will use: skewgate/board/length.py pad_to_pad(board, net, a, b), skewgate/checks/t1/skew.py (net_lengths, endpoints), refs of shared nets (pads on U4, U11, U12), skewgate/report/methods.py
- Run: uv run pytest -q tests/test_constraints_init.py tests/test_constraints_compare.py
- Decision: D-130
- Open/problem: butterstick --compare now differs only by RST in DDR3_T2 and the init's layer guesses

### 01-second-rank-groups — done (271ed4a)
- What exists: boards/butterstick/constraints.yaml (ADDR_CMD_R1, CK_pairs_R1; endpoints `*_R1`: [U4, U12] before `*`), docs/triage/butterstick.yaml/.md (22 rank-1 findings true: A/BA/RAS/CAS/WE +194..+357 mil vs CK1, CK1 P-N 17 mil), tests/test_butterstick_pack.py (_rank1, test_rank1_measured_and_triaged)
- Next step will use: skewgate/constraints/init.py (endpoints line, FAMILIES), packs derive (ADDR_CMD regex), tests/test_constraints_init.py and test_constraints_compare.py (the *_R1 exceptions to remove), scripts/gate_phase23.py rank1 filters
- Run: uv run pytest -q tests/test_butterstick_pack.py
- Decision: D-129 (triage key stays rule + net; shared nets' rows cover both ranks)
- Open/problem: t1.skew note still lists CS1/CKE1/ODT1/CK1 "not measured" for the rank-0 groups (DDR3_T2, CK_pairs) though ADDR_CMD_R1/CK_pairs_R1 measure them; gates 5/8-24 stale until 04
