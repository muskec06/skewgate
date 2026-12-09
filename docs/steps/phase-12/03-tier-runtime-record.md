# 03 — Tier run-time record

**Goal:** Tier run times are measured against the CLAUDE.md budgets on every board in one place (T1 < 10 s, T2 < 5 min on the reference board; T3 hours).

**To do**
- scripts/runtimes.py -> evals/runtimes.json: per board (artix-dc-scm reference, DDR4, ButterStick, HDI fixture) and tier: seconds, with and without kicad-cli DRC, slowest checks.
- Find and fix the largest T1 cost on the reference board if T1 is over 10 s there.

**Done when:** record written; T1 on the reference board under 10 s (or the reason recorded); pushed.

**Out of scope:** T3 solver speed.
