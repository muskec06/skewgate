# 02 — KiCad rule emitter

**Goal:** Generate a `.kicad_dru` from constraints.yaml so KiCad's own DRC and tuner use the same limits.

**To do**
- `skewgate/constraints/kicad_dru.py`: emit `(rule ...)` blocks for clearance, track width, diff pair gap/width, length/skew windows per group (KiCad custom rule syntax, own writer; no KiCad code, D-003).
- Each rule carries a comment with the limit's source (document, revision, section).
- Deterministic output (sorted, stable formatting); golden-file tests for the fixtures' constraints.
- `skewgate constraints emit-kicad <c.yaml> --out board.kicad_dru`; never overwrites an existing file without `--force`.
- `kicad`-marked test: `kicad-cli pcb drc` loads a board with the emitted rules without a parse error.

**Done when:** golden tests green; check clean; pushed.

**Out of scope:** writing net classes into .kicad_pro (next step), Altium rules (phase 6).
