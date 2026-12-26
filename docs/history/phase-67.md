# Phase 67 — Nothing left unread

## Handoff notes

### 01-joins-faster — done (799785d)
- What exists: graph.py `Edges` (`near`, `beside`, blocks), `_overlap`, `on_area`, `_zone_joints`, `touching_pairs(items, zones=True)`; track_stub.py `_held`; tests/test_joints.py
- Next step will use: own time per check without kicad.drc: t1.short, t1.stale_fill, t2.reference_plane, t2.impedance take 1-6 s each on the largest; `board/shorts.py` `_parts`, `_overlaps`; `board/foreign.py`; `board/planes.py`
- Run: uv run pytest -q tests/test_joints.py
- Decision: D-287 (edges in blocks, one table per zone)
- Open/problem: CPU time on 224 files, all answers the same: pairs 396 -> 106 s, islands 119 -> 77 s (not halved: thousands of small fills), track stubs 556 -> 189 s, via stubs 393 -> 30 s

### 05-phase67-gate — done (b5bfe11)
- What exists: scripts/gate_phase67.py (`padstacks`, `back_drills`, `loose_copper`) -> evals/phase67_gate.json PASS; phase-68 step files; phase report
- Next step will use: docs/steps/phase-68/01-joins-faster.md; board/graph.py `touches`, `_touch`, `zones_overlap`, `inside`, `_ring_dist`
- Run: python3 scripts/run_gates.py 67
- Decision: D-286 (phase 68)
- Open/problem: the gate chain took 29.6 of 30 min; no further gate fits before 68/03

### 04-release-0230 — done (341cd78)
- What exists: version 0.23.0 in pyproject.toml, CHANGELOG, review.md, golden files; tests/data/findings-0.22.0.json (run with the code of 5fa863f)
- Next step will use: scripts/gate_phase66.py as the pattern (`copper_place`, `drawn_pads`), scripts/run_gates.py `EARLY`; commits of this phase in docs/reports/2026-12-26-phase-67-interim.md
- Run: uv run pytest -q tests/test_findings_diff.py
- Open/problem: the gate chain took 26.0 of 30 min in phase 66; the old/new comparison of 66/01 was repeated with separate code (b45b357 to 0afb32c): all 2253 findings the same

### 03-copper-without-a-net — done (73950ce)
- What exists: model.py `Drawing`, `Board.drawings`; graphics.py `part_graphics`; shorts.py `_loose_board`, `_through`, `Short.through`, `Short.jumper`; tests/test_loose_copper.py
- Next step will use: pyproject version, CHANGELOG, tests/data/findings-0.22.0.json (code of 0.22.0 is commit 5fa863f)
- Run: uv run pytest -q tests/test_loose_copper.py
- Decision: D-285 (copper without a net in t1.short)
- Open/problem: text and curves on copper are not read. The old/new tier 2 comparisons of 66/01, 67/01 and 67/02 ran new code twice (`python -c` in the repository takes its own package first); done again against 0afb32c: the nine boards are the same but for four via_stub messages and butterstick's four new warnings

### 02-back-drills — done (23ff4d2)
- What exists: model.py `Via.cut`, `Pad.cut`; rings.py `bored`; graphics.py `back_drills`; ipc2581.py `_back_specs`, `_back_drills`; graph.py `Item.cut`; checks/t1/back_drill.py; tests/test_back_drill.py
- Next step will use: graph.py `net_items`, `touches`; shorts.py `_parts`; graphics.py `copper_graphics`, `unread`
- Run: uv run pytest -q tests/test_back_drill.py
- Decision: D-284 (what a back drill cuts; new check t1.back_drill)
- Open/problem: an IPC-2581 back drill on a drill layer of its own is read by its span, not seen in a real file; no depth tolerance

## Phase 67 — Nothing left unread

| Step | State | Commit |
| --- | --- | --- |
| [01-padstacks](steps/phase-67/01-padstacks.md) | done | 8530092 |
| [02-back-drills](steps/phase-67/02-back-drills.md) | done | 23ff4d2 |
| [03-copper-without-a-net](steps/phase-67/03-copper-without-a-net.md) | done | 73950ce |
| [04-release-0230](steps/phase-67/04-release-0230.md) | done | 341cd78 |
| [05-phase67-gate](steps/phase-67/05-phase67-gate.md) | done | b5bfe11 |
