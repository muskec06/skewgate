# 01 — Impedance over the mask's tolerance

**Goal:** an impedance finding says whether it holds over the whole range of the solder mask, as t1.skew does since phase 30.

**To do**
- `solder_mask` ranges (`min_thickness`, `max_eps_r`, ...) reach t2.impedance: each outer section solved at the ends of the
  range (sim/outer_speed.py `SolvedDelays.corners`), the measured value stays the nominal one.
- Message: the range of Z0 or Zdiff, and whether the finding holds at every end. Sections inside the tolerance at the
  nominal value and outside at one end are named in the note, not findings (D-164 for skew is the model; check there).
- Boards with no mask data: the message already says "solved without mask"; add by how much the common mask of the cited
  stackup source would lower the value only if such a source is found, else nothing.
- docs/t3.md, docs/constraints.md; T2 time before and after.

**Done when:** a seeded board near the limit shows the three cases (holds, depends, inside); triage of the seven boards OK; pushed.

**Out of scope:** etch tolerance, eps_r tolerance of the dielectric.
