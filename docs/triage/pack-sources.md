# Rule-pack sources (phase-8/01)

Status of every limit in rules/*.yaml against its cited document. "seen (summary)" means the
value matches an automated read of AMD's web edition whose page body came back only as a
machine summary, not verbatim text: corroborated, not verified. `verified: true` is set only
after the owner (or a verbatim read) confirms the number on the page.

AMD docs portal (docs.amd.com) renders pages with scripts; plain downloads return no content,
so the owner's PDF copy is the practical way to verify.

| Pack | Limit | Value | Cited page (revision) | Status |
| --- | --- | --- | --- | --- |
| ddr3 | DQ/DM to DQS, per lane | +/-5 ps | UG586 v4.2 (2024-11-13), DDR3 SDRAM, Trace Lengths | seen (summary) |
| ddr3 | address/command/control to CK | +/-25 ps | same page (8 ps noted as optimal target) | seen (summary) |
| ddr3 | CK and DQS P-N pair skew | 2 ps | not on Trace Lengths or PCB Information pages | open: find the source or drop the limit |
| ddr3 | single-ended / differential impedance | 40 / 80 ohm +/-10 % | not on the pages read | open |
| ddr4 | DQ to DQS / addr-cmd to CK / pairs | 5 / 8 / 1 ps | UG583 v1.26, DDR4 SDRAM | not read |
| ddr4 | impedance | 40 / 80 ohm +/-10 % | UG583 v1.26 | not read |
| artix7 | VCCO per IOSTANDARD | table | UG471 v1.10, ch. 1 | not read |

Also on the UG586 DDR3 Trace Lengths page (summary), not checked by skewgate today:
CK to DQS delay window 0 to 1600 ps (recommended 150-1600 ps for components/UDIMMs,
450-750 ps for RDIMMs); package delay to be added to trace length (Vivado `write_csv`);
relaxed DQ-DQS / CK-address limits at lower data rates (tables in the page).

Owner action: open UG586 (DDR3 Trace Lengths, PCB guidelines), UG583 (DDR4) and UG471
(VCCO table) and confirm or correct each row; then set `verified: true` in the packs.
