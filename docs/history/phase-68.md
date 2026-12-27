# Phase 68 — Faster on large boards

## Handoff notes

### 02-slowest-checks — done (6ee5ea8)
- What exists: shorts.py `_Depths`, `_boxes`; planes.py `Planes.over` with sorted points from `MANY` areas on; graph.py `inside`, `nearest_edge` take `Floats | Edges`; tests in tests/test_joints.py
- Next step will use: scripts/run_gates.py, scripts/gate_alone.py, scripts/shared_runs.py; evals/gate_runs.json (alone 700 s, gates 45, 46, 64-67, 19)
- Run: uv run pytest -q tests/test_joints.py
- Decision: D-288
- Open/problem: CPU s before -> after (the machine is noisy): t1.short 4.5 -> 2.5, 3.2 -> 1.3, 2.0 -> 1.0 (testcase1, 5, 6); t1.open_net 4.1 -> 2.1, t1.stale_fill 2.4 -> 1.6 (sdrgen2). Left alone: t2.impedance 4-6 s on flyby-fixture, all in the field solver; loading a file now takes longer than any check (up to 4 s)

### 01-joins-faster — done (799785d)
- What exists: graph.py `Edges` (`near`, `beside`, blocks), `_overlap`, `on_area`, `_zone_joints`, `touching_pairs(items, zones=True)`; track_stub.py `_held`; tests/test_joints.py
- Next step will use: own time per check without kicad.drc: t1.short, t1.stale_fill, t2.reference_plane, t2.impedance take 1-6 s each on the largest; `board/shorts.py` `_parts`, `_overlaps`; `board/foreign.py`; `board/planes.py`
- Run: uv run pytest -q tests/test_joints.py
- Decision: D-287 (edges in blocks, one table per zone)
- Open/problem: CPU time on 224 files, all answers the same: pairs 396 -> 106 s, islands 119 -> 77 s (not halved: thousands of small fills), track stubs 556 -> 189 s, via stubs 393 -> 30 s

## Phase 68 — Faster on large boards

| Step | State | Commit |
| --- | --- | --- |
| [01-joins-faster](steps/phase-68/01-joins-faster.md) | done | 799785d |
| [02-slowest-checks](steps/phase-68/02-slowest-checks.md) | done | 6ee5ea8 |
| [03-shorter-gate-chain](steps/phase-68/03-shorter-gate-chain.md) | done | a0270ba |
| [04-release-0240](steps/phase-68/04-release-0240.md) | done | 6b6dc39 |
| [05-phase68-gate](steps/phase-68/05-phase68-gate.md) | done | cda3779 |
