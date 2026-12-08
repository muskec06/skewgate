# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-3/03-crosstalk-screen
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-2-phase-end.md
**Finished phases:** 0, 1, 2

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | active |
| 4 | Reference board | 4 | pending |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 3 — T2 checks

| Step | State | Commit |
| --- | --- | --- |
| [01-layer-role-reference](steps/phase-3/01-layer-role-reference.md) | done | 544f1f5 |
| [02-via-stub](steps/phase-3/02-via-stub.md) | done | 9f47713 |
| [03-crosstalk-screen](steps/phase-3/03-crosstalk-screen.md) | pending | |
| [04-decoupling-count](steps/phase-3/04-decoupling-count.md) | pending | |
| [05-fpga-pins-xdc](steps/phase-3/05-fpga-pins-xdc.md) | pending | |
| [06-phase3-gate](steps/phase-3/06-phase3-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 02-via-stub — done (9f47713)
- What exists: skewgate/checks/t2/via_stub.py (`via_stubs(board, net)`, `t2.via_stub`), `Group.max_stub`, fixture `via_stub` (6 layers) + tests/fixtures/constraints/stub.yaml, TIER1/TIER2 entries
- Next step will use: `parallel_overlap` and the grid in checks/t1/spacing.py, `StackupDelays` (heights, eps), group fields for rise time / max crosstalk to add to schema
- Run: uv run pytest -q tests/test_via_stub.py
- Decision: D-031 (stub definition, backdrill not modelled)
- Open/problem: gates 0-2 still pass with the new fixture

### 01-layer-role-reference — done (544f1f5)
- What exists: skewgate/checks/t2/reference.py (`t2.layer_role`, `t2.reference_plane`), schema `LayerRole` (`spec.layers`), `Group.reference`, tests/fixtures/constraints/plane.yaml, `TIER2` in tests/fixtures/expected.py, `graph.in_polygon` now public
- Next step will use: `build_length_graph` / `net_items` + `touches` for layers used at a via, `StackupDelays.via_length` for stub length, `TIER2` for new fixtures
- Run: uv run pytest -q tests/test_reference.py
- Decision: D-030 (adjacent-layer outline reference, 0.1 mm sampling)
- Open/problem: arcs not sampled; antipads/fills not modelled (stated in the summary note)

### 05-phase2-gate — done (1bf03e4)
- What exists: scripts/gate_phase2.py (validate, tier 1 vs expectations, .kicad_dru, .kicad_pro patch per fixture; pack source check; evals/phase2_gate.json), docs/steps/phase-4/*
- Next step will use: `constraints.spec` (add `layers` roles and group `reference` to schema.py), `Board.zones` outlines, `StackupDelays` neighbours for the reference layer, tests/fixtures/expected.py (add TIER2)
- Run: uv run python scripts/gate_phase2.py
- Decision: none new
- Open/problem: KiCad acceptance of emitted rules skipped (no kicad-cli); phase-4/01 needs the owner's license approval of a reference board
