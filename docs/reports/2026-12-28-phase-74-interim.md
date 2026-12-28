# skewgate progress report — 2026-12-28 — phase 74 interim

## Summary
A real board that no phase had seen, BerkeleyLab's Marble, went through skewgate as a customer's board would. The check finds the right things: of 85
delay findings on the day the routing was done, the designers corrected 51 themselves three days later. The report did not say so well enough: it read
"0 error" where the main check had not run, and warned about impedance on numbers that nobody had entered. Step 04a corrects that.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 74/01 pilot-board | c51bd98 | Marble chosen; its files stay outside the repo |
| 74/02 first-report | 68d3eb1 | a bus on several sheets and a DIMM socket are read right by init |
| 74/03 design-history | 068f481 | 13 layouts of the board compared with what its designers changed |
| 74/04a honest-reports | 92ce2b0 | what the file lacks stands at the head; nothing is judged on made-up numbers |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1385 fast + 45 kicad, green | 1366 fast + 45 kicad | green |
| T1 / T2 wall, reference board | not measured again; gate 74 does | see gate 73 | < 10 s / < 300 s |
| Marble, T1 / T2 without KiCad's DRC, three runs at a time | 5 to 10 s / 7 to 24 s | - | < 10 s / < 300 s |
| Public files where 04a changes a tier 1 finding | 0 of 247 (21 not usable) | - | explained |
| Boards of the repo with another tier 2 report | 3 of 9: 22 impedance findings became info, one plane finding got shorter | - | explained |

## New decisions
- D-308: the pilot board; D-309: a bus over several sheets, DIMM sockets
- D-310: missing input at the head of the report; no impedance verdict on a made-up stackup or on 2 mm

## Risks and open points
- 38 skew errors on Marble cannot be decided without the FPGA's package delays (Vivado).
- The exit code stays 0 when a main check did not run; the head of the report says it, a CI job does not.
- No one outside has judged a finding yet.

## Next
- 74/04b readable reports and 0.30.0, 74/05 gate and phase report
- Needed from the user: `write_csv` from Vivado for xc7k160tffg676-2; who may review the pilot's findings.
