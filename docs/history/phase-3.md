# Phase 3 — T2 checks (archived)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-layer-role-reference](steps/phase-3/01-layer-role-reference.md) | done | 544f1f5 |
| [02-via-stub](steps/phase-3/02-via-stub.md) | done | 9f47713 |
| [03-crosstalk-screen](steps/phase-3/03-crosstalk-screen.md) | done | 2860ba7 |
| [04-decoupling-count](steps/phase-3/04-decoupling-count.md) | done | bae921d |
| [05-fpga-pins-xdc](steps/phase-3/05-fpga-pins-xdc.md) | done | 3bbe160 |
| [06-phase3-gate](steps/phase-3/06-phase3-gate.md) | done | aa6c3ee |

## Old handoff notes


### 01-layer-role-reference — done (544f1f5)
- What exists: skewgate/checks/t2/reference.py (`t2.layer_role`, `t2.reference_plane`), schema `LayerRole` (`spec.layers`), `Group.reference`, tests/fixtures/constraints/plane.yaml, `TIER2` in tests/fixtures/expected.py, `graph.in_polygon` now public
- Next step will use: `build_length_graph` / `net_items` + `touches` for layers used at a via, `StackupDelays.via_length` for stub length, `TIER2` for new fixtures
- Run: uv run pytest -q tests/test_reference.py
- Decision: D-030 (adjacent-layer outline reference, 0.1 mm sampling)
- Open/problem: arcs not sampled; antipads/fills not modelled (stated in the summary note)

### 02-via-stub — done (9f47713)
- What exists: skewgate/checks/t2/via_stub.py (`via_stubs(board, net)`, `t2.via_stub`), `Group.max_stub`, fixture `via_stub` (6 layers) + tests/fixtures/constraints/stub.yaml, TIER1/TIER2 entries
- Next step will use: `parallel_overlap` and the grid in checks/t1/spacing.py, `StackupDelays` (heights, eps), group fields for rise time / max crosstalk to add to schema
- Run: uv run pytest -q tests/test_via_stub.py
- Decision: D-031 (stub definition, backdrill not modelled)
- Open/problem: gates 0-2 still pass with the new fixture

### 03-crosstalk-screen — done (2860ba7)
- What exists: skewgate/checks/t2/crosstalk.py (`crosstalk_pairs`, `Coupling.estimate_pct`, `t2.crosstalk`), `Group.rise_time`/`max_crosstalk`, tests/fixtures/constraints/xtalk.yaml
- Next step will use: `Board.footprints`/`Pad.net`, board reader (add footprint `value`), registry `@check`, `TIER2` for the new `decoupling` fixture
- Run: uv run pytest -q tests/test_crosstalk.py
- Decision: D-032 (K/(1+(D/H)^2) upper bound, saturation length from rise time)
- Open/problem: arcs not included; H is center-to-center distance to the nearest copper layer

### 04-decoupling-count — done (bae921d)
- What exists: skewgate/checks/t2/decoupling.py (`capacitors(board, rule, net)`, `t2.decoupling`), schema `DecouplingRule` + `farads()`, `Footprint.value` (reader + builder `.value()`), fixture `decoupling` + constraints/decoupling.yaml
- Next step will use: `Board.footprints`/`Pad.pin_function`, constraints for the FPGA refdes, new reader for .xdc in skewgate/board/
- Run: uv run pytest -q tests/test_decoupling.py
- Decision: D-033 (nearest-device assignment, far caps not counted)
- Open/problem: interim report docs/reports/2026-12-08-phase-3-interim.md written
