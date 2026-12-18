# skewgate progress report — 2026-12-18 — phase 20 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase20_gate.json, evals/gate_runs.json.

## Summary
Phase 20 (Transparency) passed its gate. Reports now state what the run did not look at
(skipped checks, tiers not run, T3 sections over the budget, groups without a limit, patterns
matching no net) and name for every finding how its value was measured (16 fixed methods,
docs/rules.md). Run times were measured again after the openEMS change of phase 19.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-not-checked-list | daeaef1 | Report.not_checked in summary (8 lines), HTML and findings.json (D-110) |
| 02-method-notes | 841231d | Finding.method from a fixed vocabulary, set by every check (D-111) |
| 03-runtimes-after-repeatability | 9860557 | runtimes.json rerun; reference T3 440.5 s, no default changed |
| 04-phase20-gate | see STATUS | Gate 20 PASS; gates 5, 8-19 rerun fresh; phase 21 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 320 fast + 12 slow/kicad/package green | 313 + 12 | green |
| Findings with a method, four boards at T3 | 893 of 893 | n/a | all |
| Reference board "not checked" items | 15 (incl. 46 T3 sections over the budget) | n/a | listed |
| Reference board T1 wall (with kicad-cli DRC) | 8.9 s (runtimes); 9.1-9.3 s process | 8.9 s | < 10 s |
| Reference board T3 (no cache) | 440.5 s | 252.9 s | hours |

## New decisions
- D-110: the "not checked" list and its order.
- D-111: method vocabulary per finding.
- D-112: phase 21 = Onboarding.

## Risks and open points
- T1 margin is small on the reference board: kicad-cli's DRC alone takes about 8.5 s; one gate-16
  process run under load measured 10.4 s (rerun on a quiet CPU: pass).
- pkg_delays.csv stays outside git (D-096); gate 4 needs the owner's file in a new container.

## Next
- phase-21: 01 `constraints init`, 02 `skewgate explain`, 03 tested quick start, 04 gate.
- Needed from the user: nothing.
