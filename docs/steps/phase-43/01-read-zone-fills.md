# 01 — Read the zone fills

**Goal:** the board model holds the copper that KiCad filled, not only the outline of each zone.

**Read:** skewgate/board/model.py `Zone`; skewgate/board/load.py `_zone`; skewgate/board/graph.py `inside`

**To do**
- `Zone.fills`: per layer the `filled_polygon` contours of the file, in a compact form (over 300,000 points on one board);
  empty when the file holds none (the two fixtures) or the format has none; IPC-2581 zones already are fills.
- One place answers "is this point over copper of these nets on this layer": fill when stored, else outline.
- A note says for which zones only the outline is known. A stale fill cannot be seen from the file; say so in the docs.
- Measure load time and tier 1 time before and after.

**Done when:** tests for a slot, a hole (KiCad joins it to the contour by a slit) and a zone without fill pass; T1 on the
reference board stays under 10 s; pushed.

**Out of scope:** computing fills; changing findings of any check.
