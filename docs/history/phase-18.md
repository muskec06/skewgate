# Phase 18 history

## Phase 18 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-shared-net-items](../steps/phase-18/01-shared-net-items.md) | done | DDR4 T3 field_solve 23.5 -> 3.0 s |
| [02-findings-cache](../steps/phase-18/02-findings-cache.md) | done | artix T3 rerun 254 -> 10 s from cache |
| [03-diff-in-watch](../steps/phase-18/03-diff-in-watch.md) | done | watch prints changes after run 1 |
| [04-phase18-gate](../steps/phase-18/04-phase18-gate.md) | done | 3140938 |

## Handoff notes

### 01-shared-net-items — done (5b0a14e)
- What exists: checks/t2/return_via.py and sim/select.py via_stub_candidates pass shared net_items + StackupDelays to via_stubs; no other per-net net_items/StackupDelays in skewgate/ loops (grep); evals/runtimes.json rerun
- Next step will use: skewgate/checks/t3/field_solve.py (_solve_own, _pool, section results), skewgate/sim/select.py (Section), skewgate/cli.py check
- Run: uv run skewgate check boards/data-center-dram-tester/data-center-rdimm-ddr4-tester.kicad_pcb --tier 3 --constraints boards/data-center-dram-tester/constraints.yaml
- Decision: none; tier-3 findings identical on butterstick, DDR4, HDI; artix identical except one openEMS value (see open items)
- Open/problem: openEMS 0.3 % spread under load

### 02-findings-cache — done (aff1e80)
- What exists: skewgate/sim/cache.py (set_cache_dir, section_key, load, store), field_solve.py reuses cached section findings, cli check --no-cache, tests/test_t3_cache.py, docs/t3.md "Cache of section results"
- Next step will use: skewgate/cli.py watch, skewgate/report/diff.py (diff_reports, FindingsDiff.lines)
- Run: uv run pytest -q tests/test_t3_cache.py
- Decision: D-104 (cache under <out>/cache/t3, CLI only)
- Open/problem: artix T3 rerun 10.2 s (was 254 s), findings identical except timings

### 03-diff-in-watch — done (c66e2ad)
- What exists: skewgate/watch.py (_changes; watch(..., full=False) keeps the previous good Report), cli watch --full, tests/test_watch.py (new/gone/changed, unchanged save, --full), docs/workflows.md
- Next step will use: scripts/gate_phase17.py as template, tests/test_t3_cache.py, tests/test_watch.py, evals/runtimes.json, scripts/run_gates.py
- Run: uv run pytest -q tests/test_watch.py
- Decision: none (a failed run keeps the last good report as the base)
- Open/problem: none
