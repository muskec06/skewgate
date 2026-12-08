# 02 — T3 net selection

**Goal:** Pick the few net sections worth a field solve, from T1/T2 results.

**To do**
- Rank candidates: worst crosstalk-screen pairs (t2.crosstalk), reference-plane gaps, longest via stubs, impedance targets with the largest width deviation.
- Constraints: per-run budget (max sections, max minutes) with a default; cut each section to a bounded box around the finding.
- Check `t3.field_solve`: runs the wrapper on the selected sections; findings compare the solved coupling/impedance with the same limits T2 used; the report states it is a 2.5D/3D section solve, not sign-off.
- Deterministic selection order; test the ranking without openEMS.

**Done when:** tests green; check clean; pushed.

**Out of scope:** whole-board simulation, power integrity.
