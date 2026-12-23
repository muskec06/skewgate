# 03 — Shorter gates

**Goal:** the reruns before a phase gate take under 45 minutes instead of 95.
Seconds in phase 33: gate 19 2504 (five tier-3 runs), 18 596, 12 539, 20 528, 32 370; the rest under 170 each.

**To do**
- Find which gates run the same tier-3 solve on the same code; one run can serve all (result kept under out/ with
  the code hash of scripts/run_gates.py). Gate 19 compares runs, so it needs its own; two instead of five are enough
  to see a value change (D-106 found the causes; the count was for the search).
- Gates that measure time still run alone.
- No gate checks less than before, except the number of repeats in gate 19; record that in DECISIONS.

**Done when:** all gates pass in under 45 minutes; the table of times is in the handoff note; pushed.

**Out of scope:** dropping a gate.
