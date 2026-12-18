# Phase 19 history

## Phase 19 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-openems-repeatable](../steps/phase-19/01-openems-repeatable.md) | done | 6/6 runs 80.9781 ohm (3 under load) |
| [02-cache-in-watch](../steps/phase-19/02-cache-in-watch.md) | done | watch tier 3 from cache; 30-day cleanup |
| [03-release-0-3](../steps/phase-19/03-release-0-3.md) | done | 0.3.0 |
| [04-phase19-gate](../steps/phase-19/04-phase19-gate.md) | done | a6ebf39 |

## Handoff notes

### 01-openems-repeatable — done (8edbc16)
- What exists: skewgate/sim/openems.py (END_CRITERIA 1e-6, SETTLED 3e-5, settled_length; run cuts probes there), sim/cache.py REVISION 2 in the key, tests/test_openems.py test_settled_length_ignores_how_far_the_run_went, docs/t3.md "Repeatability of openEMS values"
- Next step will use: skewgate/watch.py (watch), skewgate/sim/cache.py (set_cache_dir, load, store), skewgate/cli.py (check --no-cache pattern)
- Run: uv run pytest -q -m slow tests/test_openems.py
- Decision: D-106 (cause was the wall-clock end check, not threads; no --numThreads)
- Open/problem: openEMS sections take about 1.8x longer (artix DDR3 line 60 -> 100 s); artix value 80.86 -> 80.98 ohm

### 02-cache-in-watch — done (4f4d083)
- What exists: skewgate/watch.py (watch(..., use_cache) wraps _loop; prints the t3.field_solve note after the changes), cli watch --no-cache, skewgate/sim/cache.py (prune, MAX_AGE_DAYS 30, utime on hit), field_solve calls cache.prune(), tests/test_t3_cache.py (watch, prune)
- Next step will use: pyproject.toml version, CHANGELOG.md Unreleased, tests/data/golden/* (version string), docs/review.md, docs/workflows.md
- Run: uv run pytest -q tests/test_t3_cache.py
- Decision: D-107
- Open/problem: none

### 03-release-0-3 — done (a908bd5)
- What exists: pyproject 0.3.0, CHANGELOG "0.3.0 — 2026-12-18" (Unreleased now empty), goldens with 0.3.0, docs/review.md (cache rerun, watch diff), scripts/gate_phase17.py release() accepts >= 0.2.0
- Next step will use: scripts/gate_phase18.py as template (t3_cache, watch_diff), scripts/gate_phase17.py release(), skewgate/sim/openems.py (settled_length), skewgate/watch.py (use_cache), skewgate/sim/cache.py (prune)
- Run: uv run pytest -q -m package
- Decision: D-108
- Open/problem: none

### 04-phase19-gate — done (a6ebf39)
- What exists: scripts/gate_phase19.py -> evals/phase19_gate.json (5 uncached artix T3 runs identical, 428-447 s; cache/watch tests; release 0.3.0; gates 5/8-18 fresh), report docs/reports/2026-12-18-phase-19-phase-end.md, docs/steps/phase-20/01-04
- Next step will use: skewgate/report/model.py (Report, CheckRun), skewgate/report/write.py (summary), skewgate/report/html.py (render_html), skewgate/sim/select.py + checks/t3/field_solve.py (budget choice), tests/data/golden/*
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 17 18 19 (about 55 min)
- Decision: D-109 (phase 20 = Transparency)
- Open/problem: none for the owner
