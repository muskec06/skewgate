# skewgate progress report — 2026-12-21 — phase 27 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase27_gate.json.

## Summary
Phase 27 (Fly-by II) passed its gate. Fly-by screening now runs on a public board (zynq7035-som,
two buses, net-tie trunks) with init-written constraints. The ddr4 pack checks CK minus DQS against
UG583's cited window, and every report lists one row per DRAM. Gates 5 and 8-26 were rerun and are fresh.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 27/02 ddr4-ck-to-dqs | 9bcf1fb | ddr4 dqs_pair: -149 to +1796 ps (UG583 Table 26); 16 findings true |
| 27/03 per-device-summary | b5c1e7e | Report.devices: rows in summary.txt, report.html, findings.json |
| 27/04 phase27-gate | see STATUS | gate PASS; phase 28 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 394 fast + 13 slow/kicad/package green | 381 + 13 | green |
| T1 wall, reference board (gate 16) | 9.4 s (idle CPU); 11.6-12.9 s under load | 9.1-9.3 s | < 10 s |
| zynq7035-som own findings | 14, all triaged undecided (model spread) | 94 before die_delay | all triaged |
| data-center-dram-tester CK-DQS | 8 lanes -170 to -241 ps (16 findings, true) | not checked | cited window |
| Per-device rows | flyby-fixture U2-U5, butterstick U11-U12, zynq U9/U10/U12/U13 | none | every DRAM |

## New decisions
- D-142: ddr4 pack CK-to-DQS window from UG583 Table 26; DIMM window (Table 43) not in the pack.
- D-143: per-device rows from t1.skew (address/command = group name holds ADDR).
- D-144: phase 28 = DIMM and naming.

## Risks and open points
- T1 budget margin: kicad-cli DRC alone takes 9.1 s in this container → run gate 16 on an idle CPU;
  the owner decides if the budget should count DRC separately (D-094).
- The RDIMM board is judged with the component window → 28/02 adds cited DIMM windows.
- `CK_T`/`CK_C` boards get no clock lag or pair skew → 28/01.
- zynq7035-som verdicts stay open while length readings spread by 4.2 ps → 28/03.

## Next
- 28/01 `_T`/`_C` names; 28/02 DIMM windows; 28/03 zynq verdicts; 28/04 gate.
- Needed from the user: nothing.
