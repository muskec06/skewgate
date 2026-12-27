# 01 — Pads that meet

**Goal:** two pads of a net are joined when their copper meets, and only then, whichever of them is asked first.

**To do**
- board/graph.py `_touch` holds the middle of one pad against the other grown by the first one's longer half side. The answer depends on the
  order, and pads 0.46 mm apart can count as joined, which hides an open net. Found by gate 68: 89 of 227 public files have such pairs, on
  15 of them the joined pads of a net depend on it.
- Use the shapes (`pad_corners`, `_overlap`, round pads); keep a rule for pads whose angle is not known.
- Compare t1.open_net on those 15 files before and after with the unconnected items of kicad-cli's DRC. Explain every changed finding.
- Look at the other rules of `_touch` for answers that depend on the order; test each kind of pair both ways.

**Done when:** `touches(a, b) == touches(b, a)` on the nine boards and in tests; changed findings agree with KiCad; pushed.

**Out of scope:** the dog-bone rule for vias beside balls (D-058); speed.
