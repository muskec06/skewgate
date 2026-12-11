# 02 — Version 0.1.0, CHANGELOG, wheel install test

**Goal:** A versioned build that installs and runs outside the repo.

**To do**
- pyproject version 0.1.0; CHANGELOG.md (phases 0-12 in short, decisions by number).
- A test (marker `slow`) that builds the wheel with uv, installs it into a fresh venv and runs `skewgate check` on the HDI fixture; rule packs and the crosstalk table must be inside the wheel.

**Done when:** the install test passes; pushed.

**Out of scope:** publishing to a package index (owner decision).
