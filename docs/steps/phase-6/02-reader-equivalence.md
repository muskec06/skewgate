# 02 — Reader equivalence

**Goal:** The KiCad and IPC-2581 readers give the same board model for the same design.

**To do**
- Export the reference board to IPC-2581 with `kicad-cli pcb export ipc2581` (`kicad` marker; skipped without kicad-cli).
- Compare the two models: net, pad, segment and via counts; per-net lengths within a stated tolerance; findings of tiers 1–2 identical.
- Record the differences that are format limits (e.g. zone fills) in the step note.

**Done when:** equivalence test written (kicad marker) and passing where kicad-cli exists; check clean; pushed.

**Out of scope:** Altium output.
