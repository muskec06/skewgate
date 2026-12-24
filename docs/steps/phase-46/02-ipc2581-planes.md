# 02 — Planes of IPC-2581 files as filled

**Goal:** a board that comes as IPC-2581 (Altium, Allegro, KiCad) gets the same plane checks as a KiCad file with fills.

**Read:** skewgate/board/ipc2581.py `Contour` branch, `_outline`; skewgate/board/model.py `Fill`; D-203

**To do**
- KiCad 10 exports each filled island as one `Contour` with slits to the holes and no `Cutout`; the reader keeps it as an outline.
  Read contours as fills, `Cutout` polygons as holes in them (IPC-2581C, cite the section), curves in small steps.
- When a file holds drawn outlines instead of filled copper, that must show: t1.stale_fill finds foreign copper inside. Then
  the planes fall back to outlines with a note.
- Compare the five boards with fills against their own export (`kicad-cli pcb export ipc2581`): t1.open_net, t1.stale_fill,
  t2.reference_plane, t2.return_via with the same findings; explain each difference.

**Done when:** the comparison is in the handoff note, one small export with a hole is a test file; pushed.

**Out of scope:** other formats; new rules.
