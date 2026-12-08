# Phase 7 — handoff notes moved from STATUS

### 01-html-report — done (fdb9306)
- What exists: skewgate/report/html.py (`render_html(report)`), `skewgate check --html <file>`, golden tests/data/golden/bus_skewed.html
- Next step will use: `skewgate check ... --out out --html out/report.html`, exit codes 0/1/2
- Run: uv run pytest -q tests/test_report_html.py
- Decision: D-050 (self-contained stdlib HTML, no run times)
- Open/problem: none
