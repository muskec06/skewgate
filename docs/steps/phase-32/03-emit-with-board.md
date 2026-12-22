# 03 — Pack limits in the emitted KiCad and Altium rules

**Goal:** `constraints emit-kicad` and `emit-altium` can write limits that packs derive from net names.
Today they do not read the board: artix-dc-scm gives 0 rules.

**To do**
- Option `--board FILE` for both: resolve the packs against the board first (constraints/packs.py `resolve`).
- Without it the output line names the packs whose groups are missing.
- docs/workflows.md and its test; goldens unchanged without `--board`.

**Done when:** tests pass; the emitted file of a committed board is accepted by `kicad-cli pcb drc`; pushed.

**Out of scope:** new rule kinds in either format.
