# 03 — Version 0.4.0

**Goal:** phases 20-31 ship as 0.4.0.

**To do**
- pyproject 0.4.0; CHANGELOG "0.4.0" from Unreleased, shortened and grouped (added, changed, fixed) with the
  behaviour changes first (D-148 kicad.drc in tier 2, D-151 solved speeds, D-155 warnings).
- Goldens with the version string.

**Done when:** `uv run pytest -q -m package` passes; `skewgate --version` says 0.4.0; pushed.

**Out of scope:** a package-index upload (D-093).
