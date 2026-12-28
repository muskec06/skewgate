# Phase 73 — The right limits

## Handoff notes

### 01-memory-owner — done (7a4e726)
- What exists: constraints/init.py `_other_controller`, `_bus_maker`, `_bus_controller`; `Family.part` of PolarFire needs the T; tests/test_memory_owner.py; phase 73 opened with five step files
- Next step will use: docs/triage/pack-sources.md, a table like "Processors, second family"
- Run: uv run pytest -q tests/test_memory_owner.py
- Decision: D-304
- Open/problem: init of 247 public files: one changes, the board with the wrong limits. A controller with 200 pads or fewer is not told from a memory that no table of balls knows; the known part is then kept. Boards outside the repo that were looked at before the phase: 14 layers with 7,900 micro and buried vias read and measured (32 nets within 0.16 mm of a walk of our own), LPDDR5 without a pack
