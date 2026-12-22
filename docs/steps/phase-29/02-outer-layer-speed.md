# 02 — Solved outer-layer speed in the delay model

**Goal:** t1.skew, pair skew and clock lag use the solved speed on outer layers.

**To do**
- `board/delay.py` gives the outer-layer speed per (layer, width) and, for pairs, per (layer, width, gap).
  Keep the import direction clean: board/ must not depend on checks; decide where the solve lives.
- T1 budget: kicad-cli DRC alone takes about 9.1 s of 10 s here. Decide between solving once per distinct
  section, caching (sim/cache.py) and a fitted table; record the choice and the added wall time.
- Decide which part of a pair counts as coupled (gap measured along the route) and what the rest uses.
- The report names the speed source per layer; without mask or stackup data it falls back to Hammerstad.

**Done when:** tests pass; T1 stays under 10 s on the reference board; pushed.

**Out of scope:** inner layers (homogeneous, already agree); re-triage beyond what the tests need (03).
