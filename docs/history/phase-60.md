# Phase 60 — Everyday use with other tools

## Handoff notes

### 01-ipc-speed — done (4061cad)
- What exists: load.py `load_board` rests the garbage collector; ipc2581.py corners as pairs (`xy`, `_arc_mid`, `_curve`), pads and holes by index; foreign.py `Places`
- Next step will use: `Board.layer_aliases`; report/text, page and pull request writers; pipeline.py note "layers here and in the file"
- Run: uv run pytest -q tests/test_ipc_shapes.py
- Decision: none; models equal on 36 public files, times in docs/triage/blind-runs.md

## Phase 60 — Everyday use with other tools

| Step | State | Commit |
| --- | --- | --- |
| [01-ipc-speed](steps/phase-60/01-ipc-speed.md) | done | 4061cad |
| [02-names-of-the-file](steps/phase-60/02-names-of-the-file.md) | done | b13d91b |
| [03-functions-from-the-package-file](steps/phase-60/03-functions-from-the-package-file.md) | done | 7333cfc |
| [04-phase60-gate](steps/phase-60/04-phase60-gate.md) | done | HASH |
