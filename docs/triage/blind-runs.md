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

## Second round (2026-12-24, code of afd94bd, not changed for these boards)

| Board | Commit, license | Parts | State of the routing |
| --- | --- | --- | --- |
| KazmirFahrier/gx85-ecp5-fpga-board | f6e620d, own text | LFE5UM5G-85F, 2 x MT41K64M16 (two ranks) | complete |
| juliancoy/zynqPCB | 5cb7c70, MIT | XC7Z020, 2 x MT41K256M16 | complete |
| lusher00/stm32mp135-ddr3l-linux-som | bea7a0f, none | STM32MP135, MT41K256M16 | in work, 209 nets open |
| vd-rd/sbc_allwinner_a13 | d2f264b, none | Allwinner A13, DDR3L x16 | complete |
| servomouse/A13_test_project | 6428543, none | Allwinner A13, AS4C256M16D3 | complete |

Also run, without a DRAM or with an unfinished net list: RasmusStagsted/ArtixDevBoard 800523e, AAWO/CPArti-FPGA-Development-Board
67110ed, leesanghun-droid/Zynq_TEST_PCB 4ec4bb4, andreadamiano/LTE-Companion-Board 5e8c6b9. No crash; init and tier 2 took 28 s at
most.

### What init gets right, measured

The truth does not use net names: all these DRAMs are x16 parts in the 96-ball package, whose balls have fixed functions. Counted per
DRAM: data nets in a lane with only their own byte, strobes and masks of that byte, address, command and control nets in the
command group, and the clock pair as its reference. A strobe or clock counts only when both nets are found as a pair.

| | Data | Strobes | Masks | Address, command | Clock |
| --- | --- | --- | --- | --- | --- |
| First-round boards, 0.10.0 | 48 of 128 | 0 of 16 | 4 of 16 | 24 of 128 | 2 of 8 |
| First-round boards, after 02a-02c | 128 of 128 | 14 of 16 | 16 of 16 | 101 of 128 | 7 of 8 |
| **Second-round boards, 0.10.0** | 80 of 112 | 10 of 14 | 8 of 14 | 73 of 124 | 5 of 7 |
| **Second-round boards, after 02a-02c** | 96 of 112 | 10 of 14 | 12 of 14 | 96 of 124 | 5 of 7 |
| First-round boards, after 03b | 128 of 128 | 16 of 16 | 16 of 16 | 128 of 128 | 8 of 8 |
| Second-round boards, after 03b | 96 of 112 | 12 of 14 | 12 of 14 | 100 of 124 | 6 of 7 |

The first-round rows leave out the board with a DIMM socket. The fixes were made for the first-round boards; the second-round rows
show what they are worth elsewhere, and that is less: no strobe more.

### What is left

6. **Names mislead.** On OrangeCrab the pair `RAM_LDQS` is on the DRAM's UDQS balls, beside D8 to D15. After 02b init pairs
   it with D0 to D7. No name rule can see that; the balls can.
7. Pairs named `DDR3_CK` and `DDR3_~{CK}` are not pairs for skewgate (A13_test_project).
8. Lower-case names with `-`: `ddr-d13`, `ddr-dqs0-` (sbc_allwinner_a13): no bus found.
9. `DDR_CASN`, `DDR_CSN`, `DDR_RASN`, `DDR_WEN` are not taken as command nets (stm32mp135).
10. Addresses under another prefix than the data (H616, first round).

### After 03b

Init now compares its groups with the balls and lists the nets whose names say something else under `names` (D-226); problems 6, 7, 9
and 10 are gone on these boards. The two rows "after 03b" are no blind numbers: 03b was written with both rounds in view, and it reads
the same ball table the count uses. They show that the result reaches the constraints, not how init does on the next board.
One board stays without groups, sbc_allwinner_a13: its data nets end at resistor arrays between memory and controller. Init says so.
Its lane nets on both sides of the arrays would have to be joined first.

A trial that the ball table cannot decide alone: on the four boards here with DDR3 x16 memories every bus net was given a name that says
nothing (`/bus/w17`). Init found all 45 groups again, with the same nets, reference nets and limits as with the real names, on
zynq7035-som for two buses with two memories each (since 03c; scripts/gate_phase49.py repeats it).

Since 50/01 sbc_allwinner_a13 has its groups too: 16 of 16 data nets, 2 of 2 strobes and masks, the clock, and every command net but
one of the count's 24. Second reason besides the arrays: its teardrops, which the file keeps as zones, made each signal look like a supply.
