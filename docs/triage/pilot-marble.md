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
