# 03 — Findings and report

**Goal:** One output format that every check uses.

**To do**
- `skewgate/report/model.py`: Finding (rule_id, tier, severity error|warning|info, subject net/refdes, x, y, layer, measured, limit, unit, source, message) and Report (board, constraints hash, tool version, tiers run, checks run, checks skipped with reason, findings).
- `skewgate/report/write.py`: `findings.json` (stable order: severity, rule_id, subject, location) and a text summary of at most 30 lines: counts per rule, worst five findings, what was not checked.
- Check registry: `skewgate/checks/registry.py` (`@check(rule_id, tier)`, signature `(board, constraints) -> list[Finding]`), runner with per-check timing.
- Exit codes: 0 no errors, 1 errors found, 2 could not run.
- `skewgate check <board> --tier N --out out/` runs registered checks (none yet) and writes both files.

**Done when:** a dummy check registered in tests flows through runner, JSON and summary; check clean; pushed.

**Out of scope:** real checks, HTML report.
