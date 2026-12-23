# 01 — Own solve for outer-layer impedance

**Goal:** outer-layer impedance sections no longer need openEMS. They are the only sections that do, take about 85 s
each and are skipped where openEMS is missing; the own 2D solve takes milliseconds since 37/01.

**To do**
- Solve Z0 of an outer-layer trace with sim/coupled.py (`single_line`) as inner layers do (D-084).
- Compare with the openEMS values and the closed form on the sections gate 5 and the boards' tier 3 use; record both
  values per section in docs/t3.md. Explain a difference above 2 %.
- If they agree: the own solve is the default for tier 3; openEMS stays as a cross-check on request and in gate 5.
  Raise the solver revision of the cache. Update docs/t3.md, `doctor`, `explain` and the "not checked" texts.

**Done when:** tier 3 on the reference board solves outer-layer sections without openEMS; comparison recorded; pushed.

**Out of scope:** solder mask over the trace; loss; crosstalk.
