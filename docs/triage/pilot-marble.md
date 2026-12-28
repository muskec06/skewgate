# Pilot: Marble (phase 74)

Counts and what skewgate has to learn from them. This page does not judge the design; the board is in use, and a finding says how far a
measured value is from a published limit.

## The board (74/01, D-308)

| | |
| --- | --- |
| Board | Marble, a carrier board for accelerator electronics, Lawrence Berkeley National Laboratory with Warsaw University of Technology |
| Source | https://github.com/BerkeleyLab/Marble, tag v1.4.4 (a426777), design/Marble.kicad_pcb, 44 MB, KiCad 6 |
| License | CERN OHL v1.2; the files stay outside this repo |
| Parts | AMD XC7K160T-FFG676, 204-pin DDR3 SO-DIMM socket, two FMC connectors; 12 layers, 1,006 footprints, 37,380 track segments, 3,664 vias |

Why this one:
- Built and used, by its README for two projects of the US Department of Energy, meant for hundreds of units. Not used in any phase before.
- 9 releases from 2020 to 2025 and 146 commits that touch the layout. The DDR work can be followed: fan-out done, routing done, lengths
  matched, pairs matched. What the designers corrected themselves is a judge that is not us.
- The packs for it (ddr3, 7series) were read from AMD's guides long ago, so the pilot tries the product and not a new pack.

Looked at and not taken: logicbone and TrellisBoard (ECP5, DDR3: one prototype revision each), ulx4m (many versions, small board).

## First run with 0.29.0, nothing written by hand

`constraints init`, then `check --tier 1` and `--tier 2`. Recorded before any code was changed.

| | |
| --- | --- |
| init | 4.5 s; packs ddr3 and 7series, U1 and SK1 found; DDR3 limits for components, not those for a DIMM socket |
| Tier 1 | 11 s with start-up; 19 findings, all t1.skew |
| Tier 2 | 162 s, of these 162 in KiCad's DRC; 503 findings: 19 t1.skew, 7 t2.impedance, 9 t2.reference_plane, 2 t2.layer_role, 466 from KiCad |

What stands out, before any finding is judged:
1. The memory's nets lie on two sheets: data, masks and addresses are `/FPGA/DDR3_*`, strobes, clock and commands `/SDRAM/DDR3_*`. init took the
   first prefix alone. So no byte was compared with its strobe, the commands not at all with the clock, and all 16 strobe nets and the
   clock pair were left out. init did say that the strobes were missing, eight times over.
2. The socket SK1 was not recognized as a DIMM socket: its footprint is named after the maker's part number.
3. The stackup in the board file is KiCad's default, 11 dielectrics alike. The project has its own table with others. The report says so in its last
   line, under "not checked", while seven impedance findings rest on it.
4. 466 of 503 findings are KiCad's: 199 of them about footprint libraries that are not on this machine.

## Finding by finding (74/02)

Two faults of ours were fixed first (D-309): a bus whose nets lie on several sheets is one bus, and a socket called by its maker's part number is a
socket. init then gives 19 groups instead of 10; each byte is measured to its strobe and the commands to the clock.

| v1.4.4, KiCad's DRC left out | first run | after the fixes |
| --- | --- | --- |
| t1.skew | 19, to the best window of each byte | 36, to the strobe or clock |
| t1.pair_skew | 0, no pair was found | 2 |
| t2.impedance | 7 | 13, the pairs too |
| t2.reference_plane | 9 (2 errors) | 10 (2 errors) |
| t2.layer_role | 2 | 2 |

Checked by scripts of our own that share no code with skewgate (a regular expression over the file, shortest way over the copper; points on the
tracks against the filled ground areas):

| Findings | Verdict |
| --- | --- |
| 38 skew | The routed lengths are right: 113 of 116 nets agree to 0.05 mm, the others to 0.4 mm. 35 of 38 are over the limit in both; the 3 others are within 0.4 ps of it, as is one net that only our script finds. **What they mean cannot be decided**: AMD's limit includes the way inside the FPGA's package, and Vivado's file for xc7k160tffg676 is not here. Three data nets are 59 to 68 ps longer than their strobe, which such a file may explain. |
| 13 impedance | **6 wrong, 7 of little use.** The 6 on inner layers rest on KiCad's default stackup. With the project's own table 5 others come instead: 4 for pairs, now 93 ohm where it was 69 (target 80), and one on 0.02 mm. The 7 on outer layers stand for straight pieces of 1.5 mm at most, some of 0.00 mm. |
| 10 reference plane | Right. Every net has about 1.3 mm without ground at its own two vias, which skewgate leaves out; what these ten have on top agrees to 0.1 mm. |
| 2 layer role | Right and of no use: 0.04 mm and 0.01 mm of track, left inside a via. |
| 466 from KiCad | 5 are exclusions the designers entered in the project (3 courtyards, 2 board edges), and we show them as errors. 5 clearances are short by 0.0008 mm at most. 199 are about libraries that are not on this machine; 158 are about silkscreen and text. |

The skew findings are the same with the project's stackup as with KiCad's default one.

For step 04, the most disturbing first:
1. On KiCad's default stackup t2.impedance must not judge; one line that says what to enter instead.
2. DRC violations that the project excludes are not findings; say how many there were.
3. t2.impedance on pieces shorter than the way out of the BGA, and t2.layer_role on tracks inside a via.
4. Skew without the package file: 38 errors that nobody can decide. Say so once and high up, not at the end of each message.
5. A finding 0.004 ps over the limit ("shorten by 0.00 mm").
6. `lib_footprint_issues`, silkscreen and text among the findings of a high-speed check: count them in one line.
