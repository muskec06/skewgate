# Phase 20 history

## Phase 20 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-not-checked-list](../steps/phase-20/01-not-checked-list.md) | done | summary, HTML, findings.json |
| [02-method-notes](../steps/phase-20/02-method-notes.md) | done | 16 methods, all checks |
| [03-runtimes-after-repeatability](../steps/phase-20/03-runtimes-after-repeatability.md) | done | artix T3 252.9 -> 440.5 s |
| [04-phase20-gate](../steps/phase-20/04-phase20-gate.md) | done | bd9a099 |

## Handoff notes

### 01-not-checked-list — done (daeaef1)
- What exists: skewgate/report/coverage.py (not_checked, GROUP_LIMITS), Report.not_checked + CheckRun.not_checked, CheckResult.not_checked (field_solve fills it), summary block (NOT_CHECKED_LINES 8), html "Not checked" section, tests/test_not_checked.py, goldens
- Next step will use: skewgate/report/model.py (Finding), each check under skewgate/checks/ (Finding(...) calls), skewgate/report/write.py (describe), skewgate/report/html.py, skewgate/report/diff.py (_grouped key)
- Run: uv run pytest -q tests/test_not_checked.py
- Decision: D-110
- Open/problem: none
