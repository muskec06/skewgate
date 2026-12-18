# Phase 17 history

## Phase 17 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-release-0-2](steps/phase-17/01-release-0-2.md) | done | |
| [02-action-base-diff](steps/phase-17/02-action-base-diff.md) | done | |
| [03-t2-via-stub-speed](steps/phase-17/03-t2-via-stub-speed.md) | done | DDR4 via_stub 21.4 -> 0.19 s |
| [04-phase17-gate](steps/phase-17/04-phase17-gate.md) | done | 8a7ff44 |

## Handoff notes

### 01-release-0-2 — done (f1648bd)
- What exists: pyproject 0.2.0, CHANGELOG "0.2.0 — 2026-12-18", docs/review.md (review loop on the HDI fixture, linked from README), goldens with 0.2.0, gate_phase13.version accepts >= 0.1.0
- Next step will use: skewgate/ci.py (run_ci, _finish, --previous), action.yml (inputs via env), skewgate/report/diff.py (diff_reports, lines), .github/workflows/ci.yml
- Run: uv run pytest -q -m package
- Decision: D-101
- Open/problem: none

### 02-action-base-diff — done (50c87fd)
- What exists: skewgate/ci.py (base_run, _git, --base-ref; diff lines in the summary), action.yml input compare-base (BASE_SHA via env), .github/workflows/ci.yml HDI step via skewgate.ci with the previous commit, tests/test_ci_base.py, docs/workflows.md
- Next step will use: skewgate/checks/t2/via_stub.py, evals/runtimes.json (data-center-dram-tester t2.via_stub 26.1 s), scripts/runtimes.py
- Run: uv run pytest -q tests/test_ci_base.py
- Decision: D-102
- Open/problem: the base run uses the head's skewgate code on the base files (by design)

### 03-t2-via-stub-speed — done (7d585a5)
- What exists: checks/t2/via_stub.py via_stubs(board, net, by_net=None, delays=None); via_stub builds net_items and StackupDelays once; tests/test_via_stub.py test_shared_items_give_same_stubs; evals/runtimes.json rerun
- Next step will use: scripts/gate_phase16.py as template, evals/runtimes.json (DDR4 tiers_s.t2_without_kicad 7.2 s, was 33.1 s), scripts/run_gates.py, tests/test_ci_base.py
- Run: uv run python scripts/runtimes.py (about 8 min)
- Decision: none (profile: net_items rebuilt per net, 144 calls = 32 of 34 s)
- Open/problem: t2.return_via and sim/select.py call via_stubs(board, net) per net too (same cost on boards that set max_return_via or T3 via_stub); out of scope here

### 04-phase17-gate — done (8a7ff44)
- What exists: scripts/gate_phase17.py -> evals/phase17_gate.json (release 0.2.0, review guide commands, CI base diff tests, DDR4 via_stub 0.19 s with same stubs, gates 5/8-16 fresh), report docs/reports/2026-12-18-phase-17-phase-end.md, docs/steps/phase-18/01-04
- Next step will use: skewgate/checks/t2/return_via.py, skewgate/sim/select.py (via_stubs per net), skewgate/board/graph.py (net_items), skewgate/board/delay.py (StackupDelays)
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 17 (about 11 min)
- Decision: D-103 (phase 18 = Speed II)
- Open/problem: none for the owner
