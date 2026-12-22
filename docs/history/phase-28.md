# Phase 28 — history

## Handoff notes

### 01-tc-pair-names — done (27daacd)
- What exists: skewgate/constraints/pairs.py (PAIR_SUFFIXES, pair_names, find_pair, is_net_or_pair, complement, same_pair), used by packs, init, t1.skew, spacing, crosstalk, sim/select, eval/seed
- Next step will use: rules/ddr4.yaml and ddr3.yaml dqs_pair templates, packs.resolve/derive_groups, ConstraintSet (schema.py) for the topology choice, docs/triage/data-center-dram-tester.yaml (16 clock_lag rows)
- Run: uv run pytest -q tests/test_skew.py
- Decision: D-145
- Open/problem: ddr3-family pack regexes match only `_P`/`_N`; no committed board uses `_T`/`_C`, proven on a builder board
