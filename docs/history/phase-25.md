# Phase 25 history

## Phase 25 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-second-rank-groups](../steps/phase-25/01-second-rank-groups.md) | done | 22 rank-1 findings, all true by the rule |
| [02-init-ranks](../steps/phase-25/02-init-ranks.md) | done | butterstick compare: rank-1 line gone |
| [03-branch-lengths](../steps/phase-25/03-branch-lengths.md) | done | butterstick U12 - U11 +82..+123 ps, reported |
| [04-phase25-gate](../steps/phase-25/04-phase25-gate.md) | done | gate PASS |

## Handoff notes

### 01-second-rank-groups — done (271ed4a)
- What exists: boards/butterstick/constraints.yaml (ADDR_CMD_R1, CK_pairs_R1; endpoints `*_R1`: [U4, U12] before `*`), docs/triage/butterstick.yaml/.md (22 rank-1 findings true: A/BA/RAS/CAS/WE +194..+357 mil vs CK1, CK1 P-N 17 mil), tests/test_butterstick_pack.py (_rank1, test_rank1_measured_and_triaged)
- Next step will use: skewgate/constraints/init.py (endpoints line, FAMILIES), packs derive (ADDR_CMD regex), tests/test_constraints_init.py and test_constraints_compare.py (the *_R1 exceptions to remove), scripts/gate_phase23.py rank1 filters
- Run: uv run pytest -q tests/test_butterstick_pack.py
- Decision: D-129 (triage key stays rule + net; shared nets' rows cover both ranks)
- Open/problem: t1.skew note still lists CS1/CKE1/ODT1/CK1 "not measured" for the rank-0 groups (DDR3_T2, CK_pairs) though ADDR_CMD_R1/CK_pairs_R1 measure them; gates 5/8-24 stale until 04

### 02-init-ranks — done (82b774d)
- What exists: skewgate/constraints/init.py (_ranks, _group_lines, RANK_SHARE 0.9, LIMITS; endpoints `*_R1` line, "ranks:" note), boards/butterstick/constraints.yaml (CK_pairs rank-0 override), docs/constraints.md (two ranks), test exceptions for *_R1 removed; gate 23 GROUP_LINES = RST line only
- Next step will use: skewgate/board/length.py pad_to_pad(board, net, a, b), skewgate/checks/t1/skew.py (net_lengths, endpoints), refs of shared nets (pads on U4, U11, U12), skewgate/report/methods.py
- Run: uv run pytest -q tests/test_constraints_init.py tests/test_constraints_compare.py
- Decision: D-130
- Open/problem: butterstick --compare now differs only by RST in DDR3_T2 and the init's layer guesses

### 03-branch-lengths — done (8f0fc83)
- What exists: skewgate/checks/t1/skew.py (rank_branches(constraints, members) -> note lines; RANK_SUFFIX "_R1"; not_checked "branch G/G_R1: no limit ..."), tests/test_skew.py test_rank_branch_delay (T fixture), docs/rules.md, butterstick triage note
- Next step will use: scripts/gate_phase24.py (pattern), scripts/run_gates.py, evals/phase*_gate.json, tests/test_butterstick_pack.py, init --compare on butterstick
- Run: uv run pytest -q tests/test_skew.py tests/test_butterstick_pack.py
- Decision: D-131; butterstick ADDR_CMD: 22 shared nets, U12 - U11 +81.9 to +123.3 ps (A7 +123.3, BA1 +101.8, A10 +99.9)
- Open/problem: no cited branch limit, so reported only; gates 5/8-24 stale until the gate

### 04-phase25-gate — done (50123c4)
- What exists: scripts/gate_phase25.py -> evals/phase25_gate.json (22 rank-1 findings all true, init writes *_R1 groups + endpoints, compare only the RST line, branch note 22 shared nets, gates 5/8-24 fresh), report docs/reports/2026-12-20-phase-25-phase-end.md, docs/steps/phase-26/
- Next step will use: scripts/make_hdi_fixture.py (pattern), tests/fixtures/builder.py, boards/README.md, boards/hdi-fixture/
- Run: uv run python scripts/run_gates.py 25
- Decision: D-132 (phase 26 = fly-by)
- Open/problem: none
