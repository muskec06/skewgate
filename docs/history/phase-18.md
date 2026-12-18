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
