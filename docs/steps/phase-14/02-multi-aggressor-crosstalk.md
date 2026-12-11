# 02 — Crosstalk from more than one aggressor

**Goal:** A victim section with aggressors on both sides is judged on the sum of their backward coupling, not on the worst single one (docs/t3.md lists this as not modelled).

**To do**
- T2 screen and T3 solve: per victim section, sum the coupling of the nearest aggressor on each side (same layer) plus broadside neighbours; record each part in the finding message.
- Keep the group `max_crosstalk` limit and its source; the sum is a conservative screening value (state that in the decision).
- Tests: a three-trace case where each pair passes and the sum fails; existing findings on the committed boards re-triaged where they change.

**Done when:** tests pass; gate 5 and gate 8 triage still 0 false; pushed.

**Out of scope:** far-end crosstalk; time-domain simulation.
