# 03 — `skewgate check --baseline triage.yaml`

**Goal:** Users compare a run with their own triage file the way CI does for the HDI fixture, without a repo script.

**To do**
- Move the comparison of scripts/compare_triage.py into the package (no file-format code outside skewgate/board/, so the triage file reader goes next to the report code); scripts/compare_triage.py calls it.
- `skewgate check ... --baseline triage.yaml`: print verdict counts and problems after the summary; exit 1 on a false, untriaged or missed finding (kicad.* skipped).
- docs/workflows.md CI section and the GitHub Action input updated; tests for the CLI path.

**Done when:** tests pass; CI uses `--baseline`; pushed.

**Out of scope:** writing triage files automatically.
