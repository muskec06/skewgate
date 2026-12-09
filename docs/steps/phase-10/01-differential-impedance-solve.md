# 01 — Differential impedance solve

**Goal:** T3 judges differential pairs against their differential target (Zdiff = 2 Zodd from the 2D coupled solve) instead of judging each member single-ended.

**To do**
- sim/select.py: pair sections (both members, same layer, coupled) become one `Section` with a `CoupledLine`; target from `differential*` impedance targets (D-065 specificity applies).
- t3 field_solve: finding when |Zdiff - target| exceeds the target tolerance; measured value, limit and source as for single-ended.
- Test against Cohn's edge-coupled stripline odd-mode value (within 2 %).
- Gate 5 board: re-triage the T3 findings that change.

**Done when:** tests green, gate 5 still PASS with 0 false; pushed.

**Out of scope:** broadside pairs as differential pairs; common-mode impedance.
