# 03 — `skewgate doctor`

**Goal:** a new user learns in one command which tiers can run on their machine and why not.

**To do**
- `skewgate doctor [--constraints c.yaml]`: Python and skewgate version, kicad-cli found and its version, openEMS found, T3 cache dir size, constraints file valid (if given); one line per item with ok / missing and the effect ("T1 runs without kicad.drc", "T3 field_solve skipped").
- Exit 0 when every tier can run, 1 otherwise; output has no absolute home paths.
- Tests with kicad-cli and openEMS lookups replaced; docs/quickstart.md gets a `doctor` block (tested by tests/test_quickstart.py).

**Done when:** tests pass; pushed.

**Out of scope:** installing tools.
