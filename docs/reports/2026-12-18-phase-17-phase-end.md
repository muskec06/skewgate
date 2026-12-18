# skewgate progress report — 2026-12-18 — phase 17 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase17_gate.json, evals/gate_runs.json.

## Summary
Phase 17 (review in CI) passed its gate. skewgate is 0.2.0 with a review guide (docs/review.md)
whose five commands the gate runs. The Action can run the pull request base first and put the
diff in the job summary; own CI does it for the HDI fixture. t2.via_stub no longer rebuilds the
board's net items per net: 21.4 s -> 0.19 s on the DDR4 tester with identical stubs.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-release-0-2 | f1648bd | 0.2.0, CHANGELOG entry, docs/review.md; gate 13 accepts later versions |
| 02-action-base-diff | 50c87fd | `skewgate.ci --base-ref`, Action `compare-base`; own CI diff vs previous commit |
| 03-t2-via-stub-speed | 7d585a5 | net items and stackup delays built once per board |
| 04-phase17-gate | see git log | Gate 17 PASS; gates 5, 8-16 rerun fresh; phase 18 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 304 fast + 12 slow/kicad/package green | 299 + 12 | green |
| Reference board T1 wall (with kicad-cli DRC) | 8.8 s | 8.9 s | < 10 s |
| Reference board T2 (sum, with DRC) / T3 | 13.6 s / 238.9 s | 19.2 / 265.5 s | 5 min / hours |
| DDR4 tester t2.via_stub (T2 without DRC) | 0.19 s, 144 nets same stubs (7.2 s) | 26.1 s (33.1 s) | <= 13 s |
| CI base diff, HDI fixture (GitHub run) | 0 new, 0 gone, 6 same; baseline OK | n/a | runs |

## New decisions
- D-101: version 0.2.0; gate 13 accepts versions >= 0.1.0 with a CHANGELOG entry.
- D-102: `--base-ref` / `compare-base`: base run in a temporary worktree, failures only a note.
- D-103: phase 18 = Speed II.

## Risks and open points
- t2.return_via and the T3 via_stub selection still rebuild net items per net (phase-18/01).
- The base run uses the head's skewgate code on the base files; a rule change shows as a diff too.
- pkg_delays.csv stays outside git (D-096); gate 4 needs the owner's file in a new container.

## Next
- phase-18: 01 shared net items everywhere, 02 T3 result cache, 03 diff in `watch`, 04 gate.
- Needed from the user: nothing.
