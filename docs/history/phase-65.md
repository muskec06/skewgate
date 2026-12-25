# Phase 65 — Files without a DRC

## Handoff notes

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
