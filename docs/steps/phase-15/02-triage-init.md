# 02 — `skewgate triage init`: a triage skeleton from a run

**Goal:** Starting a baseline takes one command: write a triage file with every finding of a run as an `undecided` row, so the user only sets verdicts.

**To do**
- `skewgate triage init <findings.json> --out triage.yaml` (refuses to overwrite without `--force`); rows sorted as the findings; kicad.* left out (D-071); reason left empty with a comment line on how to fill it.
- `skewgate triage update`: add rows for new findings as `undecided`, keep existing verdicts, list rows no longer reported.
- docs/workflows.md baseline paragraph; tests.

**Done when:** tests pass; the HDI fixture triage regenerates with the same keys; pushed.

**Out of scope:** deciding verdicts automatically.
