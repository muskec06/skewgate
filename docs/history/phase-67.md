# Phase 67 — Nothing left unread

## Handoff notes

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
