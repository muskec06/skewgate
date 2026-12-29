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
| lpddr4 | data (DQ/DM) to DQS | +/-5 ps | UG583 Ch. 2 Table 54, p. 78 (Table 67 with ECC, p. 92: same) | verified (phase-52/01) |
| lpddr4 | address/command/control to CK of the channel | +/-8 ps | UG583 Table 54, p. 77 | verified |
| lpddr4 | CK_T/CK_C and DQS_T/DQS_C | 2 ps | UG583 Table 54, p. 78 | verified |
| lpddr4 | CK to DQS0/1 (clock lag) | -500 to 2500 ps | UG583 Table 54, p. 78 | verified |
| lpddr4 | impedance (main PCB, L1) | 39 / 76 ohm +/-10 %, breakout 50 / 86 ohm | UG583 Tables 48 to 52, pp. 73-76; DRAM breakout 52 / 88 ohm not modelled | verified |
| polarfire-lpddr4 | data to DQS | 50 ps | Microchip PolarFire Family Memory Controller User Guide rev. H (2025-05), web edition, 7.4.2.4 | verified (phase-53/01) |
| polarfire-lpddr4 | address and control | 50 ps | same, 7.4.2.4: "must not exceed 25 ps-50 ps"; the wider value, each net to CK | verified |
| polarfire-lpddr4 | CK to DQS (clock lag) | -100 to 100 ps | same, 7.4.2.4: CLK/CA/control group to DQ/DQS group | verified |
| polarfire-lpddr4 | trace length | 330 ps | same, 7.4.2.3: "below two inches", at 6.5 ps/mm | verified, converted |
| polarfire-lpddr4 | impedance | 45.5 / 91 ohm +/-20.9 % | same, 7.4.2.3: 40/80 or 50/100 ohm; one band over both, 10 % added | verified, band is ours |
| polarfire-ddr3 | DQ, DM to DQS | +/-25 ps | Microchip PolarFire Family Memory Controller User Guide rev. H (2025-05), web edition, 7.1.1.2 | verified (phase-54/01) |
| polarfire-ddr3 | address and command to CK | +/-100 ps | same, 7.1.1.2 | verified |
| polarfire-ddr3 | impedance | 45.5 ohm +/-20.9 %, 95.5 ohm +/-15.2 % | same, 7.1.1.2: 40 to 50 and 90 to 100 ohm, 10 % added each side | verified, band is ours |
| polarfire-ddr4 | DQ, DM to DQS | +/-25 ps | same, 7.3.2.1 | verified (phase-54/01) |
| polarfire-ddr4 | address and command to CK | +/-100 ps | same, 7.3.2.1 | verified |
| polarfire-ddr4 | impedance | 50 / 100 ohm +/-10 % | same, 7.3: "typically" 50 and 100 ohm; tolerance added | verified, tolerance is ours |
| ddr4 | impedance (main PCB, L1) | 39 / 76 ohm +/-10 % (was 40 / 80) | UG583 Table 24, p. 53 (data L1); address L1 36 ohm and breakouts 50 / 86 ohm not modelled | verified, corrected |
| artix7 | VCCO per IOSTANDARD | 28 standards | UG471 Table 1-55, Output column, pp. 98-100 (compared by script, all match; all HR or Both) | verified |
| altera-ddr3 | data to DQS | +/-10 ps | Altera EMIF handbook vol. 2 (683385, 17.0), 2.6.2 Table 33 | verified (phase-55/02) |
| altera-ddr3 | address, command to CK | +/-20 ps | same, and 2.6.3 | verified (phase-55/02) |
| altera-ddr3 | CK_P/CK_N | 2 ps | same, 2.6.2 Clock Routing | verified (phase-55/02) |
| altera-ddr3 | CK minus DQS | at least 0 ps | same, 2.6.3 | verified (phase-55/02) |
| altera-ddr3-balanced | data to DQS | +/-10 ps | Altera EMIF handbook vol. 2 (683385, 17.0), 2.2.4 | verified (phase-55/02) |
| altera-ddr3-balanced | address, command to CK | +/-50 ps | same, General Routing | verified (phase-55/02) |
| altera-ddr3-balanced | CK_P/CK_N | 2 ps | same, Clock Routing | verified (phase-55/02) |
| efinix-lpddr4 | data to DQS | 75 ps | Efinix UG-PCB-DDR-TI v1.2 and UG-PCB-DDR-TZ v1.0, Table 4, p. 12 | verified (phase-55/02) |
| efinix-lpddr4 | address, command to CK | 100 ps | same | verified (phase-55/02) |
| efinix-lpddr4 | CK minus DQS | 0 to 350 ps | same, and Table 3, p. 6 (> 0) | verified (phase-55/02) |
| efinix-lpddr4 | CK and DQS pairs | 1 ps | same, p. 13 | verified (phase-55/02) |
| efinix-lpddr4 | total length | 500 ps | same, Table 3: 2.5 inch, 1 ps = about 5 mil | verified, converted |
| efinix-lpddr4 | impedance | 40 / 80 ohm +/-10 % | same, Table 3 | verified (phase-55/02) |
| gowin-ddr3 | data to DQS | 6.6 ps | Gowin TN662-1.3.2E, 4.4.6, p. 27: +/-20 mil, 40 mil wide | verified, converted at 165 ps per 1000 mil |
| gowin-ddr3 | address, command among themselves | 6.6 ps | same | verified, converted at 165 ps per 1000 mil |
| gowin-ddr3 | CK and DQS pairs | 1.65 ps | same: 10 mil | verified, converted at 165 ps per 1000 mil |
| gowin-ddr3 | impedance | 50 / 100 ohm +/-10 % | same, 4.4.7 | verified (phase-55/02) |

Notes:
- UG583 covers UltraScale-class devices; the DDR4 board uses a Kintex-7, for which MIG has no
  DDR4 support. The pack is the closest vendor guidance, recorded in its header.
- UG583 Table 10 (p. 26) shows "DQ to DQS ±5" only as an example of the constraint format; the
  DDR4 limit is Table 26.
- UG586 Trace Lengths, p. 178: CK to DQS window 0 to 1,600 ps is checked since phase-26/03
  (`t1.clock_lag`, ddr3 pack `dqs_pair`, D-135); the recommended 150-1,600 ps (components/UDIMMs)
  and 450-750 ps (RDIMMs) are not used. Limits at lower rates: Tables 68 and 69 since
  phase-75/01 (`data_rate`, D-313).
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

## Limits per data rate (phase-75/02)

Each guide searched for a table of skew limits below the highest rate. Every number in a pack was read from the text of the PDF by a program and
looked over on the page.

| Guide | Limits per rate | In |
| --- | --- | --- |
| UG586 v4.2 (7 series, DDR3) | Tables 68 and 69 | ddr3 |
| UG583 v1.29 (UltraScale) | Appendix B: DDR3 Tables 157 and 158, DDR4 Tables 159 and 160 | ultrascale-ddr3, ddr4 |
| UG583, LPDDR4 | none: Appendix B has DDR3, DDR4, RLDRAM 3 and QDR | lpddr4 keeps one set |
| UG933 v1.13.1 (Zynq-7000 PS) | Appendix A: DDR3 A-1 and A-2, DDR3L A-3 and A-4 (used, D-314), LPDDR2 A-5 and A-6 (no pack) | zynq-ps-ddr3 |
| Altera, Efinix, Gowin, Microchip PolarFire (documents listed on this page) | none found | one set each |
| ST AN5122, AN5692, AN5724; TI's guides for AM62x, AM62A, AM64x, J722S | none found | one set each |

UG583 Table 158 gives 150 ps for the address where FPGA, memory and rate are all 800 Mb/s, while Table 34 gives 8 ps; the pack keeps what is printed.

## Other FPGA makers (phase-55/01)

Read on 2026-12-25 on the makers' own sites. "Verbatim" numbers; conversions are said. Vendor files are not in the repository (D-096).

| Maker, families | Document | DQ, DM to DQS | Address, command to CK | CK to DQS | Inside pairs | Impedance |
| --- | --- | --- | --- | --- | --- | --- |
| Altera Arria 10, Cyclone 10 GX, Stratix V, Arria V GZ; DDR3 | EMIF handbook vol. 2 (683385, 17.0, 2023-03-06), 2.6.2 Table 33 and 2.6.3; same text in 683106 11.4.4 (Arria 10) and 683663 6.4.4 (Cyclone 10 GX) | +/-10 ps | +/-20 ps at each component | CK not shorter than DQS | +/-2 ps (CK) | none given: 2.2.3 asks for a simulation |
| Altera Cyclone V, Arria V; DDR3 | same handbook: 2.6.2 sends families without write leveling to the DDR2 table, 2.2.4; vol. 3 (683841) 1.17: the leveling chains do not apply to Arria V and Cyclone V | +/-10 ps | "all data, address, and command signals" +/-50 ps | "should closely match", no number | +/-2 ps (CK) | none given |
| Altera; LPDDR2 | same handbook, 4.1.4 Table 40 | +/-10 ps | +/-20 ps | +/-50 ps | +/-2 ps | none given |
| Efinix Titanium; LPDDR4, LPDDR4x | UG-PCB-DDR-TI v1.2 (12/2022), Tables 3 and 4 | 75 ps | 100 ps | 350 ps, CK longer than DQS | under 1 ps | 40 / 80 ohm +/-10 % |
| Efinix Topaz; LPDDR4 | UG-PCB-DDR-TZ v1.0 (12/2024), Tables 3 and 4 | 75 ps | 100 ps | 350 ps, CK longer than DQS | under 1 ps | 40 / 80 ohm +/-10 % |
| Gowin GW2A, GW3A, GW5A; DDR2, DDR3 | TN662-1.3.2E (05/28/2026), 4.4.6 and 4.4.7 | +/-20 mil, DQS longest | group +/-20 mil; clock 250 mil (42 ps) longer than the average of the others | groups +/-50 mil | 10 mil | 50 / 100 ohm +/-10 % |

No usable numbers: Lattice Nexus (CertusPro-NX, MachXO5-NX), FPGA-IPUG-02127 for IP v2.8.0 was searched, it has no board rules; Efinix Trion
(DDR3, LPDDR3), its guide's pages are gone from the site.

What to keep in mind for the packs:
- Altera calls its table recommendations and "not hard requirements", and measures from ball to ball; the FPGA's package counts above 800 MHz.
- Efinix calls its skew table "for reference only"; the FPGA's package length has to be counted.
- Gowin gives lengths and the speed with them: 1000 mil are about 165 ps. +/-20 mil are 3.3 ps, 10 mil 1.65 ps.
- Efinix Table 3 has tighter lengths (address +/-30 mil) and names Table 4 as "actual delay requirement"; Table 4 counts.

Chosen for packs: Altera DDR3 with and without write leveling, Efinix LPDDR4, Gowin DDR3. Public KiCad boards: two with
Efinix and LPDDR4, none found with DDR3 beside an Altera or Gowin part (phase-55/03; the hits of a first code search were false). LPDDR2 is not read by init.

## Processors (phase-71/01)

Looked up on 2026-12-27. ST's three PDFs were downloaded from st.com without an account and read; of the others only what a search showed.

| Maker, family | Document | Opens without an account | Numbers | Public boards (KiCad files) | Verdict |
| --- | --- | --- | --- | --- | --- |
| ST STM32MP13x, 15x | AN5692 Rev 1 (January 2023), AN5122 Rev 3 (February 2019) | yes | for every group, as lengths | 3, 2 fully routed, DDR3/3L | chosen |
| ST STM32MP2 | AN5724 Rev 4 (December 2025) | yes | for every group, as lengths | 4, 2 with every memory net routed, LPDDR4 | chosen |
| TI AM62x and relatives | SPRAD06C (March 2025), SPRAD66B | yes, on ti.com | yes, in ps with the package | none (two AM335x, an older part with other rules) | next candidate; no board to try it on |
| NXP i.MX 8M | hardware developer's guides (IMX8MMHDG and others) | not known: found as copies in NXP's forum | in ps, not read | 4 with i.MX 8 or 9, 3 older ones | open: where the guide is offered has to be looked at |
| Rockchip RK35xx | none found on the maker's own site | - | - | at least 7 | not usable: no source to cite |

ST's numbers, verbatim. "Trace length = substrate length + via length + board track length"; a pair counts as (N + P) / 2. No speed is given.

| Limit | STM32MP15x and 13x; DDR3/3L, LPDDR2/3 | STM32MP2; DDR3L, DDR4, LPDDR4 |
| --- | --- | --- |
| DQ, DQM to DQS of the byte | +/-40 mil (1.016 mm) | +/-56 mil (1.42 mm) |
| DQS against CLK | DQS 0 to 590 mil (14.986 mm) shorter | +/-475 mil (12.06 mm); STM32MP21 +/-872 mil (22.17 mm) |
| address, control against CLK | 0 to 40 mil (1.016 mm) shorter | +/-140 mil (3.55 mm) |
| CLK, longest | 4.72 inch (12 cm) | - |
| second memory against the first | 1300 mil (33.02 mm) at most | 1378 mil (35 mm) at most |
| LPDDR4 CLK of channel A against B | - | +/-570 mil (14.5 mm) |
| inside a pair | no number; equalizing is "not allowed" | the same |
| impedance | 55 / 100 ohm +/-10 % (AN5122 5.3, AN5692 6.3) | 55 / 100 ohm +/-10 % (AN5724 6.3) |
| Pages | AN5122 6.1 to 6.3, pp. 24-26; AN5692 7.1, 7.2, pp. 18-19 | AN5724 7.1 to 7.3, pp. 18-19 |

Package lengths (phase-71/04). ST keeps them in Excel files inside its "DDR memory routing examples" zips. On 2026-12-27 st.com and
wiki.st.com did not answer, so their terms could not be read and nothing was downloaded: open. A trial with one public board that stores
them for the 436-ball package (32 pads, 2.2 to 10.3 mm; within a byte up to 3.6 mm apart, the limit is 1.42 mm), put on another board
with the same part: the verdict changed for 8 of 18 data nets (5 findings went, 3 came). The board that stores them has no finding with
them and 9 without. Hence D-297.

What 71/04 found on the public boards (7 files, 6 with tracks to the memory; counts only):

| Fault or cause | Before | After |
| --- | --- | --- |
| skew and lag against nets not routed yet (3 boards; other makers' boards too, 131 KiCad files looked at) | 8 lag findings on one, 2 on another | 0; nets named as not checked. All such nets of ten boards are open for t1.open_net as well |
| memory nets over the memory's supply plane | 25 reference_plane findings on one board | 1 |
| no stackup in the file | t1.skew skipped | 22 of 71 nets judged, the others need via lengths |
| no die length on the pads | errors | warnings, groups listed as not decided |
| impedance 55 / 100 ohm | up to 6 findings per board | true against ST's number: these boards were drawn for other targets |

Also asked for, no number that a tier 1 check can take: data on the top layer only, address on the bottom layer, spacing S-3S "wherever possible".

## Processors, second family (phase-72/01)

Looked up on 2026-12-27. TI Sitara AM6x is chosen (D-300).

| Maker, family | Document | Opens without an account | Numbers | Public boards | Verdict |
| --- | --- | --- | --- | --- | --- |
| TI AM62x, AM62Lx | SPRAD06C (March 2025) | yes, PDF on ti.com | DDR4 and LPDDR4 | 2 routed, DDR4 (BeaglePlay, PocketBeagle 2) | chosen |
| TI AM62A, AM62P, AM62D | SPRAD66B (December 2024) | yes | LPDDR4 | none | chosen, no board |
| TI AM64x, AM243x | SPRACU1A (June 2021) | yes | DDR4 and LPDDR4 | none | chosen, no board |
| TI J722S (AM67x, TDA4VEN, TDA4AEN) | SPRACN9F (August 2024) | yes | LPDDR4 | 1 routed, LPDDR4 (BeagleY-AI) | chosen |
| NXP i.MX 8M | IMX8MPHDG Rev 1.2 (January 2026) and others | no: nxp.com marks it "Account Required"; the copies in NXP's forum are older (Rev 0, 2021) | not read | 4 or more routed | open: needs an account of the owner and a look at its terms |
| Microchip SAMA7 | AN4598 (SAMA7G54) | yes | impedance only, no length or skew | 1 | not usable |

The three boards are on openbeagle.org as Allegro files (BeaglePlay as an Altium file too), CC BY 4.0 (PocketBeagle 2: CC BY-SA 4.0).
`kicad-cli pcb import` reads all of them; the files from Allegro come without a stackup and show many shorts in t1.short that were
looked at in 72/03 (below). The boards stay outside the repo.

TI's limits. Skew in ps; "board" is processor pin to memory pin, "die" is with the processor's package, never the memory's.

| Limit | DDR4: AM62x, AM64x (board) | LPDDR4: AM62x (die) | LPDDR4: AM62A, P, D (die) | LPDDR4: J722S (DQS and data: die) | LPDDR4: AM64x (board) |
| --- | --- | --- | --- | --- | --- |
| DQ, DM to DQS of the byte | 2 | DQ up to 150 longer, 49 shorter | DQ up to 150 longer, 50 shorter | 25 at most; DQS must be the shorter one (0 to 150) | 2 |
| DQS P to N | 0.4 | 1.5 | 1.5 | 0.75 | 0.4 |
| CK P to N | 0.8 (0.4 per piece) | 0.75 | 0.75 | 0.75 | 0.4 |
| address, control to CK | 4 | +/-312.5 | +/-75 | 60; among themselves 30 | 3 |
| CK minus DQS | - | 0 to 3 tCK | 0 to 3 tCK | at least 0 | - |
| longest net | 500 | 450 | 250 | 300 | 500 |
| vias per net: CK and address / data | 3 / 2 | 3 / 2 | 4 / 2 | 4 / 2 | 3 / 2 |
| Pages | SPRAD06C 19-21; SPRACU1A 18-20 | SPRAD06C 27-29 | SPRAD66B 15-17 | SPRACN9F 16-18 | SPRACU1A 27-29 (3 also among the addresses) |

Impedance, point to point: 40 ohm single, 80 ohm differential, +/-10 % (SPRAD06C Table 1-1, p. 5; SPRACN9F Table 1-1, with 35/70 and 70/140 ohm for
the branches of a T). Ground is preferred as the reference; the memory's supply is allowed.

Settled in 72/02 (D-301):
- (Replaced in 72/03, D-302.) The ps of the DDR4 tables stand for lengths: "1ps can be equated to 5 mils", stripline equivalent, microstrip
  divided by 1.1 (SPRAD06C p. 20 notes 10 and 12). The DDR4 pack has them as mil, with `microstrip_factor: 1.1`.
- LPDDR4 limits on AM62x and AM62A/P/D hold for a simulation; a layout tool should aim at less than 20 % of them (SPRAD06C p. 28 note 5). The
  packs take the limits and say so.
- A limit with two sides is `max_skew` with `min_skew`. The packs with "die" count the package; without package delays their findings are warnings.
- SPRAD06C and SPRAD66B print the package delay of every DDR signal, per package. TI allows use "only for development of an application that
  uses the TI products", so the tables do not go into the repo (D-096); a user can hand them over as a file, by ball or by pin function.

Seen on the three boards (phase-72/03, D-302, D-303). Counts are about the files and skewgate, not about the designs:
- Allegro files with blind, buried or stacked vias: `kicad-cli pcb import` makes them all through vias. The shorts (399 and 1,524) lie at such
  vias, and KiCad's own DRC reports shorts there too. 155 and 656 vias have another net's track in their hole; the report now says so under "not checked".
- The same board from Allegro and from Altium: 2 shorts in both, at connector pads whose inner-layer size was probably lost. From Allegro 31 more came
  from two ground planes without a net; the net is now taken from the vias in them. From Altium one ground plane was poured again without its
  net: that layer counts as not known now (open nets 21, now 12). The 12 left are supply areas the converter left without a fill.
- With TI's DDR4 ps held against the solved delay 9 data nets of one board were over by up to 1.4 ps; as lengths none is.
- Files from Allegro have no stackup, so nets with vias are not judged there; with an assumed stackup, in a copy outside the repo, all groups are.
- Package delays: no public board with an AM62x or AM62A and LPDDR4 was found, so no verdict on them could be compared.

## LPDDR5 and DDR5 (phase-73/02)

Looked up on 2026-12-28. AMD Versal is chosen, for both memories (D-305).

| Maker, family | Document | Opens without an account | Numbers | Verdict |
| --- | --- | --- | --- | --- |
| AMD Versal | UG863 v1.12 (2026-06-16) | yes, pages on docs.amd.com | LPDDR5/5X and DDR5: skew, impedance, length, vias | chosen |
| Altera Agilex 5, Agilex 7 M | 821801, 772538 (26.1.1, 2026-08-11) | partly: the pages on intel.com and two addresses of 821801 lead nowhere; 772538 opens | the DDR5 skew table is a picture; LPDDR5 not read | later, by eye from the page |
| TI, AM6x and Jacinto | SPRAD66B, SPRACN9F, SPRAD06C | yes | LPDDR4 and DDR4; no LPDDR5 guide found | none |
| Rockchip RK3576, RK3588 | - | no guide of the maker found | - | none |
| NXP i.MX 95, i.MX 943 | hardware guides | not found without an account (phase-72/01) | not read | open, as for i.MX 8M |
| JEDEC JESD209-5, JESD79-5 | the memories' standards | not opened | - | not used |

Limits of UG863, read from the text of the pages; the figures were not read. Skew in ps, "a to b" is a minus b, with the package of the
Versal part ("Include Adaptive SoC package delays for all skew calculations").

| Limit | LPDDR5/5X | DDR5 |
| --- | --- | --- |
| DQ, DMI of the byte to WCK | -50 to +50 | - |
| DQ, DMI (DM) of the byte to RDQS (DQS) | 0 to +80 | -50 to +50 |
| CA to CK | -50 to +50 | -50 to +50, with CS |
| CS to CK | -20 to +20 | as CA |
| CK to the strobe | WCK to CK -50 to +50 | CK to DQS -149 to +1796; DIMM -150 to +150 |
| P to N of CK, WCK, RDQS, DQS | 2 | 2 |
| longest net: command, CK / data | 2000 / 2000 mil | 10000 / 5000 mil; DIMM data 4000 mil |
| vias per net: command, CK / data, strobes | - / 2 | 2 x devices + 2 / 2 |
| impedance, single / differential | 40 / 75 ohm +/-10 % | 40 / 75 ohm +/-10 % |
| under the parts, with tolerance, at most | 55 / 100 ohm | 60 / 120 ohm |

Pages: [LPDDR5 skew](https://docs.amd.com/r/en-US/ug863-versal-pcb-design/Timing-Constraint-Rules-for-LPDDR5/5x-Signals), [LPDDR5 physical](https://docs.amd.com/r/en-US/ug863-versal-pcb-design/Physical-Design-Rules-for-LPDDR5/5x-Signals),
[DDR5 skew](https://docs.amd.com/r/en-US/ug863-versal-pcb-design/Timing-Constraint-Rules-for-DDR5-Signals), [DDR5 physical](https://docs.amd.com/r/en-US/ug863-versal-pcb-design/Physical-Design-Rules-for-DDR5-Signals),
[rules for all memories](https://docs.amd.com/r/en-US/ug863-versal-pcb-design/Required-Memory-Routing-Guidelines-for-All-Interfaces).

- The sign is not written on the two skew pages. The page of rules for all memories speaks of the "relative delay to the target", and its DDR4
  example (both limits negative: the clock is the longer one) fits a minus b. Read again in 73/03a: no sentence gives a
  formula; that example and "CK having a skew of -149 ps to the DQS" are what a minus b rests on.
- LPDDR5 has two references per byte, WCK and RDQS: two groups with the same data nets.
- Blind or back-drilled vias are required for LPDDR5 (rule 6). No check looks at via stubs; the pack must say so.

Public boards, all outside the repo:

| Board | Memory | Controller | Use |
| --- | --- | --- | --- |
| a computer module, 14 layers, routed | LPDDR5, 315 balls | Rockchip RK3576 | from `init` to the report; AMD's limits are not its maker's |
| antmicro lpddr5-testbed, Apache-2.0 | LPDDR5, 315 balls | none: edge connector | the memory's balls |
| antmicro ddr5-testbed, Apache-2.0 | DDR5, 82 balls | none: edge connector | the memory's balls |
| antmicro sodimm-ddr5-tester, Apache-2.0 | DDR5 SO-DIMM slot | Kintex-7 | DIMM limits |
| antmicro ddr5-tester, Apache-2.0 | DDR5 RDIMM slot | Artix UltraScale+ | DIMM limits |

The pack on these boards (73/03a), on the RK3576 module: found by its balls; every byte, CA, CS and pair is within UG863's limits except
data to RDQS, where 24 of 36 nets are up to 29 ps earlier than their RDQS (limit 0; the package is not known, so warnings). The other
findings on memory nets are gaps over ground, on layers that lie directly on other signal layers, and widths off 40 or 75 ohm.
On the testbed one RDQS pair is 0.5 mm over 2000 mil.

The DDR5 pack (73/03b): the two testers were designed before these limits were read here and for other controllers, so a finding says how
far they are from UG863, not that they fail. No controller package is known, so all skews are warnings.
- RDIMM slot: every nibble and command net within 50 ps. Byte 0 of one half is 110 to 114 mm long
  (limit 4000 mil, 101.6 mm), so its two strobes come 150 to 172 ps too late after the clock. The lengths were added up again by a separate script: the same.
- SO-DIMM slot: one strobe 9 ps outside the clock window, 6 nets of 3 groups up to 78 ps beyond +/-50 ps, 10 pairs 2.4 to 6.7 ps apart
  (limit 2).
- Soldered x8 memory on an edge connector: skews within the limits. LBDQ is not measured, because a 0 ohm resistor splits it at the memory
  under another name. 28 nets have gaps over ground: the outer tracks run over a VDDQ plane. With VDD and VDDQ as references 13 warnings
  of short gaps are left. Init's note names one supply only, here VDD.
- Impedance: tracks of 0.1 mm come out near 49 ohm and 84 to 97 ohm, where UG863 wants 40 and 75.
Not covered: DDR5 is not read by its balls, as only one board shows the 82-ball package.

No open KiCad board with a Versal part and one of these memories was found. The first two boards name all 74 signal balls of the LPDDR5
package alike, so two independent designs agree on the table of balls.

## Crosstalk screen: edge rate and noise limit (phase-31/01, D-158)

Searched 2026-12-22 for values that t2.crosstalk can cite on DDR3/DDR4 lanes. Edge rate: found. Coupled-noise
ratio for DDR lanes: not found. Nothing goes into a pack or a committed board.

| Document | What it says | Usable |
| --- | --- | --- |
| Micron 1Gb DDR3 (Rev. L 03/13), Table 47, p. 69 | SRQse max 6 V/ns between VREF -/+ 0.1 x VDDQ (5 V/ns when other DQ of the lane switch along) | edge: 0.2 x 1.5 V / 6 V/ns = 50 ps |
| Micron automotive 4Gb DDR3L (Rev. J 06/2022), Table 46, p. 66 | same maximum, window -/+ 0.09 x VDDQ | edge: 0.18 x 1.35 V / 6 V/ns = 40 ps |
| Micron TN-41-13 (DDR3 point to point) | crosstalk as time in the budget example (47 ps / 42 ps) | no: not a noise ratio |
| UG583 v1.29, UG586 v4.2, UG933 v1.13.1 | spacing and ground vias; no ratio | no |
| Lattice FPGA-TN-02038 rev 2.1 | 2W spacing; no ratio. FPGA-TN-02032: slew rate varies, no value | no |
| TI SPRAD06C (AM62x) | FEXT/NEXT "recommended to be under 25dB" up to 3x Nyquist, "not pass or fail tests" | no: S-parameter in frequency, not a share of the swing in time |
| Intel EMIF pages (search results only; the Agilex 5 crosstalk page does not open) | spacing 3 x H; length rules without crosstalk margin | no |
| E. Bogatin, EDN Rule of Thumb #19 (2014-11-19) | "as a rough starting point, keep the crosstalk from all sources to less than 5% the signal swing" | general rule for single-ended nets, not DDR |

Not looked up: the DDR4 output slew rate in a DDR4 data sheet, and IBIS edges of the FPGAs.

Trial with 50 ps and 5 % on the DQ/DM lanes (nothing committed). The DDR4 tester got the
DDR3 edge too. "Solved": each net's summed aggressors with the 2D cross-section solve, as tier 3 does.

| Board | Findings | Nets over 5 %, screen | Nets over 5 %, solved | Largest solved | Closest gap held for less than Lsat |
| --- | --- | --- | --- | --- | --- |
| artix-dc-scm | 72 | 18 of 18 | 15 | 28.0 % | 18 of 18 pairs |
| butterstick | 73 | 18 of 18 | 18 | 25.6 % | 13 of 17 pairs |
| data-center-dram-tester | 93 | 63 of 64 | 13 | 12.2 % | 56 of 64 pairs |
| zynq7035-som | 119 | 69 of 72 | not finished (stopped after 16 min) | - | not measured |

(Last column: each net's strongest same-layer pair; length with a distance within 1.2 x of the smallest one.)
The screen and the solve take a pair's smallest gap for its whole coupled length. Where that gap is held for
less than the saturation length the figure is too high, so these rows could be called neither true nor false.

Screen repeated in phase-32/01, each piece at its own gap (D-160; same 50 ps and 5 %):

| Board | Findings | Nets over 5 % | Median per net | Largest | Pairs placed in time |
| --- | --- | --- | --- | --- | --- |
| artix-dc-scm | 72 -> 53 | 18 -> 18 of 18 | 86.8 -> 40.0 % | 109.8 -> 85.2 % | 151 of 211 |
| butterstick | 73 -> 66 | 18 -> 18 of 18 | 49.6 -> 49.6 % | 56.2 -> 51.1 % | 0 of 212 (two DRAM pads per DQ net) |
| data-center-dram-tester | 93 -> 73 | 63 -> 54 of 64 | 12.5 -> 10.3 % | 41.4 -> 41.0 % | 260 of 399 |
| zynq7035-som | 119 -> 58 | 69 -> 50 of 72 | 17.2 -> 7.5 % | 38.9 -> 24.1 % | 297 of 339 |

Tier-3 solve repeated in phase-32/02 with the same pieces (D-161). "Before": one solve at the closest gap for the
whole coupled length. The screen was at or above the solve for every aggressor of all 172 nets.

| Board | Nets over 5 %: screen | solve before | solve now | Median solve before -> now | Largest now | Solves per net |
| --- | --- | --- | --- | --- | --- | --- |
| artix-dc-scm | 18 of 18 | 15 | 8 | 15.2 -> 4.3 % | 16.0 % | 5.9 |
| butterstick | 18 of 18 | 18 | 18 | 24.0 -> 24.5 % | 39.2 % | 27.3 |
| data-center-dram-tester | 54 of 64 | 13 | 5 | 1.6 -> 0.8 % | 8.1 % | 16.5 |
| zynq7035-som | 50 of 72 | 48 | 13 | 6.9 -> 2.5 % | 10.9 % | 8.6 |

In this trial butterstick's DQ nets, with three pads, counted all pieces as if in one place.

Repeated in phase-34/02 with arrival times on nets of three to eight pads (D-170); the screen is again at or above
the solve for every aggressor of all 172 nets:

| Board | Pairs placed in time | Median screen | Findings | Nets over 5 %: solve | Median solve | Largest solve |
| --- | --- | --- | --- | --- | --- | --- |
| artix-dc-scm | 151 -> 183 of 211 | 40.0 % | 53 -> 52 | 8 -> 7 of 18 | 4.3 % | 16.0 -> 15.2 % |
| butterstick | 0 -> 190 of 212 | 49.6 -> 40.7 % | 66 -> 51 | 18 -> 17 of 18 | 24.5 -> 17.9 % | 39.2 -> 29.0 % |
| data-center-dram-tester | 260 -> 266 of 399 | 10.3 % | 73 | 5 of 64 | 0.8 % | 8.1 % |
| zynq7035-som | 297 -> 302 of 339 | 7.5 % | 58 | 13 of 72 | 2.5 % | 10.9 % |

Address nets of the two Zynq boards, with joined nets as one victim (phase-36/01, D-177; same trial values). The screen
is at or above the solve for every aggressor solved. The times are from the direct solve of
phase-37/01 (D-181); before it the first row took 783 s with the same values.

| Board | Coupled length seen: before -> now | Nets solved | Aggressors | Median screen | Median solve | Largest solve | Time, 4 cores |
| --- | --- | --- | --- | --- | --- | --- | --- |
| zynq7020-som | 489 -> 652 mm | 24 of 24 | 48 | 4.4 % | 1.1 % | 2.7 % | 1 s |
| zynq7035-som | 2 -> 2647 mm | 48 of 48 | 113 | 15.3 % | 7.2 % | 13.9 % | 6 s |

Result: no committed board gets the screen. The limit is still not cited for DDR (D-158), and the screen flags
most nets that solve under 5 % (artix-dc-scm 10 of 18, tester 49 of 64, zynq7035-som 37 of 72).

Needed before a board can use the screen (as written in phase 31): noise added up along the route at the gap of each piece, and a
limit from the board's own noise budget.

## Pieces with no known place on the route (phase-38/03)

On stubs, loops and nets with more than 8 pads the arrival time of a piece is not known, and its pair counts as if all
coupling were in one place. How much can that matter? Trial of phase-38/02 (50 ps, 5 %), solved values. "Can drop" counts the
victims over 5 % that would fall to 5 % or less if the unplaced pieces gave no noise at all: more than any better model can gain.

| Board | Victims | With such a pair among the summed | Over 5 % | Can drop at most | Largest change (%) |
| --- | --- | --- | --- | --- | --- |
| artix-dc-scm | 18 | 3 | 7 | 0 | 10.2 -> 9.0 |
| butterstick | 18 | 6 | 17 | 1 | 13.5 -> 4.8 |
| DDR4 tester | 64 | 46 | 5 | 3 | 8.1 -> 4.1 |
| zynq7035-som | 120 | 54 | 41 | 2 | 9.7 -> 4.7 |
| zynq7020-som | 24 | 9 | 0 | 0 | 3.0 -> 2.0 |

At most 6 of 70 findings depend on it, all on the safe side, and no board runs the check (D-158). The model stays (D-186).

Repeated in phase-39/01 with the corrected solve (D-189), victims over 5 % solved / by the bound: artix-dc-scm 7 / 18,
butterstick 17 / 18, data-center-dram-tester 6 / 54, zynq7035-som 46 / 100, zynq7020-som 0 / 12. No solved value is above
its bound.
Medians of the address-lane trial of phase 36 with it, bound / solved: zynq7020-som 4.9 / 1.2 % (4.4 / 1.1 % before),
zynq7035-som 14.9 / 7.1 % (15.3 / 7.2 %).

With the solder mask (phase-40/02, D-193) the solved counts of the five boards stay at 7, 17, 6, 46 and 0; the wider bound
sends 106 victims of zynq7035-som and 16 of zynq7020-som to the solve (100 and 12 before). Medians of the
address-lane trial, bound / solved: zynq7020-som 5.7 / 1.2 %, zynq7035-som 15.6 / 7.1 %.
- PolarFire LPDDR3, no pack (same guide, 7.2.1.2): data group +/-25 ps, CK, CA and CS within +/-30 ps, CA and CK to the data lanes +/-350 ps.
