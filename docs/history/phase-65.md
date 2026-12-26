# Phase 65 — Files without a DRC

## Handoff notes

### 04-phase65-gate — done (7332eac)
- What exists: scripts/gate_phase65.py (`shorts_found`) -> evals/phase65_gate.json PASS; phase-66 step files; phase report
- Next step will use: docs/steps/phase-66/01-shifted-pads-and-rings.md; board/graph.py `_net_items`, `touches`; board/foreign.py; board/rings.py; Pad.offset, Pad.rings, Via.rings
- Run: python3 scripts/run_gates.py 65
- Decision: D-279 (phase 66)
- Open/problem: when KiCad opens a file it gives a track that joins no pad of its net the net of the copper it lies on, so its DRC and its export do not show such a short; t1.short on the .kicad_pcb does

### 03-release-0210 — done (a940873)
- What exists: version 0.21.0, CHANGELOG, tests/data/findings-0.20.0.json (code of 0.20.0, flyby-fixture)
- Next step will use: scripts/gate_phase64.py as the pattern; run_gates.py; eval/seed.py for seeded copper; keep out/shared-runs (D-275)
- Run: uv run pytest -q -m package
- Decision: none; not published (D-093)

### 02-shorts-on-public-boards — done (9cba863)
- What exists: board/rings.py `with_rings`; Via.rings, Pad.rings, Pad.offset, Pad.corner_ratio, Board.marks_net_ties; table and items 50-53 in docs/triage/blind-runs.md
- Next step will use: CHANGELOG "Unreleased"; phase-64/03 as the pattern; code of 0.20.0 (fbb72b7) for the old report
- Run: uv run pytest -q tests/test_short.py tests/test_ipc_shapes.py
- Decision: D-278 (edge on edge counts; free pads on which two nets meet; pads of one part on each other are a tie where the file has no word for it)
- Open/problem: pads of a drawn shape are not looked at (6517 of 8111 on testcase 1, the note counts them); the other checks still take a shifted pad at its hole
- Open/problem: kicad-cli did not finish the IPC-2581 export of artix-dc-scm and data-center-dram-tester in 20 min

### 01-shorts — done (632b860)
- What exists: board/shorts.py `shorts(board) -> (list[Short], pads of unknown shape)`; checks/t1/short.py; Pad.free (KiCad pin type free)
- Next step will use: scratchpad list of public boards or a new crawl; kicad-cli pcb drc `shorting_items` and `tracks_crossing` (the latter also counts tracks of zero length, false on zynq7020-som)
- Run: uv run pytest -q tests/test_short.py
- Decision: D-277 (0.01 mm, warning where a net has one pad, net ties and free pins left out)
- Open/problem: copper without a net is not looked at (KiCad names two solder-jumper bridges on butterstick); IPC-2581 marks no net ties

## Phase 65 — Files without a DRC

| Step | State | Commit |
| --- | --- | --- |
| [01-shorts](steps/phase-65/01-shorts.md) | done | 632b860 |
| [02-shorts-on-public-boards](steps/phase-65/02-shorts-on-public-boards.md) | done | 9cba863 |
| [03-release-0210](steps/phase-65/03-release-0210.md) | done | a940873 |
| [04-phase65-gate](steps/phase-65/04-phase65-gate.md) | done | 7332eac |
