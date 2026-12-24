# Phase 45 — Sound input

## Handoff notes

### 01-stale-fills — done (625fd0b)
- What exists: checks/t1/stale_fill.py `stale_fill`; board/samples.py `track_points`, `arc_points` (moved from checks/t2/reference.py); none on the five boards; tests/data/four_layer.kicad_pcb had a fill over a foreign via and pad, corrected
- Next step will use: constraints/init.py `layer_roles`, `PLANE_COVER`, `NET_COVER`; board/model.py `Zone.fills`
- Run: uv run pytest -q tests/test_stale_fill.py
- Decision: D-207
- Open/problem: a fill that became too small because copper went away is not seen

## Phase 45 — Sound input

| Step | State | Commit |
| --- | --- | --- |
| [01-stale-fills](steps/phase-45/01-stale-fills.md) | done | 625fd0b |
| [02-planes-in-init](steps/phase-45/02-planes-in-init.md) | done | 8adb37e |
| [03-broadside-under-mask](steps/phase-45/03-broadside-under-mask.md) | done | fefb3c3 |
| [04-phase45-gate](steps/phase-45/04-phase45-gate.md) | done | ef096be |
