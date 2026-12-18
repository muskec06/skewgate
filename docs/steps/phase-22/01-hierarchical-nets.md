# 01 — Init on hierarchical net names

**Goal:** `constraints init` finds the memory pack and groups on boards whose nets carry a sheet path (boards/butterstick: `/FPGA-DDR3L/DQ0`).

**To do**
- skewgate/constraints/init.py: the DQ prefix search accepts a sheet path before the pin name (`/<sheet>/DQ<n>`, `/<sheet>/<prefix>_DQ<n>`); the written prefix and globs keep the path.
- tests/test_constraints_init.py: on butterstick init names a pack, and its resolved T1 group names are compared with the committed constraints; any difference is listed in the handoff note and in `InitResult.notes`.
- docs/constraints.md: one paragraph on sheet-path nets.

**Done when:** tests pass; artix and DDR4 results unchanged; pushed.

**Out of scope:** changing rules/*.yaml packs; editing boards/butterstick/constraints.yaml.
