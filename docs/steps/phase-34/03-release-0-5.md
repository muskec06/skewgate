# 03 — Version 0.5.0

**Goal:** phases 32-34 ship as 0.5.0.

**To do**
- pyproject 0.5.0; CHANGELOG "0.5.0" from Unreleased, behaviour changes first (D-160 noise along the route, D-167
  vertices inside pads); goldens and docs/review.md with the version.
- Run the commands of docs/quickstart.md, docs/workflows.md and docs/review.md; a findings.json written by 0.4.0
  reads in `diff` and `--previous`.

**Done when:** `uv run pytest -q -m package` passes; `skewgate --version` says 0.5.0; pushed.

**Out of scope:** a package-index upload (D-093).
