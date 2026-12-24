# Blind runs (phase 49)

Public boards that nobody had run through skewgate before, taken as they are: `constraints init`, then tier 2 with the file init
wrote. The boards stay outside this repository. The tables are about skewgate, not about the boards: a finding on a board
in work says nothing about its design.

## First round (2026-12-24, skewgate 0.10.0)

| Board | Commit, license | Parts | State of the routing |
| --- | --- | --- | --- |
| orangecrab-fpga/orangecrab-hardware r0.2.1 | c511d56, CERN-OHL and MIT files | LFE5U-25F, MT41K64M16 | complete |
| OLIMEX/OLINUXINO A64-OLinuXino rev H | 85eee9c, no file at the root | Allwinner A64, 2 x K4B4G1646Q | complete |
| OLIMEX/OLINUXINO STMP157-OLinuXino-LIME2 rev B1 | 85eee9c, as above | STM32MP157, 2 x K4B4G1646D | complete |
| Bogdan8266/h616-board H616_DDR3 | a36f341, CERN-OHL-P-2.0 | Allwinner H616, K4B8G1646D | 1 net open |
| Bogdan8266/h616-board H616_LPDDR4 | a36f341, CERN-OHL-P-2.0 | Allwinner H616, LPDDR4 | 10 nets open |
| jpmlima/scalingRF | 902eab1, CERN-OHL-P-2.0 | XC7Z020, 2 x MT41K256M16 | in work, 812 nets open |
| syabyr/xc7z020_devboard xc7z010_ddr3 | 1fccc09, none | XC7Z010, DIMM socket | no tracks yet |

| Board | init reads the file | Memory bus found | Lanes with their strobe | Tier 2 time |
| --- | --- | --- | --- | --- |
| OrangeCrab | no (KiCad 5) | no: `RAM_D0`, `RAM_LDQS-` | 0 of 2 | 4 s |
| A64-OLinuXino | no (KiCad 5) | no: `/S0SDQ0` | 0 of 4 | 8 s |
| STMP157-OLinuXino | no (KiCad 5) | no: `/S0SDQ0` | 0 of 4 | 7 s |
| H616 DDR3 | yes | yes, 16 bits; addresses `SA0` missed | 0 of 2: `SDQS0N` | 8 s |
| H616 LPDDR4 | yes | no pack for LPDDR4 | - | 3 s |
| scalingRF | yes | yes, 32 bits | 0 of 4: `DDR_DQS_P0` | 26 s |
| xc7z010_ddr3 | no (KiCad 5) | yes, 64 bits | 0 of 8: `DDR_DQS_P0` | 1 s |

No crash. KiCad 5 files were read after `kicad-cli pcb upgrade` on a copy.

## Problems, most boards first

1. **Strobes: 0 of 24 lanes** on the six DDR3 boards. Two boards put the lane number after the P or N (`DQS_P0`), three
   have the bus named in ways of problem 2, one writes `SDQS0N` without an underscore. KiCad itself takes all of these as pairs.
2. **Bus names without `_` before the signal**: `/S0SDQ0`, `/S0SA0` (two boards), `/DRAM/SA0` next to `/DRAM/DQ0` (one), data
   nets called `RAM_D0` (one). Skew, impedance and reference planes were not checked on three boards for this reason.
3. **KiCad 5 files** (four boards) are refused. The message names KiCad 10, not the one command that does it.
4. **DRC without the project file**: a board without its `.kicad_pro` is judged by KiCad's default rules, about 1,600
   findings on each of three boards. The report does not say so. The upgrade of a KiCad 5 board writes no project file.
5. **Limits of an FPGA vendor on another maker's controller**: on H616 the DDR3 pack's limits (UG586) are used and nothing says that
   the controller is not the one they were written for.

