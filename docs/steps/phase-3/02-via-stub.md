# 02 — Via stub

**Goal:** Flag via stubs longer than allowed on high-speed nets.

**To do**
- For each via on a group net: layers actually used by connected tracks/pads (from the connectivity graph), the via span from the stackup, and the unused part = stub length (copper center to via end, D-023 conventions).
- Constraints: per group `max_stub_mm` (or derived from a max frequency with a cited quarter-wave rule) with source; backdrill noted as not modelled.
- Check `t2.via_stub`: one finding per via over the limit with measured stub, limit, via position and used layers.
- Fixture: a new `via_stub` fixture (through via used F.Cu→In1.Cu on a 6-layer board) plus a blind-via variant that passes.

**Done when:** tests green; check clean; pushed.

**Out of scope:** stub resonance simulation (T3), backdrill modelling.
