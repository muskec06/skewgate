# 01 — Skeleton

**Goal:** An empty but working package, CLI, setup script and CI.

**To do**
- One `pyproject.toml` at the root (uv, hatchling), Python 3.12, ruff, pytest (markers `slow`, `kicad`), pyright strict on `skewgate/`.
- Package `skewgate/` with sub-packages board, report, checks (t1, t2, t3), constraints, eval; `skewgate/cli.py` (typer, command `skewgate`). Unused ones hold only `__init__.py`.
- `skewgate check <board> --tier N` prints "not implemented yet" and exits 0; `skewgate --version`.
- `scripts/setup.sh`: idempotent, run at the start of every session: `uv sync`; report whether `kicad-cli` is present (do not install it). At most 10 lines of output, detail in /tmp/setup.log.
- `scripts/check.sh`: ruff + ruff format --check + pyright + fast tests; full logs in /tmp/check-*.log, prints only summaries or the first 20 error lines, last line `check: OK|FAIL`.
- `.github/workflows/ci.yml`: on push and pull_request run ruff, pyright, `pytest -q -m "not slow and not kicad"`. (Actions may not run while the repo is private; "main is green" relies on local checks.)
- SPDX + copyright header in every source file (CLAUDE.md "Tools").
- Smoke test: `skewgate --help`.

**Done when:** `bash scripts/setup.sh` and `bash scripts/check.sh` are clean; pushed.

**Out of scope:** parsing boards, any check, KiCad installation.
