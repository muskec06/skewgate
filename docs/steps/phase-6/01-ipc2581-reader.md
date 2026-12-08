# 01 — IPC-2581 reader

**Goal:** Read IPC-2581 (rev B/C) board files into the same board model as the KiCad reader.

**To do**
- `skewgate/board/ipc2581.py`: own XML reader (stdlib `xml.etree`): stackup, layers, nets, padstacks/pads, traces (lines, arcs), vias, copper polygons.
- `load_board` picks the reader by file type; units converted to mm.
- Small hand-written IPC-2581 test file in tests/data (our own content).

**Done when:** tests green; check clean; pushed.

**Out of scope:** writing IPC-2581, ODB++.
