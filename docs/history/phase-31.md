# Phase 31 history

## Handoff notes

### 02-docs-pass — done (b82efba)
- What exists: tests/test_review_page.py (runs docs/review.md, compares excerpts and version), tests/test_docs.py (commands and options of six documents exist); README, review, workflows, rules and t3 corrected
- Next step will use: docs/review.md line "excerpts from skewgate 0.3.0;" (the test fails until it says the new version), pyproject.toml, CHANGELOG.md, tests/data/golden/*.html
- Run: uv run pytest -q tests/test_docs.py tests/test_review_page.py tests/test_quickstart.py
- Open/problem: the run-time table in docs/t3.md is from phase 28; run scripts/runtimes.py in 31/04

### 01-crosstalk-in-use — done (8276a18)
- What exists: search and trial in docs/triage/pack-sources.md; "Values for the crosstalk screen" in docs/constraints.md; new skip reason (checks/t2/crosstalk.py, report/explain.py) and `constraints init` note
- Next step will use: docs/constraints.md, docs/rules.md, docs/t3.md, README.md, tests/test_docs.py
- Run: uv run pytest -q tests/test_explain.py tests/test_not_checked.py tests/test_constraints_init.py
- Decision: D-158 (no pack or board sets rise_time/max_crosstalk)
- Open/problem: skewgate/ and tests changed, so gates 5 and 8-30 are stale until 31/04; the smallest-gap assumption also holds for the T3 crosstalk solve

## Phase 31 — Release 0.4.0

| Step | State | Commit |
| --- | --- | --- |
| [01-crosstalk-in-use](steps/phase-31/01-crosstalk-in-use.md) | done | 8276a18; reason recorded, screen stays off (D-158) |
| [02-docs-pass](steps/phase-31/02-docs-pass.md) | done | b82efba |
| [03-release-0-4](steps/phase-31/03-release-0-4.md) | done | 31827ef |
| [04-phase31-gate](steps/phase-31/04-phase31-gate.md) | done | gate PASS; gates 5, 8-30 fresh |
