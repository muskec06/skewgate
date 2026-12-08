# 03 — Altium rule-file emitter

**Goal:** Emit Altium Designer design rules (.RUL) from constraints.yaml, like the .kicad_dru emitter.

**To do**
- `skewgate/constraints/altium_rul.py`: matched-length, differential-pair, clearance and width rules from groups, net classes and spacing; each rule commented with its source.
- Golden-file tests; unsupported constraints listed in a header comment.
- Format details from public Altium documentation only (cite in the module docstring).

**Done when:** tests green; check clean; pushed.

**Out of scope:** reading Altium binary files.
