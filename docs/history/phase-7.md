# Phase 7 — handoff notes moved from STATUS

### 01-html-report — done (fdb9306)
- What exists: skewgate/report/html.py (`render_html(report)`), `skewgate check --html <file>`, golden tests/data/golden/bus_skewed.html
- Next step will use: `skewgate check ... --out out --html out/report.html`, exit codes 0/1/2
- Run: uv run pytest -q tests/test_report_html.py
- Decision: D-050 (self-contained stdlib HTML, no run times)
- Open/problem: none

### 02-github-action — done (b6c0497)
- What exists: action.yml (composite: setup-uv, `python -m skewgate.ci`, upload-artifact), skewgate/ci.py (`run_ci`, `main`), docs/workflows.md example
- Next step will use: README, docs/workflows.md, CLI help texts, rules/*.yaml, constraints schema for docs/constraints.md and docs/rules.md
- Run: uv run pytest -q tests/test_ci.py
- Decision: none (inputs passed through env, not interpolated into the script)
- Open/problem: action not yet run on GitHub; Marketplace publishing is the owner's call
