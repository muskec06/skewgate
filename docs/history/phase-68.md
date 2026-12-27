# Phase 68 — Faster on large boards

## Handoff notes

### 05-phase68-gate — done (cda3779)
- What exists: scripts/gate_phase68.py (`joins`, `pairs`, `speed`) -> evals/phase68_gate.json PASS; phase-69 step files; phase report
- Next step will use: docs/steps/phase-69/01-pads-that-meet.md; board/graph.py `_touch`, `in_pad`, `pad_corners`, `_overlap`; gate_phase68.py `_plain` keeps the order of two pads and can lose that afterwards
- Run: python3 scripts/run_gates.py 68
- Decision: D-290 (phase 69)
- Open/problem: `touches` of two pads depends on their order and can join pads 0.46 mm apart (older than this phase); no net of the nine boards depends on it, nets of 15 public files do

### 04-release-0240 — done (6b6dc39)
- What exists: version 0.24.0 in pyproject.toml, CHANGELOG, review.md, golden files; tests/data/findings-0.23.0.json (run with the code of b5bfe11)
- Next step will use: scripts/gate_phase67.py as the pattern (`padstacks`, `back_drills`, `loose_copper`), scripts/run_gates.py `EARLY` (9 entries at most: add 68, drop the oldest of the newest gates); commits of this phase in docs/reports/2026-12-26-phase-68-interim.md
- Run: uv run pytest -q tests/test_findings_diff.py
- Open/problem: reading a file takes longer than any check (214 of 463 s over 247 files): candidate for phase 69

### 03-shorter-gate-chain — done (a0270ba)
- What exists: scripts/shared_runs.py (`sources`, `source_state`, `project_state`, `_alone`), scripts/run_gates.py `waiting`, gate_phase57.py `Loaded` (reads a board when a part first asks for it), gate_alone.py `reader_and_tier2`
- Next step will use: phase-67/04 as the pattern; tests/data/findings-0.23.0.json by the code of 0.23.0
- Run: python3 scripts/run_gates.py 5 $(seq 8 67)
- Decision: D-289
- Open/problem: wall time of gates 5 and 8-67: 27.1 min before, 24.8 with nothing stored, 21.8 when the files of the openEMS solver did not change (its 208 s are taken again only then). No part, case or limit changed; 10,548 gate values are the same. Never import numpy before skewgate in scripts/: one solve took 13 min instead of 30 s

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
