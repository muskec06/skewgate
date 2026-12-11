# 03 — HTML report with baseline verdicts and diff

**Goal:** report.html shows, when a baseline or an earlier run is given, each finding's verdict and whether it is new.

**To do**
- render_html(report, triage=None, previous=None): a verdict column (true/false/undecided/untriaged) and a "new" mark; a header line with the baseline result and diff counts.
- `skewgate check --html ... --baseline ... --previous old.json`; the Action writes them into report.html.
- Golden HTML tests for both options; self-contained, escaped (as D-050).

**Done when:** tests pass; pushed.

**Out of scope:** a web service or stored history.
