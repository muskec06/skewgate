# 02 — Outer-layer broadside solve

**Goal:** Broadside pairs where one strip sits on an outer layer (microstrip over a stripline) are solved instead of skipped (D-066 left them out).

**To do**
- sim/coupled.py: `_grid` with `sep` and no `top` plane (lid at 8 h above the upper strip, as for microstrip).
- select.coupled_line_from_board: outer-layer broadside returns a CoupledLine.
- Validate: limit cases (sep -> large gives Kb -> 0; wide strips approach the plate value with one plane).

**Done when:** tests green; gate 5 still PASS; pushed.

**Out of scope:** solder mask layer; three-strip coupling.
