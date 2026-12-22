# Phase 28 history

## Handoff notes

### 01-tc-pair-names — done (27daacd)
- What exists: skewgate/constraints/pairs.py (PAIR_SUFFIXES, pair_names, find_pair, is_net_or_pair, complement, same_pair), used by packs, init, t1.skew, spacing, crosstalk, sim/select, eval/seed
- Next step will use: rules/ddr4.yaml and ddr3.yaml dqs_pair templates, packs.resolve/derive_groups, ConstraintSet (schema.py) for the topology choice, docs/triage/data-center-dram-tester.yaml (16 clock_lag rows)
- Run: uv run pytest -q tests/test_skew.py
- Decision: D-145
- Open/problem: ddr3-family pack regexes match only `_P`/`_N`; no committed board uses `_T`/`_C`, proven on a builder board

## Phase 28 — DIMM and naming

| Step | State | Commit |
| --- | --- | --- |
| [01-tc-pair-names](steps/phase-28/01-tc-pair-names.md) | done | `_T`/`_C` judged as `_P`/`_N`; board findings unchanged |
| [02-dimm-windows](steps/phase-28/02-dimm-windows.md) | done | `topology: dimm`; ddr4 +/-150 ps at the socket; 16 findings re-triaged true |
| [03-zynq-verdicts](steps/phase-28/03-zynq-verdicts.md) | done | length fix (overlapping arcs); 14 findings: 6 true, 8 undecided with the reason |
| [04-phase28-gate](steps/phase-28/04-phase28-gate.md) | done | gate PASS; gates 5, 8-27 fresh; kicad.drc to tier 2 |
