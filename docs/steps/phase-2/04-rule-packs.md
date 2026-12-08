# 04 — DDR3 + Artix-7 rule packs

**Goal:** First rule packs as data, every limit with its source.

**To do**
- `rules/ddr3.yaml`: byte-lane groups (DQ/DM/DQS per lane), address/command/control group, clock pairs, skew windows relative to DQS/CK, impedance targets; sources: Xilinx UG586 (7-series MIG) and JEDEC JESD79-3 with revision and section.
- `rules/artix7.yaml`: package flight-time handling (pad-to-die from the package file), bank/VCCO notes needed by phase 3.
- Pack loader: `includes: [ddr3, artix7]` in constraints.yaml, with per-board overrides that must also cite a source.
- Group derivation from net names (configurable regex per pack, e.g. `DDR3_DQ[0-7]` → lane 0).
- Only values the owner can verify against the cited document; a value not yet verified is marked `verified: false` and the report says so.
- Tests: packs validate; bus fixtures named as a DDR3 lane give the same findings as hand-written groups.

**Done when:** packs validate; tests green; check clean; pushed.

**Out of scope:** DDR4 (phase 5), copying tables verbatim from vendor documents (cite and paraphrase values only).
