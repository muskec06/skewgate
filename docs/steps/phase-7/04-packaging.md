# 04 — Packaging

**Goal:** `pipx install skewgate` / `uv tool install skewgate` works from a built wheel.

**To do**
- pyproject metadata (license AGPL-3.0-only, classifiers, entry point), rule packs shipped as package data, version from one place.
- Build sdist + wheel with `uv build`; test install into a clean venv and run `skewgate --version` and a fixture check.
- License review of all runtime dependencies (MIT/BSD/Apache-2.0/PSF only) recorded in docs/licenses.md.

**Done when:** wheel builds and installs in a test; license list committed; check clean; pushed.

**Out of scope:** uploading to PyPI (owner decision: account and name).
