# 02 — Board reader

**Goal:** Read a KiCad 10 `.kicad_pcb` into a typed board model with our own parser.

**To do**
- `skewgate/board/sexpr.py`: streaming s-expression tokenizer/parser (no third-party KiCad library, D-003). Must handle multi-megabyte files.
- `skewgate/board/model.py` (pydantic, frozen): Board, Stackup (layers with type, thickness, epsilon_r, loss tangent), Net, NetClass, Segment, Arc, Via (layer span, drill), Pad (refdes, pin, net, position, layers, pad-to-die length), Footprint, Zone (net, layer, outline only).
- `skewgate/board/load.py`: `load_board(path) -> Board`; clear error for unsupported file versions.
- Tests on small hand-written board snippets in tests/data/ (a few nets, 4 layers).
- `skewgate info <board>` prints counts: layers, nets, segments, vias, pads, zones.

**Done when:** tests green; `skewgate info` works on the test board; check clean; pushed.

**Out of scope:** zone fill polygons, schematic files, any check.
