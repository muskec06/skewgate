# 03 — Broadside coupling solve

**Goal:** Crosstalk sections between adjacent layers (dz > 0) are solved, not listed as unsupported.

**To do**
- Extend the 2D solver to two strips at different heights between planes (dual stripline); validate against a symmetric case (offset 0 equals the same-layer solve) and a published broadside-coupled stripline value.
- select.coupled_line_from_board builds it from the stackup; field_solve reports it.

**Done when:** slow validation passes; broadside sections solved on the DDR4 board; pushed.

**Out of scope:** via and package coupling.
