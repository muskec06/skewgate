# 01 — Copper of two nets that touches

**Goal:** a file that KiCad's DRC cannot read is screened for shorts.

**To do**
- On IPC-2581 files kicad.drc is skipped, and no own check says that a track of one net runs into a pad, via or track of another.
- t1.short: pairs of items of different nets on one layer whose copper overlaps (tracks, arcs, vias, pads; fills are t1.stale_fill's), one
  finding per pair of nets and place. Shapes as board/graph.py has them; where the reader knows a pad only roughly, no finding.
- Nets that a net tie joins on purpose are left out. On KiCad files it runs too, so that it can be compared with the DRC's shorting_items.

**Done when:** tests (each pair of kinds, a gap of 0.01 mm, net tie, turned and round pads); none on the nine boards that KiCad does not name;
T1 under 10 s; pushed.

**Out of scope:** clearances; fills.
