# Phase 66 — Copper where the file has it

## Handoff notes

### 01-padstacks — done (8530092)
- What exists: model.py `PadShape`, `Pad.stack`, `Pad.on(layer)`; graph.py `_pad_item`, `Item.stack`; load.py `_per_layer`, `_pad_shape`; ipc2581.py `_pad` (stack per layer); tests/test_padstacks.py
- Next step will use: load.py `_via`; graphics.py `unread` (backdrill note); checks/t2/via_stub.py; `Via.rings`, `Via.diameter`. kicad-cli 10 keeps `(backdrill (size d) (layers "B.Cu" "In2.Cu"))` and `(tertiary_drill ...)` in a via
- Run: uv run pytest -q tests/test_padstacks.py
- Decision: D-283 (copper per layer)
- Open/problem: trapezoid pads are of unknown shape (counted in the note of t1.short); the plots show a back-drilled via with its full ring

### 04-phase66-gate — done (b9d8648)
- What exists: scripts/gate_phase66.py (`copper_place`, `drawn_pads`) -> evals/phase66_gate.json PASS; phase-67 step files; phase report
- Next step will use: docs/steps/phase-67/01-padstacks.md; board/graphics.py `unread`; board/load.py `_via`, `_footprint`; `Item.on`, `rings`
- Run: python3 scripts/run_gates.py 66
- Decision: D-282 (phase 67)
- Open/problem: KiCad padstacks and back drills are named as unread in the report

### 03-release-0220 — done (5fa863f)
- What exists: version 0.22.0, CHANGELOG, tests/data/findings-0.21.0.json (code of 0.21.0, flyby-fixture, tier 2)
- Next step will use: scripts/gate_phase65.py as the pattern (`shorts_found`, `_written`); run_gates.py EARLY; board/graph.py `Item.on`; keep out/shared-runs (D-275)
- Run: uv run pytest -q -m package
- Decision: none; not published (D-093)

### 02-drawn-pads-in-shorts — done (5d342dd)
- What exists: board/shorts.py `_pad_shapes`, `_shape_parts`, `_inside`; model.py `Zone.part`, `Pad.chamfers`, `Pad.corner_ratio` of a custom pad's anchor; load.py `_chamfers`; ipc2581.py `_chamfered`
- Next step will use: skewgate/__init__.py version, CHANGELOG "Unreleased", tests/data/findings-0.21.0.json (written by the code of b45b357)
- Run: uv run pytest -q tests/test_short.py
- Decision: D-281 (drawn pads by their outline)
- Open/problem: 56 pads of testcase 5 stay left out (negative plane); copper without a net is not looked at

### 01-shifted-pads-and-rings — done (1e7810d)
- What exists: board/graph.py `Item.on(layer)`, `Item.middle`, `Item.rings`; model.py `Pad.middle`, `Via.diameter(layer)`; used by foreign.py, slots.py, return_via.py, length.py, track_stub.py, shorts.py; tests/test_copper_place.py
- Next step will use: board/shorts.py `_pad_part`, `_parts`; zones with `drawn` (graphics.py `drawn_pad`, ipc2581.py); scratchpad list of public files
- Run: uv run pytest -q tests/test_copper_place.py
- Decision: D-280 (one picture of the copper for all checks)
- Open/problem: t2.via_stub counts a through pad on all its layers as used; KiCad padstacks (own shape per layer) are read with one shape

## Phase 66 — Copper where the file has it

| Step | State | Commit |
| --- | --- | --- |
| [01-shifted-pads-and-rings](steps/phase-66/01-shifted-pads-and-rings.md) | done | 1e7810d |
| [02-drawn-pads-in-shorts](steps/phase-66/02-drawn-pads-in-shorts.md) | done | 5d342dd |
| [03-release-0220](steps/phase-66/03-release-0220.md) | done | 5fa863f |
| [04-phase66-gate](steps/phase-66/04-phase66-gate.md) | done | b9d8648 |
