# 01 — Return-path vias at reference-plane changes (T2)

**Goal:** A group net whose via moves it between layers with different reference planes gets a finding when no via of the reference net lies within a limit distance of it.

**To do**
- New check `t2.return_via` (skewgate/checks/t2/): for each signal via of a group net, the reference nets above/below the start and end layers (from `layers` roles, as t2.reference_plane); if they differ or sit on different layers, the nearest via of a reference net (or the plane-to-plane pair) must lie within the group's `max_return_via` distance (new optional group field with a source).
- Pack values only where a vendor document gives one (cite it); otherwise a skewgate screening value recorded in DECISIONS.
- Tests on a BoardBuilder case (one via with a GND via 0.5 mm away, one without); HDI fixture triage updated.

**Done when:** tests pass; gates 5 and 8 triage 0 false; pushed.

**Out of scope:** stitching capacitors between different-net planes; current density.
