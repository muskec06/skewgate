# 03 — Version 0.6.0

**Goal:** phases 35-37 ship as 0.6.0.

**To do**
- pyproject 0.6.0; CHANGELOG "0.6.0" from Unreleased, behaviour changes first (D-172 series resistors, D-177 joined
  victims); goldens and docs/review.md with the version.
- Run the commands of docs/quickstart.md, docs/workflows.md and docs/review.md; a findings.json written by 0.5.0
  reads in `diff` and `--previous`.

**Done when:** `uv run pytest -q -m package` passes; `skewgate --version` says 0.6.0; pushed.

**Out of scope:** a package-index upload (D-093).
