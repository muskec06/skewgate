# 01 — openEMS wrapper

**Goal:** Run one openEMS simulation of a net section as a subprocess and read back S-parameters.

**To do**
- `skewgate/sim/openems.py`: write the simulation input (geometry from the board model: trace, reference plane, dielectric from the stackup), run `openEMS` as a subprocess with a timeout, parse its output files. No openEMS Python bindings (CLAUDE.md license rule).
- Find the executable like `find_kicad_cli`; a missing openEMS makes tier-3 checks "skipped", not failed.
- Validate on a straight microstrip against the closed-form impedance in skewgate/board/delay.py (agreement within a stated tolerance).
- Tests that run openEMS carry `slow`; input-file generation is tested without it.

**Done when:** tests green (slow tests skip without openEMS); check clean; pushed.

**Out of scope:** choosing which nets to simulate (next step), full-board 3D models, eye diagrams.
