# 03 — One line per cause

**Goal:** the reference board gives 71 own findings; most are one cause on many nets (a lane too short, one trace width).
The top of the report says so before the list.

**To do**
- A summary by rule and group (or target, layer): how many nets, the range of the measured value, and the range of what
  would meet the limit (`lengthen by 1.9 to 12.3 mm`, `w 0.470 mm`), taken from the findings, not computed again.
- In report.md, the HTML page and the terminal output; the list itself stays as it is. findings.json only if needed.
- Deterministic order: errors first, then by number of nets.
- docs/review.md, CHANGELOG, goldens.

**Done when:** the 71 findings of artix-dc-scm read as at most 15 lines; every finding is counted once; tests; pushed.

**Out of scope:** ranking by risk; hiding findings.
