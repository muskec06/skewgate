# skewgate progress report — 2026-12-18 — phase 19 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase19_gate.json, evals/gate_runs.json.

## Summary
Phase 19 (Repeatability) passed its gate. The openEMS spread came from openEMS testing its end
criterion on wall-clock time, not from threads: the probes are now cut where the signal has
settled, and five uncached T3 runs of the reference board give identical findings. `watch`
reuses T3 sections from the cache; unused cache files are removed after 30 days. Version 0.3.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-openems-repeatable | 8edbc16 | run to energy 1e-6, cut probes after the settled point (D-106) |
| 02-cache-in-watch | 4f4d083 | watch uses <out>/cache/t3, hit refreshes, 30-day cleanup (D-107) |
| 03-release-0-3 | a908bd5 | 0.3.0, CHANGELOG, review guide; gate 17 accepts later versions (D-108) |
| 04-phase19-gate | see STATUS | Gate 19 PASS; gates 5, 8-18 rerun fresh; phase 20 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 313 fast + 12 slow/kicad/package green | 310 + 12 | green |
| Artix DDR3 line, repeated solves | 80.98 ohm on 5 of 5 T3 runs; 6 of 6 direct (3 under load) | 80.86-81.10 | identical |
| Reference board T3 (no cache) | 428-447 s | 240 s | hours |
| Reference board T3 rerun from cache | 10.3 s (gate 18) | 254 s | < 30 s |
| openEMS validation (gate 5) | 51.02 vs 51.35 ohm closed form, 0.65 % | same | < 5 % |

## New decisions
- D-106: openEMS cut at the settled point; cache key carries a solver revision.
- D-107: T3 cache in watch; 30-day cleanup by file time.
- D-108: version 0.3.0; gate 17 accepts later versions.
- D-109: phase 20 = Transparency.

## Risks and open points
- openEMS sections take about 1.8x longer; evals/runtimes.json is from before D-106 (phase-20/03).
- pkg_delays.csv stays outside git (D-096); gate 4 needs the owner's file in a new container.

## Next
- phase-20: 01 "not checked" list, 02 method per finding, 03 run times rerun, 04 gate.
- Needed from the user: nothing.
