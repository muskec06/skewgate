# Phase 58 — What the reader leaves out

## Handoff notes

### 02-read-them — done (7e7019d)
- What exists: graphics.py `drawn_pad`, `pad_zones`; graph.py `pad_corners`, `zones_overlap` (common edge); `Zone.drawn`
- Next step will use: tests/test_reader_equivalence.py; board/ipc2581.py; `kicad-cli pcb export ipc2581`
- Run: uv run pytest -q tests/test_board_graphics.py tests/test_zone_arrays.py
- Decision: D-256 (custom pads by their shape; joints of pads and fills)
- Checked: open nets of 104 public boards against KiCad: only explained differences left; nine boards here unchanged
- Open/problem: back-drilled vias are named, not subtracted (no board seen has one); findings change: release note needed (0.15.0)

## Phase 58 — What the reader leaves out

| Step | State | Commit |
| --- | --- | --- |
| [01-what-is-not-read](steps/phase-58/01-what-is-not-read.md) | done | 0af9ba5 |
| [02-read-them](steps/phase-58/02-read-them.md) | done | 7e7019d |
| [03-two-readers](steps/phase-58/03-two-readers.md) | done | 6441b2a |
| [03b-release-0150](steps/phase-58/03b-release-0150.md) | done | e1770d0 |
| [04-phase58-gate](steps/phase-58/04-phase58-gate.md) | done | b7d8690 |
