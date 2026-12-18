# skewgate progress report — 2026-12-18 — phase 18 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase18_gate.json, evals/gate_runs.json.

## Summary
Phase 18 (Speed II) passed its gate. No check rebuilds the board's net items per net any more,
so T3 selection on the DDR4 tester dropped from 26 s to 2 s with identical candidates on all
four boards. `skewgate check --tier 3` caches each solved section under out/cache/t3: a rerun
of the reference board takes 10.3 s instead of 239.8 s with the same findings. `skewgate watch`
prints only what changed since the previous run.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-shared-net-items | 5b0a14e | return_via and T3 via_stub selection share net items and delays |
| 02-findings-cache | aff1e80 | per-section T3 cache under <out>/cache/t3, `--no-cache` (D-104) |
| 03-diff-in-watch | c66e2ad | watch prints new/gone/changed after the first run, `--full` |
| 04-phase18-gate | see STATUS | Gate 18 PASS; gates 5, 8-17 rerun fresh; phase 19 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 310 fast + 12 slow/kicad/package green | 304 + 12 | green |
| Reference board T1 wall (with kicad-cli DRC) | 8.3 s | 8.8 s | < 10 s |
| Reference board T3, first / cached rerun | 239.8 s / 10.3 s, same findings | 238.9 s / n/a | rerun < 30 s |
| T3 candidates + return_via, shared vs per-net items | identical on 4 boards; DDR4 2.0 s vs 26.0 s | n/a | identical |
| Watch diff test (new, gone, changed, unchanged, --full) | 5 passed | n/a | passes |

## New decisions
- D-104: T3 section cache under <out>/cache/t3 for `skewgate check`; `--no-cache`.
- D-105: phase 19 = Repeatability.

## Risks and open points
- openEMS spread: 81.1 vs 80.86 ohm once under CPU load; cached reruns hide it (phase-19/01).
- The cache grows without cleanup and `watch` does not use it yet (phase-19/02).
- pkg_delays.csv stays outside git (D-096); gate 4 needs the owner's file in a new container.

## Next
- phase-19: 01 repeatable openEMS values, 02 T3 cache in watch + cleanup, 03 version 0.3.0, 04 gate.
- Needed from the user: nothing.
