# 01 — What the board reader leaves out

**Goal:** a report says when the file holds copper on a checked net that the reader does not know, instead of measuring without it.

**To do**
- 57/03 found `addsublayer` by chance. Go through the items KiCad 10 writes on copper and compare with skewgate/board/load.py: graphics on a
  copper layer that carry a net (gr_line, gr_arc, gr_poly, gr_rect, gr_circle, gr_curve), copper graphics inside footprints, custom pad
  shapes (`primitives`), drill offsets (`offset`), pads kept only on used layers, back-drilled vias (`backdrill`), pad stacks.
- Count each on the public boards, and how often it is on a net of a group.
- For what stays unread and touches a group net: one line under "not checked" with the kind, the count and the nets.

**Done when:** table in docs/triage/blind-runs.md; tests; findings of the nine boards unchanged; pushed.

**Out of scope:** reading them (step 02).
