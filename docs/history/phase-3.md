# Phase 3 — T2 checks (history)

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
