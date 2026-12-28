# Phase 73 — The right limits

## Handoff notes

### 02-lpddr5-sources — done (30244b5)
- What exists: docs/triage/pack-sources.md "LPDDR5 and DDR5"; step 03 split into 03a and 03b
- Next step will use: that table; constraints/lpballs.py `table`; the balls from the computer module and antmicro/lpddr5-testbed (74 of 74 signal balls agree)
- Run: no code changed
- Decision: D-305
- Open/problem: no open board with a Versal part; the sign of UG863's skew rows is concluded, not quoted: read again in 03a. Altera's tables could be read by eye later

### 01-memory-owner — done (7a4e726)
- What exists: constraints/init.py `_other_controller`, `_bus_maker`, `_bus_controller`; `Family.part` of PolarFire needs the T; tests/test_memory_owner.py; phase 73 opened with five step files
- Next step will use: docs/triage/pack-sources.md, a table like "Processors, second family"
- Run: uv run pytest -q tests/test_memory_owner.py
- Decision: D-304
- Open/problem: init of 247 public files: one changes, the board with the wrong limits. A controller with 200 pads or fewer is not told from a memory that no table of balls knows; the known part is then kept. Boards outside the repo that were looked at before the phase: 14 layers with 7,900 micro and buried vias read and measured (32 nets within 0.16 mm of a walk of our own), LPDDR5 without a pack
