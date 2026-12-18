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
