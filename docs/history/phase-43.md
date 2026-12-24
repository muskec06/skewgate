# Phase 43 — Planes as filled

## Handoff notes

### 04-phase43-gate — done (cf9b3cd)
- What exists: scripts/gate_phase43.py -> evals/phase43_gate.json PASS; phase-44 step files; report docs/reports/2026-12-24-phase-43-phase-end.md
- Next step will use: checks/t2/reference.py `reference_plane`, `Gap.at`, `_neighbours`; board/planes.py `Planes(board, nets).over(points, nets, layers)`; docs/triage/*.yaml reasons of t2.reference_plane
- Run: python3 scripts/run_gates.py 43
- Decision: D-205 (phase 44)
- Open/problem: none

### 03-connectivity-over-fills — done (a230e2e)
- What exists: board/graph.py one item per filled area, `_on_zone` (one table per area), `_along`, `nearest_edge`; checks/t2/return_via.py `_Vias`; KiCad 10 counts 0 unconnected on the five boards with fills, skewgate 0 but for C111.1 on zynq7035-som (0.003 mm overlap, explained in its triage)
- Next step will use: scripts/gate_phase42.py as model; `Planes.over`; eval/seed.py `plane_gap`; compare_triage
- Run: uv run pytest -q tests/test_connectivity.py tests/test_return_via.py
- Decision: none (D-203)
- Open/problem: none

### 02-reference-over-fills — done (b4b62bc)
- What exists: checks/t2/reference.py `_tracks` (arcs too), `_holes`, `_off_plane`, `_gaps`, `Gap`; board/planes.py `voids`, `Hole`, `Planes.distances`, `around`, `joins`; eval/seed.py cuts fills; triage rows for 254 findings on four boards
- Next step will use: board/graph.py `net_items`, `build_graph`; checks/t2/return_via.py `_refs`; `Planes.around`, `Planes.joins`
- Run: uv run pytest -q tests/test_reference.py
- Decision: D-204
- Open/problem: zynq7035-som goes from 0 to 196 findings (107 errors), confirmed on KiCad's own plot; owner may want VDDQ as reference

### 01-read-zone-fills — done (10bd3a7)
- What exists: board/model.py `Fill`, `Zone.fills`; board/planes.py `Planes(board, nets)` with `over(points, nets, layers)`, `contours(zone)`, `FILLED`, `OUTLINES`; board/graph.py `inside` in bands for large outlines
- Next step will use: `Planes.over`; checks/t2/reference.py `reference_plane`; eval/seed.py `plane_gap` (must cut the fills as well)
- Run: uv run pytest -q tests/test_planes.py
- Decision: D-203
- Open/problem: a fill older than the last routing cannot be seen from the file (docs/rules.md says it from 43/02 on)

## Phase 43 — Planes as filled

| Step | State | Commit |
| --- | --- | --- |
| [01-read-zone-fills](steps/phase-43/01-read-zone-fills.md) | done | 10bd3a7 |
| [02-reference-over-fills](steps/phase-43/02-reference-over-fills.md) | done | b4b62bc |
| [03-connectivity-over-fills](steps/phase-43/03-connectivity-over-fills.md) | done | a230e2e |
| [04-phase43-gate](steps/phase-43/04-phase43-gate.md) | done | cf9b3cd |
