# skewgate progress report — 2026-12-08 — phase 7 interim

## Summary
Four product steps are done: a self-contained HTML report, a GitHub composite action, user
docs checked by tests, and a wheel that ships the rule packs and installs cleanly. Next is the
pricing/licensing decision, which belongs to the owner, so work stops there.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-html-report | fdb9306 | `check --html`: one file, inline CSS, no scripts or external URLs, deterministic. |
| 02-github-action | b6c0497 | action.yml runs `python -m skewgate.ci`, writes the job summary, uploads the report. |
| 03-user-docs | 48ba130 | README, constraints and rules guides; tests check commands and YAML examples. |
| 04-packaging | e486311 | Wheel with rule packs; clean-venv install test; runtime license list. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 226 passed, 6 skipped in 2.75s | 202 passed / green | green |
| Wheel size / install test | 112 kB / passes (package marker) | — | installs |
| T1 / T1+T2 on DDR4 board | 6.5 s / 30 s | same | < 10 s / < 5 min |
| False alarms on known-good board | not re-measured | 0 known (DDR4 board) | 0 |

## New decisions
- D-050: self-contained stdlib HTML report.
- D-051: rule packs ship as skewgate/rules in the wheel; new `package` test marker.

## Risks and open points
- shellingham (via typer) is ISC, not on the allowed license list → owner confirms.
- Action not yet run on GitHub; .RUL not yet imported into Altium; IPC reader not yet fed a real export.
- Open gates: phase 4 (Vivado CSV), 5 (openEMS), 6 (kicad-cli).

## Next
- phase-7/05 licensing decision (owner), then 06 gate.
- Needed from the user: offer model (AGPL + commercial, open core, hosted); ISC confirmation;
  optional: PyPI/Marketplace publishing, the Vivado `pkg_delays.csv`.
