# 02 — Findings in the words of the file

**Goal:** a person at Altium or Allegro finds the place of a finding without translating.

**To do**
- Findings on IPC-2581 files say `In4.Cu` where the tool says `LYR5_PWR`: show the file's own layer name in the text, page and pull request
  reports. constraints.yaml keeps the names used here and may use the file's.
- findings.json keeps its fields; a new one is optional, so that older reports still compare.

**Done when:** tests on all report kinds; KiCad boards give the same reports as before; pushed.

**Out of scope:** the coordinate system of other tools.
