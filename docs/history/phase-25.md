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
