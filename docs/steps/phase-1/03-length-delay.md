# 03 — Length and delay

**Goal:** Routed length and propagation delay per net and per pad-to-pad path.

**To do**
- `skewgate/board/length.py`: path length between two pads through the connectivity graph, including via height from the stackup and pad-to-die length when present.
- `skewgate/board/delay.py`: delay in ps per layer from the stackup (effective epsilon_r: stripline = epsilon_r; microstrip = documented closed-form approximation with its source cited); via delay from its length.
- `skewgate lengths <board> [--net-pattern GLOB]` prints a table: net, length mm, delay ps, layers used, via count.
- Tests against hand-calculated values on fixtures.

**Done when:** tests green; check clean; pushed.

**Out of scope:** limits and findings (next step), field solver.
