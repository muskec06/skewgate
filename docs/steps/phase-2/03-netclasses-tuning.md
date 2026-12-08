# 03 — Net classes and tuning profiles

**Goal:** Net classes and time-domain tuning profiles from constraints, as a reviewable patch to `.kicad_pro`.

**To do**
- `skewgate/constraints/kicad_pro.py`: compute net classes, net-class patterns and tuning profiles (KiCad 10 time-domain tuning: delay per layer from the stackup) from constraints.yaml.
- Output is a JSON patch file plus a diff summary; skewgate never edits the user's `.kicad_pro` in place unless `--apply` is given, and then keeps a `.bak`.
- Delay-per-layer values reuse `skewgate/board/delay.py` (phase 1); cite the formula source.
- Round trip: apply the patch to a copy of a test `.kicad_pro`, read it back with the board reader, net classes match.

**Done when:** tests green; check clean; pushed.

**Out of scope:** rule packs, editing copper or the .kicad_pcb.
