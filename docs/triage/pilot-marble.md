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

## The history of the design (74/03)

13 layouts, all with the project's own stackup and constraints from init; KiCad's DRC left out. The 8 files of KiCad 5 were converted with
`kicad-cli pcb upgrade`, as our error message says (27 s for all).

| Layout | skew + pair | Reference plane: errors / warnings | Layer role | Notes |
| --- | --- | --- | --- | --- |
| 2020-05-22 fan-out done | none | none | 0 | 523 open nets, as expected; no bus to measure yet |
| 2020-06-19 routing done | 80 + 5 | 37 / 5 | 0 | largest skew 83 ps; three ground planes not poured yet |
| 2020-06-22 lengths matched | 35 + 2 | 2 / 8 | 7 | 51 of the 85 are gone, 34 stay, 3 are new |
| 2020-06-26 pairs matched | 35 + 2 | 2 / 8 | 7 | the same |
| v1.0, 2020-08 | 36 + 2 | 2 / 8 | 7 | first release |
| v1.1 to v1.3, 2021-09 to 2022-09 | 36 + 2 | 0 / 0 | 6 | the files hold no zone fills; filled by KiCad 10, the same 2 errors |
| v1.4 to v1.4.1, 2023 | 36 + 2 | 2 / 8 | 5 | |
| v1.4.2 to v1.4.4, 2024-04 to 2025-06 | 36 + 2 | 2 / 8 | 2 | |

Tier 1 takes 5 to 10 s, tier 2 without KiCad's DRC 7 to 24 s, both with three runs at a time.

Would it have helped?
- **Yes, on the day after routing.** 51 of 85 delay findings on that layout are things the designers corrected themselves three days later. The check
  finds the right things. (The 37 plane errors do not count: they only say that planes were still to be poured.)
- **After that it says the same for five years.** No release touched the memory's routing, and the 38 findings are in all nine built versions. The boards
  are in use, so 38 errors are not 38 faults: the limits leave room that this design used up, or the package accounts for it.
- **One thing is worth a question to the designers.** After the matching most nets of a byte lie in groups that agree to 0.1 mm, on the copper alone. Six are far off:
  DQ9, DQ14 and DQ15 are 8.5 to 9.6 mm longer than their strobe, DQ52, DQ55 and DQ63 3.0 to 3.5 mm. The matching itself added 7.8 to 12.2 mm to the first three.
  Whether this was meant cannot be seen in the file.
- What the later releases did correct (supplies, footprints, level translators, connectors, silkscreen) is outside of what skewgate checks.

For step 04, the most disturbing first:
1. **"0 error" where the main check did not run.** A file without a stackup, as all of KiCad 5 are, skips t1.skew, and the report's head says
   `findings: 0 error`, exit code 0; init says nothing about it. The same for zones without a fill: said in the middle of the report, not by init.
2. On KiCad's default stackup t2.impedance must not judge; one line that says what to enter instead.
3. DRC violations that the project excludes are not findings; say how many there were.
4. t2.impedance on pieces shorter than the way out of the BGA, and t2.layer_role on tracks inside a via.
5. Skew without the package file: 38 errors that nobody can decide. Say so once and high up, not at the end of each message.
6. A finding 0.004 ps over the limit ("shorten by 0.00 mm").
7. `lib_footprint_issues`, silkscreen and text among the findings of a high-speed check: count them in one line.
8. `skewgate diff` and `--baseline` know a net by its name. From v1.3 to v1.4 the memory's nets moved to another sheet: 60 new and 51 gone, though the
   copper is the same, and every verdict of a reviewer would be lost.

## After step 04a (74/04a, D-310)
- v1.0, no stackup: `MISSING: t1.skew ...` under the counts, and init asks for the stackup. v1.1, no fills: the same for t2.reference_plane.
- v1.4.4: all impedance findings are info, and the two t2.layer_role findings on tracks inside a via are gone. The two edge violations that the project
  excludes are counted in the note of t2.kicad_drc.

## After step 04b (74/04b, D-311, D-312)
- `skewgate diff` from v1.3 to v1.4 at tier 2: 12 new, 3 gone, 53 same, where 0.29.0 had 60 new and 51 gone; 48 findings are matched under the new sheet's name.
  The 12 and 3 are planes and impedance: v1.3 has no fills, so its planes are outlines.
- The head of the report says once that 38 delay findings may change with the package delays, and how to write them with Vivado.
- Findings within 0.1 mm of their limit are counted per cause. They stay errors: the limit is AMD's, and we have no source for a margin.

## With the package delays (2026-12-29)
The owner's Vivado file for xc7k160tffg676-2 stays outside the repo (D-096).
- 76 delay findings instead of 38: 4 are gone, 42 are new. A calculation of our own from track lengths and the file agrees (59 data nets over 5 ps, skewgate 60).
  The copper alone is matched; the package differs by 28 to 47 ps within a byte. The package does not explain the small findings, as we had expected.
- UG586 allows more below the highest rate (Tables 68 and 69, pp. 178-180). For a 1600 FPGA with 1600 memory: 5 ps at 1600 Mb/s, 67.6 at 1333 (one net
  over), 150 at 1066 (none). init and the ddr3 pack know the first alone and do not ask for the rate. The rate of this board is not in its files.
- So the question to the designers comes first: which rate, which module, and was the package counted?
- With `data_rate` (75/01), for a 1600 FPGA and module: 76 findings at 1600 Mb/s, 7 at 1333 (DQ9 and six pairs), 6 at 1066 (the pairs, whose 2 ps UG586 does not give).
