# 02 — Reader equivalence

**Goal:** The KiCad and IPC-2581 readers give the same board model for the same design.

**To do**
- Export the reference board to IPC-2581 with `kicad-cli pcb export ipc2581` (`kicad` marker; skipped without kicad-cli).
- Compare the two models: net, pad, segment and via counts; per-net lengths within a stated tolerance; findings of tiers 1–2 identical.
- Record the differences that are format limits (e.g. zone fills) in the step note.

**Done when:** equivalence test written (kicad marker) and passing where kicad-cli exists; check clean; pushed.

**Out of scope:** Altium output.

**Step note (2026-12-08):** tests/test_reader_equivalence.py compares the two readers on
four_layer.kicad_pcb and artix-dc-scm (kicad marker). Not run yet: no kicad-cli in the
session container. Format limits left out of the comparison: die length (IPC-2581 has none,
so lengths compare as routed length = KiCad length − die), pin functions, net classes, zone
outlines (the export carries filled contours), non-copper pad layers, layer names (mapped by
stack order, D-047). Arcs compare by chord pairs. Expected risks on first run: how KiCad
writes via pads and drill spans, and net names of unconnected pads.
