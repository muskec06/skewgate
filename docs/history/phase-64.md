# Phase 64 — How close to the limit

## Handoff notes

### 04-phase64-gate — done (fbb72b7)
- What exists: scripts/gate_phase64.py -> evals/phase64_gate.json PASS; shared_runs.py `source_state`; phase-65 step files; phase report
- Next step will use: docs/steps/phase-65/01-shorts.md; board/graph.py `touches`, `net_items`, `_near_pairs`; checks/t1/stale_fill.py; Board.joins
- Run: python3 scripts/run_gates.py 64
- Decision: D-275 (openEMS result kept), D-276 (phase 65)
- Open/problem: do not delete out/shared-runs before a gate run, stale results are not used and the openEMS one saves 5 min

### 03-release-0200 — done (df92989)
- What exists: version 0.20.0, CHANGELOG, tests/data/findings-0.19.0.json (code of 0.19.0, flyby-fixture)
- Next step will use: scripts/gate_phase63.py as the pattern; report/margins.py; gates took 27.4 of 30 min at phase 63: share more runs
- Run: uv run pytest -q -m package
- Decision: none; not published (D-093)

### 02-margins-tier-2-and-page — done (85f9efe)
- What exists: report/margins.py `up_to`, `between`; margins of impedance, via_stub, return_via, crosstalk; html `_margins`; diff `closer`
- Next step will use: phase-63/03 as the pattern; CHANGELOG "Unreleased"; code of phase-63/03 (0.19.0) for the old report
- Run: uv run pytest -q tests/test_margins.py
- Decision: a row per group and check in the page, a column per check stayed mostly empty; t2.reference_plane has limit 0, so no margin

### 01-margins-of-skew — done (f313e3e)
- What exists: report/model.py `Margin`, `CheckResult.margins`, `Report.margins`; checks/t1/skew.py; report/write.py `margin_line`, `used`
- Next step will use: the same for t2 checks; report/html.py; report/diff.py `FindingsDiff`
- Run: uv run pytest -q tests/test_margins.py
- Decision: D-273

## Phase 64 — How close to the limit

| Step | State | Commit |
| --- | --- | --- |
| [01-margins-of-skew](steps/phase-64/01-margins-of-skew.md) | done | f313e3e |
| [02-margins-tier-2-and-page](steps/phase-64/02-margins-tier-2-and-page.md) | done | 85f9efe |
| [03-release-0200](steps/phase-64/03-release-0200.md) | done | df92989 |
| [04-phase64-gate](steps/phase-64/04-phase64-gate.md) | done | fbb72b7 |
