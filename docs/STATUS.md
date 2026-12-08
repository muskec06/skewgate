# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-2/01-constraints-schema
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-1-phase-end.md
**Finished phases:** 0, 1

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | active |
| 3 | T2 checks | 6 | pending |
| 4 | Reference board | 4 | pending |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 2 — Constraint compiler

| Step | State | Commit |
| --- | --- | --- |
| [01-constraints-schema](steps/phase-2/01-constraints-schema.md) | pending | |
| [02-dru-emitter](steps/phase-2/02-dru-emitter.md) | pending | |
| [03-netclasses-tuning](steps/phase-2/03-netclasses-tuning.md) | pending | |
| [04-rule-packs](steps/phase-2/04-rule-packs.md) | pending | |
| [05-phase2-gate](steps/phase-2/05-phase2-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 06-phase1-gate — done (99d6867)
- What exists: scripts/gate_phase1.py (tier 1 on all fixtures vs expectations, T1 timing, evals/phase1_gate.json), tests/fixtures/expected.py (`TIER1`, `CONSTRAINTS` per fixture), tests/fixtures/constraints/base.yaml, tests/test_gate_phase1.py, docs/steps/phase-3/*
- Next step will use: skewgate/constraints/groups.py and spacing.py are the phase-1 formats to replace; fixtures' YAML in tests/fixtures/constraints/ must keep giving TIER1
- Run: uv run python scripts/gate_phase1.py
- Decision: gate compares only skewgate's own t1.* findings; kicad.* depend on the installed KiCad
- Open/problem: T1 on the 5,000-segment board 0.2 s without kicad-cli; DRC time unknown

### 05-spacing — done (2f85c9e)
- What exists: skewgate/constraints/spacing.py (`SpacingRule`, `spacing_rules`), skewgate/checks/t1/spacing.py (`t1.parallel_spacing`, `parallel_overlap`, `same_diff_pair`), spacing rule added to tests/fixtures/constraints/bus.yaml
- Next step will use: tests/fixtures/constraints/bus.yaml for every fixture; all tier-1 checks register via skewgate/checks/t1/__init__.py
- Run: uv run pytest -q tests/test_spacing.py
- Decision: D-025 (rule covers pair if either net matches; strictest wins; _P/_N exempt)
- Open/problem: arcs not screened; 5,000 segments in 0.16 s

### 04-skew-groups — done (6d5df3f)
- What exists: skewgate/constraints/groups.py (`DelayGroup`, `delay_groups(constraints)`), skewgate/checks/t1/skew.py (`t1.skew` incl. `t1.pair_skew` findings, `t1.delay_range`, `best_window`), tests/fixtures/constraints/bus.yaml, `check[F]` decorator keeps the function type
- Next step will use: constraints read from `constraints.data[...]` with a pydantic model and `ConstraintsError` (same pattern as groups.py); `Finding.source` from the constraint entry
- Run: uv run skewgate check <board> --tier 1 --constraints tests/fixtures/constraints/bus.yaml
- Decision: D-024 (best-window skew, _P/_N pairs)
- Open/problem: package delay not included (noted in each message); multi-pad nets use total routed delay
