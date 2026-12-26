# 01 — Pads and vias with their own copper per layer

**Goal:** a KiCad padstack is read, not named as unread.

**To do**
- KiCad 9 and later write `(padstack (mode front_inner_back|custom) (layer ...))` in pads and vias (graphics.py `unread`). Write such a file
  by hand after what kicad-cli accepts, and check the reading against its IPC-2581 export.
- Vias and round copper go to `rings` (D-280). A pad with another shape on a layer: model.py needs a place for it; t1.short, open_net and
  the clearance holes use it.
- Take the two notes out of `unread` where the copper is read in full.

**Done when:** tests; findings of the nine boards unchanged; pushed.

**Out of scope:** back drills (02).
