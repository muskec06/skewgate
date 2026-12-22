# Rule-pack sources (phase-8/01)

Status of every limit in rules/*.yaml against its cited document. On 2026-12-09 the PDFs were
downloaded from docs.amd.com (the portal's book attachment and document content API) and the
pages read verbatim with pdftotext (D-061): UG586 v4.2 (2024-11-13), UG583 v1.29 (2025-12-23),
UG471 v1.10 (2018-05-08). `verified: true` = the number is on the cited page.

| Pack | Limit | Value | Page read | Status |
| --- | --- | --- | --- | --- |
| ddr3 | DQ/DM to DQS, per lane | +/-5 ps | UG586 Ch. 1 DDR3 SDRAM, Trace Lengths, p. 178: "must be ≤ ±5 ps" | verified |
| ddr3 | address/control to CK | +/-25 ps | same page: "≤ ±25 ps, with 8 ps being the optimal target" | verified |
| ddr3 | CK and DQS P-N pair skew | 2 ps | not in UG586 (Ch. 1 DDR3 PCB guidelines searched) | open: owner keeps (screening value) or drops |
| ddr3 | single-ended / differential impedance | 40 / 80 ohm +/-10 % | UG586 Termination, p. 175: 40 ohm / 80 ohm "required for operation at 1,333 Mb/s and higher" (50 / 100 ohm acceptable below) | target on page; 10 % tolerance not on page |
| ddr4 | data group to DQS | +/-10 ps (was 5) | UG583 Ch. 2 Table 26, pp. 53-54 ("Data to DQS ±10") | verified, corrected |
| ddr4 | address/command/control to CK | +/-8 ps | UG583 Table 27, p. 54 | verified |
| ddr4 | dqs_p/dqs_n and ck_p/ck_n | 2 ps (was 1) | UG583 Tables 26 and 27 | verified, corrected |
| ddr4 | CK to DQS (clock lag) | -149 to +1,796 ps | UG583 Table 26 (cont'd), p. 54; item 5 and Table 12, p. 28 (component interfaces) | verified (phase-27/02) |
| ddr4 | impedance (main PCB, L1) | 39 / 76 ohm +/-10 % (was 40 / 80) | UG583 Table 24, p. 53 (data L1); address L1 36 ohm and breakouts 50 / 86 ohm not modelled | verified, corrected |
| artix7 | VCCO per IOSTANDARD | 28 standards | UG471 Table 1-55, Output column, pp. 98-100 (compared by script, all match; all HR or Both) | verified |

Notes:
- UG583 covers UltraScale-class devices; the DDR4 board uses a Kintex-7, for which MIG has no
  DDR4 support. The pack is the closest vendor guidance, recorded in its header.
- UG583 Table 10 (p. 26) shows "DQ to DQS ±5" only as an example of the constraint format; the
  DDR4 limit is Table 26.
- UG586 Trace Lengths, p. 178: CK to DQS window 0 to 1,600 ps is checked since phase-26/03
  (`t1.clock_lag`, ddr3 pack `dqs_pair`, D-135); the recommended 150-1,600 ps (components/UDIMMs)
  and 450-750 ps (RDIMMs) are not used. Not checked: relaxed DQ-DQS limits at lower rates
  (Table 68); package delay via Vivado `write_csv`.
- UG583 CK to DQS (phase-27/02, D-142): the ddr4 pack `dqs_pair` carries the component window
  -149 to +1,796 ps (Table 26, p. 54: no less than -149 ps to the first DRAM, no more than 1,796 ps to
  the last). DIMM interfaces have +/-150 ps, device to DIMM (Table 43, p. 68).
- DIMM topology (phase-28/02, D-146), read verbatim: UG583 Table 43 (p. 68) data to DQS +/-10, dqs_p/n 2,
  CK to DQS +/-150 ps, "from the UltraScale device to the DIMM"; Table 44 (p. 68) address to CK +/-8, ck_p/n
  2 ps: ddr4 pack `topologies.dimm`. Tables 40/41 (DDR3 DIMM, p. 67) have the same numbers but cover
  UltraScale; the ddr3 pack is 7 series. UG586 p. 178: RDIMM recommended 450-750 ps, allowed 0-1,600 ps, and
  "the total ... propagation delays from the FPGA to the memory components on the DIMM must be accounted
  for": it cannot be judged at the socket, so ddr3 `topologies.dimm` reports the lag without a limit.
  Not modelled: DIMM impedance (Table 38, p. 66: DQS 66 ohm) and total lengths (Table 42, pp. 67-68).

Owner action left: board-level limits in boards/*/constraints.yaml (10, "skewgate triage screen"
and Lattice values) and the DDR3 pair-skew / impedance-tolerance rows above.

zynq-ps-ddr3 (phase-27/01d, D-141): UG933 v1.13.1 (2019-03-14) read in the scratchpad; Table 5-9
(p. 65) DDR3/3L DQ/DM to DQS +/-10 ps and address/control to CK +/-10 ps, both including package
delay; p. 65 "Route the CK traces to be equal to or longer than the DQS traces per byte lane" is
used as CK minus DQS delay >= 0 (a length rule read as delay). No P-N pair value in UG933.
