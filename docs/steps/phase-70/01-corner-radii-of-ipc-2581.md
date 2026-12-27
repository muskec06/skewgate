# 01 — Corner radii of IPC-2581 files

**Goal:** a pad has the corners its IPC-2581 file gives, as it has from a KiCad file.

**To do**
- board/ipc2581.py `_shape` reads width and height of a `RectRound` and drops `radius`; graph.py then takes a quarter of the smaller side.
  94 of 115 public IPC-2581 files have such pads with another radius. Found by gate 69 (`moved`: 7 of 74 pairs of pads judged wrongly).
- Give `Pad.corner_ratio` from `radius`, also for shapes per layer (`PadShape`). Look at the flags of single corners (`upperRight` and so on)
  and at what `RectCham` files say about its corners (`Pad.chamfers`): read what public files use, note what is left.
- Compare every finding of the public files before and after; explain each change. Where a design is there in both forms, the KiCad file and
  the IPC-2581 file must come nearer to each other.

**Done when:** gate 69's `moved` has no pair wrong by the corner; changed findings explained; tests; pushed.

**Out of scope:** new checks; pads of a drawn shape.
