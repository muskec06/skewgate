# 02 — Connectivity

**Goal:** Count open connections without KiCad.

**To do**
- `skewgate/board/graph.py`: per-net connectivity graph from pads, segments, arcs and vias (touching endpoints on shared layers; zones connect pads inside their outline on that net).
- Check `t1.open_net`: one finding per net with more than one island; message gives island count and one pad from each island.
- Summary line: "connections: N complete, M open".
- Fixture `open_net` must produce exactly one finding; `bus_matched` none.

**Done when:** tests green; check clean; pushed.

**Out of scope:** clearance, shorts between nets.
