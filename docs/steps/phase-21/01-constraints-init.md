# 01 — `skewgate constraints init`: a constraints skeleton from the board

**Goal:** A new board gets a working constraints.yaml in one command instead of writing it by hand.

**To do**
- `skewgate constraints init <board> [--pack ddr3|ddr4|artix7 ...] --out constraints.yaml`: board name, layers from the stackup (role plane where a single net's zone covers most of the layer), the packs whose lane templates match net names, endpoints from the footprints those nets connect.
- Every generated value cites its source (pack entry or "skewgate init, from the board file: check"); values it guessed are `verified: false`; refuses to overwrite without `--force`.
- Prints what it could not decide (e.g. no FPGA XDC, lanes without a strobe), one line each.
- Tests: init on the four committed boards gives a file that validates; on artix-dc-scm and the DDR4 tester the T1 findings match the committed constraints' groups by name where both define them.

**Done when:** tests pass; docs/constraints.md section; pushed.

**Out of scope:** editing an existing constraints.yaml; new rule packs.
