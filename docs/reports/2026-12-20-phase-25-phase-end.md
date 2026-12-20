# skewgate progress report — 2026-12-20 — phase 25 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase25_gate.json.

## Summary
Phase 25 (Two ranks) passed its gate. butterstick's second DRAM (U12) is now measured with the
pack's limits; `constraints init` finds a second rank and writes per-rank groups and endpoints;
the t1.skew note gives the branch delay per rank on shared address nets (reported, not judged).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 25/01 second-rank-groups | 271ed4a | ADDR_CMD_R1 and CK_pairs_R1 measured U4 to U12; 22 findings, all true by the rule |
| 25/02 init-ranks | 82b774d | init writes `*_R1` groups and endpoints; compare's rank-1 line gone |
| 25/03 branch-lengths | 8f0fc83 | branch delay U12 - U11 on 22 shared nets in the t1.skew note |
| 25/04 phase25-gate | 50123c4 | gate PASS; gates 5 and 8-24 rerun and fresh; phase 26 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 373 fast + 12 slow/kicad/package green | 371 + 12 | green |
| butterstick T2 findings | 384 (362 + 22 rank 1, all triaged true) | 362 | all triaged |
| butterstick `--compare` group lines | 1 (RST in T2, documented) | 2 | documented only |
| Rank-1 address/command vs CK1 | +194 to +357 mil (+32 to +59 ps), limit +/-100 mil | not measured | cited limit |
| Branch delay U12 - U11, shared nets | +81.9 to +123.3 ps (A7 largest) | not measured | no cited limit |
| Gate chain 5, 8-24 wall time | about 64 min (gate 19: 37 min) | about 60 min | |

## New decisions
- D-129: butterstick rank 1 as board groups with `*_R1` endpoints; triage key stays rule + net.
- D-130: init detects a second rank and writes per-rank groups from the pack templates.
- D-131: branch delay per rank in the t1.skew note; no limit, not judged.
- D-132: phase 26 = fly-by (synthetic fixture, per-device groups, CK-to-DQS per device).

## Risks and open points
- butterstick rank-1 address and branch imbalance → owner checks against the ECP5 DDR3 IP timing.
- No cited branch-delay limit → reported only; a vendor value would turn it into a check.

## Next
- 26/01 fly-by fixture; 26/02 per-device groups; 26/03 CK-to-DQS per device; 26/04 gate.
- Needed from the user: nothing.
