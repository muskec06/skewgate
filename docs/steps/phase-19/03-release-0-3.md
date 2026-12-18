# 03 — Version 0.3.0

**Goal:** Phases 17-19 (CI base diff, Speed II, repeatability) ship as 0.3.0.

**To do**
- pyproject 0.3.0; CHANGELOG "0.3.0" from Unreleased; goldens with the version string.
- docs/review.md and docs/workflows.md: mention the T3 cache and watch diff where a reviewer meets them.

**Done when:** `uv run pytest -q -m package` passes; `skewgate --version` says 0.3.0; pushed.

**Out of scope:** a package-index upload (D-093).
