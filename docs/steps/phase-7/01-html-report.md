# 01 — HTML report

**Goal:** One self-contained HTML file per run that a reviewer can open without tools.

**To do**
- `skewgate/report/html.py`: own writer (stdlib only, inline CSS, no JavaScript framework, no external URLs): summary, per-rule tables, worst findings, not-checked list, constraint sources, unverified limits.
- Deterministic output (no timestamps unless given); escaped text; "screening, not sign-off" header.
- `skewgate check ... --html out/report.html`; golden-file test on a fixture board.

**Done when:** tests green; check clean; pushed.

**Out of scope:** charts that need a library; hosted reports.
