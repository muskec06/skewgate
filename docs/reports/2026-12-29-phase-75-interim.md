# skewgate progress report — 2026-12-29 — phase 75 interim

## Summary
AMD's narrow skew limits are for the highest data rate. skewgate used them for every board. It can now be told the rate, and takes the limits that
AMD's own tables give for it. Who does not give the rate gets the same findings as before, and a line at the head that says what the rate could change.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 75/01 ddr3-rate | 4efac47 | `data_rate` and the tables of UG586 for DDR3 on 7 series |
| 75/02 ultrascale-rate | d28937b | the tables of UG583 (DDR3, DDR4) and UG933 (Zynq-7000 PS) |
| 75/03 ask-for-the-rate | 7fdf120 | init and the head of the report ask for the rate; groups per fly-by device follow it |
| 75/04 release-0310 | e4fa59e | version 0.31.0, compared with 0.30.0 |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1440 fast + 45 kicad, green | 1395 fast + 45 kicad | green |
| T1 / T2 wall, reference board | not measured again; gate 75 does | 2.9 s / 8.3 s | < 10 s / < 300 s |
| Findings that differ from 0.30.0, no rate given | 0 on 247 public files (21 not usable), 0 on nine boards | - | 0 |
| t1.skew findings on the public files within the widest limit of a table | 1673 of 1702 | not known | - |
| Marble's delay findings at 1600 / 1333 / 1066 Mb/s (FPGA and module rated 1600) | 76 / 7 / 6 | 76, no rate | - |

## New decisions
- D-313: the rate is given by the user, never assumed; a tighter neighbour counts between two rates
- D-314: the DDR3L tables for the Zynq-7000 PS; D-315: the line at the head, the findings stay errors

## Risks and open points
- Most skew findings on AMD boards cannot be called faults without the rate; the report says so, a CI job only sees errors.
- No table for LPDDR4, nor in the guides of the other makers that were read; these packs keep one set of limits.
- No one outside has judged a finding yet.

## Next
- 75/05 gate and phase report, with a draft letter to Marble's designers outside the repo
- Needed from the user: whether that letter may be sent.
