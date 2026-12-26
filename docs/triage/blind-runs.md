# Blind runs (phases 49 to 51)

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

## Third round (2026-12-24, code of d07d7e4, not changed for these boards)

Twenty-three boards that were found by a code search for DRAM part numbers and taken when they had a board file, whatever they looked
like. Twenty have DDR3 x16, one DDR4 x16, two LPDDR4.

| Board | Commit, license | Parts |
| --- | --- | --- |
| TheSilentDefender/artix-som | f5bdf40, none | Artix-7, MT41K256M16 |
| WA1CYB/SDR_Gen2 | a425e88, MIT | Zynq-7000, 3 x MT41K256M16 on two buses |
| LZajmi/Artix-7-FPGA-Dev-Board | 487da39, Apache-2.0 | Artix-7, AS4C256M16D3 |
| qfreiman/qsbc-zero | e540941, GPL-3.0 | MT41K256M16 |
| a1wolfe/iMX6-BareBones | 29bee25, none | i.MX6, MT41K256M16 |
| zephray/NekoInk mainboard_gen1 | 9bb86a9, CERN-OHL-P-2.0 | MT41K256M16 |
| usbarmory/usbarmory mark-one, mark-two-gamma | aea8b3c, no file at the root | i.MX53 and i.MX6, MT41K256M16 |
| kitspace-forks/reform-kintex-som | 901e4d3, none | Kintex-7, 2 x IS43TR16512B |
| retraux-design/accelerator-devkit | 67d1b1b, Apache-2.0 | ECP5, MT41K128M16 |
| Bonafide116/rfsom01 | 9573cf1, none | Zynq-7000, 2 x AS4C256M16D3 |
| ndarash93/SBC | f820c9e, none | IS43TR16640C |
| antmicro/ecp5-dc-scm | 0019313, Apache-2.0 | ECP5, AS4C256M16D3 (same maker as artix-dc-scm) |
| rkarl2/Zynqinator | b4525bd, AGPL-3.0 | Zynq-7000, 2 x MT41K256M16 |
| TechyGuy17/kryptokrona-mini-miner | 77e707f, none | DDR3 x16 |
| theBrutzler/NiXPi | 7219a76, none | 2 x MT41K256M16 |
| robotman2412/pixieboard som | 2f600e9, none | Artix-7, 2 x AS4C256M16D3 |
| boobalakrishnan08/Arty100T | af31ba8, none | Artix-7, MT41K128M16 |
| ts-manuel/iMX6-Demo-Board | f1a40c0, GPL-3.0 | i.MX6, MT41K256M16 |
| vd-rd/sbc_nxp_ls1012a | e364c84, none | LS1012A, MT41K512M16, all parts twice in the file |
| sprhawk/leaf-rv1126 | 5f7762e, none | RV1126, 2 x K4A4G165WE (DDR4) |
| johonkanen/agilex3_soc_control_card | 7868647, MIT | Agilex 3, LPDDR4 |
| drandyhaas/HaasoscopeProMax | 8c0b211, MIT | LPDDR4 |

No crash. Init took at most 6 s, tier 2 at most 115 s, nearly all of it KiCad's DRC.

| DDR3 boards of the third round | Data | Strobes | Masks | Address, command | Clock |
| --- | --- | --- | --- | --- | --- |
| 0.10.0 | 128 of 448 | 12 of 56 | 8 of 56 | 115 of 518 | 5 of 28 |
| **now** | 448 of 448 | 54 of 56 | 56 of 56 | 503 of 518 | 25 of 28 |

Seventeen of the twenty boards are complete. Command nets are counted when they have more than one pad and are not on a supply; masks
likewise.

**What the count is worth.** Init and the count use the same ball table, so the count shows that the groups follow the table, not that
the table is right. That was checked apart: on 26 of the 28 memories the file has pin functions from the designers' own symbols,
87 to 95 per part, and not one names another function for a ball. The other two have none (usbarmory).

The DDR4 board has no table; its symbol says what each ball is. Data 32 of 32, strobes 4 of 4, masks 4 of 4; of the commands the nets
of U8 but three, and none of U7.

### Problems

11. NXP's pair names `DRAM_SDQS0` and `DRAM_SDQS0_B` are no pair for skewgate, also when `names` says so (usbarmory mark-one).
12. Unused nets of another sheet (`DDR3_A1` beside `DDR3_ADDR1`) hold the names init wants to give; it gives up (rfsom01).
13. With two controllers on the same nets the second one is taken as the memory (sbc_nxp_ls1012a).
14. Endpoints with the memory first when it has more pads on the bus than the controller has (iMX6-BareBones).
15. DDR4 nets named after both functions, `A14_~{WE}`, fit no pattern (leaf-rv1126).
16. Series resistors of 49.9 Ohm are above the 47 Ohm limit for series parts, so U7 behind them has no command group (leaf-rv1126).
17. Pairs in lower case, `ddr_ck_p`, are none (sbc_nxp_ls1012a); init then left a name in the file that no net has.

### After 03a

All six and 17 are fixed (D-230). Twenty-three boards again: data 448 of 448, strobes 56 of 56, masks 56 of 56, commands 518 of 518,
clocks 28 of 28, and both memories of leaf-rv1126 have their command group. gx85 of the second round now has its two clocks and all 28
commands. These numbers are not blind any more; the table above is.

### After 51/02

DDR3 x8 and DDR4 have ball tables (D-232). The one for DDR4 x16 agrees with the pin functions of both memories of leaf-rv1126 on every
ball that has one. The counts above stay but for iMX6-BareBones: `ODT1`, `CKE1`, `CS1` and `A15` go to test points there and are left
out now, so three of the 518 commands. No board up to here had DDR3 x8 or DDR4 x8; those tables rest on symbols.

## Fourth round (2026-12-24, code of cafab32, not changed for these boards)

Found by a code search for DRAM part numbers and signal names in schematics. Ten boards have memories init can read, nine others have
LPDDR4, x4 memories or none.

| Board | Commit, license | Memories |
| --- | --- | --- |
| bbenchoff/UltrascaleSBC | cf042b5, none | DDR4 x16, 2 x H5ANAG6NCJR |
| manvalan/MuonScope SchedaH616 (RK3568) | 87b2df0, none | DDR4 x16, K4AAG165WA |
| ALENOC/DDR-Modules-Reference-Design UDIMM 1Rx8 | 385b65a, CERN-OHL-S-2.0 | DDR4 x8, 8 x MT40A2G8SA, edge connector |
| Jegeva/FuzzyDuck | 55b1008, none | DDR3 x8, MT41K512M8DA |
| akielaries/signalmesh_CAD MAIN_COMPUTE_BOARD | 029aa18, none | DDR3 x16, MT41K256M16 |
| HexFud/OptiLogic-16-Pro | 0f2228b, none | DDR3 x16, MT41K256M16 |
| KOEGlike/meko | 95e1275, GPL-3.0 | DDR3 x16, MT41K256M16 |
| WesleyVong/oscope compute_module | ce975c7, none | DDR3 x16, MT41K256M16 |
| kscz/imx6_dev | 6dcd955, none | DDR3 x16, no tracks |
| scrameta/mega_videl | 7933dbf, none | DDR3 x16, 2 x MT41K256M16LY |

| Ten boards of the fourth round | Data | Strobes | Masks | Address, command | Clock |
| --- | --- | --- | --- | --- | --- |
| 0.11.0 | 216 of 232 | 27 of 29 | 27 of 29 | 214 of 242 | 18 of 19 |
| **now** | 232 of 232 | 29 of 29 | 29 of 29 | 242 of 242 | 19 of 19 |

All ten are complete, and most were with 0.11.0: their net names are usual ones. The two that were not are the RK3568 board (nothing
found by names) and FuzzyDuck (`DDR_NCAS`). Seven of the ten files have pin functions from the designers' symbols; none names another
function for a signal ball. The UDIMM has none, so the DDR4 x8 table is checked on a board by its net names only. For DDR3 x8 there is
one board with one memory, for DDR4 five memories in x16 and eight in x8, those of leaf-rv1126 included.

Also run: ALENOC RDIMM 128 GB (36 memories x4, no table: no groups), CopperPilot/tau-zero-rpi-clone 769210b, jncronin/gk 32c2781,
aqsnyder/fusion_nods 72a9356, qfreiman/qsbc f59a2f5, jmh8231-Dev/mes-main-board 5e13bb5, theBrutzler/BrutzelBoy_V2 4e502a9 and
zephray/Sharket 077676c (LPDDR4), hamedroghani/ZU64DR_RFSOC_KiCad f3a4607 (no tracks; KiCad cannot load the file for its DRC, and the
report says so). No crash; init took at most 5 s, tier 2 at most 122 s.

### Problems

18. The LPDDR4 bus of tau-zero-rpi-clone got the DDR3 pack and with it DDR3 limits, because its nets are called `DDR_DQ0`.
19. The memories of the UDIMM were taken for a DIMM socket, as their footprint is called `FBGA-78_..._DIMM`; limits for a socket followed.
20. A board with LPDDR4 was told that "fewer than 8 nets fit"; the reason was not said.

All three are fixed (D-233): a bus with `CA0` to `CA5` and no address nets gets no pack and a note that says why.

## Fifth round, LPDDR4 (2026-12-24, code of cfde5ad, not changed for these boards)

Found by a code search for LPDDR4 signal names and part numbers in KiCad files. Licenses were read first: one board whose license
allows home and research use only was left out. Fourteen boards have the 200-ball package.

| Board | Commit, license | Memories |
| --- | --- | --- |
| antmicro/lpddr4-testbed | 93e67cf, Apache-2.0 | MT53E1G32D2NP, channel A, edge connector |
| antmicro/arvsom | ec9ef74, Apache-2.0 | 2 x MT53D1024M32D4DT |
| antmicro/osm-l-bmc-som | 241e7d2, Apache-2.0 | MT53E2G32D4DE |
| antmicro/polarfire-som | 1c787f6, Apache-2.0 | MT53D512M32D2 |
| groupgets/kimchi-micro | 1afeb30, CERN-OHL-S-2.0 | MT53E256M32D2DS |
| nzevh/barebones | 90c73e0, CERN-OHL-S-2.0 | 2 x K4UCE3Q4AA |
| Gherkin/stm32mp2-core | 8d8814f, none | MT53E1G32D2FW, no tracks |
| GoTouchGra55/GREG SBC | b2c9d9c, MIT | K4F6E3S4HM |
| animede/arm | 1fef595, Apache-2.0 | MT53E1G16D1, channel A |
| emb3rcia/spark-nas | d091c69, CERN-OHL-W-2.0 | B3221XM3BDGVI, few tracks |
| johonkanen/efinix_soc_board | e69d9a7, none | H9HCNNN8KUMLHR |
| WilliamSanchez/Hardware IMX8MQ, IMX8ML_plus | e377d88, none | IS43LQ32256A; MT53E1536M32D4DT |
| midarubiccube/RK3576 | 97a5f60, none | LPDDR4/4X |

| Fourteen boards, 30 channels | Data | Strobes | Masks | Command | Clock |
| --- | --- | --- | --- | --- | --- |
| cfde5ad (blind) | 464 of 480 | 50 of 58 | 58 of 58 | 203 of 238 | 26 of 30 |
| **now** | 480 of 480 | 56 of 58 | 58 of 58 | 238 of 238 | 30 of 30 |

The truth is the ball map (`LPDDR4_BALLS`), counted per channel. Pin functions in the designers' symbols, on 12 boards, name the same
signal for every ball, spelling apart. Two bytes of one board have strobes that end at the memory; they count for their data only. Eleven
boards were complete in the blind run, thirteen are now. Also run: antmicro/lpddr4-test-board 5c8b5d3 (memory on a socketed module, so
no LPDDR4 package on this board). No crash; init took at most 7 s, tier 2 at most 60 s.

Limits and notes: all fourteen got the lpddr4 pack and the note that its limits are AMD's, which is right, as none has an AMD controller.

### Problems

21. `DQS0_t_a` (lower-case channel) and `DQS0P_A` (no `_` before the side) were not read as pairs: two boards had no pair for any strobe
    or clock. Fixed, in the pack's groups too.
22. A channel whose strobe names differ between memory and controller was not seen at all, with its 16 data nets. Fixed: the data nets
    decide, and init names the strobes that reach no other part.
23. The HyperRAM of lpddr4-test-board got the DDR3 pack because it has eight `DQ` nets. Fixed: fewer than 16 data nets
    need a strobe (`DQS`) or addresses beside them (D-238).
24. `DQ_S0_TA`/`DQ_S0_CA` is no pair by name: `relative_to` names one net, and init says so. One board only; left as it is.

The boards of the earlier rounds have the same counts as before.

## Sixth round, Altera, Efinix and Gowin (2026-12-25, code of b89033f, not changed for these boards)

Looked for KiCad boards with these FPGAs and DDR memory by part number and repository name. The code search leaves out large files, so
schematics and repositories were searched. Found: two boards with Efinix and LPDDR4; no board with DDR3 beside an Altera or Gowin part.
Four boards with these FPGAs and other memories were run to see what init makes of them. The two Efinix boards were in the fourth and
fifth round, with AMD's limits; new for them is the maker's pack alone, so their counts are no blind result.

| Board | Commit, license | FPGA, memory | Blind | Now |
| --- | --- | --- | --- | --- |
| aqsnyder/fusion_nods main-board | 09fc159, none | Ti180, IS43LQ32256B (LPDDR4) | efinix-lpddr4; all right | same |
| johonkanen/efinix_soc_board | e69d9a7, none | Ti135, H9HCNNN8KUMLHR (LPDDR4) | efinix-lpddr4; all right | same |
| DanimanX/Replicant-Analog-Card | 1fa12d4, GPL-3.0 | Cyclone V, IS42S16320F (SDR SDRAM) | altera-ddr3-balanced: wrong | no pack |
| MiSTle-Dev/Boards mistle_gw3a_20 | 79257ef, none | GW3A, MT48LC16M16A2 (SDR SDRAM) | gowin-ddr3: wrong | no pack |
| jemkox/kut-1 | 6af9239, MIT | GW5A, 8-bit PSRAM | gowin-ddr3: wrong | no pack |
| marqs85/ossc_pro_hw | de843c1, CERN-OHL-P-2.0 | Cyclone V, MT42L32M32D1 (LPDDR2), no tracks | no pack: right | same |

"All right" is against the ball map: 64 of 64 data nets, 8 of 8 strobes, 8 of 8 masks, 18 of 18 commands, 4 of 4 clocks on the two boards.
Tier 2 ran on both in 8 s and 3 s. So the Altera and Gowin DDR3 packs are tested on built boards only.

### Problems

25. SDR SDRAM and PSRAM got the DDR3 pack and its limits. Fixed: without a net called DQS and without a
    memory known by its balls there is no DDR pack; fewer than 16 data nets need addresses or a strobe pair, not one strobe net (D-246); init says what it saw. A HyperRAM board of the fourth round is right now as well.
26. A board whose pads store both die lengths and die delays was told that the package does not count; the delays did count. Fixed.

init's file for 105 boards of all rounds: two differ from the blind code's, the HyperRAM board and the note of problem 26.

## What the summary shows first (phase-56/02, 2026-12-25)

Tier 2 without KiCad's DRC on the 58 boards of the third to fifth round that got a memory pack, each with the file `constraints init` wrote for it. The
five "worst" of 54 boards with own findings:

| | Before | Now |
| --- | --- | --- |
| Entries against a value init guessed | 113 of 266 | 38 of 266 |
| Boards (of 51 with cited limits broken) whose five were all guesses | 15 | 0 |
| Different causes shown | 98 | 151 |

## What init asks for (57/02)

`constraints init` on 105 public boards of the rounds above: 7 `check:` lines at the median, 13 at most, all alike. The same lines now come
in two kinds (D-252): what to fill in first (4 at the median, 5 at most), then init's own choices (3 and 9). The written files are the same
byte for byte and no line was lost.

## Via notes against an own count (57/03)

The notes of D-251 on 105 public boards: no crash, at most 3 s for both together (a 12-layer board with 3779 vias). 46 boards have a via
stub on a group net; a separate script that reads the file text and shares no code with skewgate computed the longest stub of all 2701 group
nets of these. 44 boards agreed on every net, two on none. Problems found:

27. **A dielectric of several sheets was read as its first sheet.** KiCad writes the further sheets inside the same stackup layer, after the
    word `addsublayer`; 5 of 105 boards have such layers. Via lengths, inner-layer impedance and speed were computed for a stackup that is
    too thin. Fixed (D-253); all 46 boards agree now. On one board 13 impedance findings and one skew finding were false and are gone.
    None of the boards in this repository has such a layer; their findings are the same as before.
28. **No stackup looked like no stub.** Ten boards give no layer thicknesses; a stub there counted as 0 mm, so t2.via_stub with a `max_stub`
    found nothing and called itself done. It now counts as not run when it measured nothing and lists vias it could not measure.
29. **Stubs over the whole board thickness** on 14 boards: vias used on one layer alone (an unfinished route or a test point). Measured
    right; the note now says so.

## Copper the reader left out (58/01)

What KiCad writes on copper and skewgate/board/load.py did not take, on the 105 public boards that init reads (items with a net; of these on
nets of a group; boards):

| Item | With a net | On group nets | Boards | Now |
| --- | --- | --- | --- | --- |
| Lines, arcs, rectangles, circles, polygons drawn on copper | 202 | 7 | 13 | read as tracks and zones (D-255) |
| Pads of a drawn shape (custom) | 622 | 0 | 48 | read as their anchor; named when on a group net |
| Pads whose copper is off the hole | 60 | 0 | 6 | named when on a group net |
| Vias without their unused pads | 7855 | 752 | 12 | no effect on what is measured |
| Back-drilled vias, pad stacks per layer, curves | 0 | 0 | 0 | named when on a group net |
| Graphics of footprints on copper | 0 | 0 | 29 | they carry no net |

30. **Drawn copper was no connection.** Supply areas drawn as polygons left their nets open for skewgate: 52 false `t1.open_net` errors on
    five boards are gone, and one clock pair with drawn pieces has its spacing measured. Two new ones are the rest of nets with more gaps.

KiCad's own list of unconnected items on the same boards names the same nets as `t1.open_net` in 2757 cases; about 24 nets are open for
skewgate alone and about 30 for KiCad alone. Step 58/02 looks at these.

Step 58/02 found why nets were open for skewgate alone, and fixed all but one kind:

31. **A custom pad was only its anchor.** Its drawn shapes are areas of copper now (7 of the 12 boards concerned).
32. **A long pad joined a fill only by its centre.** The whole pad counts now, rounded corners cut straight.
33. **Two fills that meet along an edge** were two pieces; a common stretch of 0.01 mm or more joins them, a single point does not.

On 104 boards `t1.open_net` and KiCad's unconnected items now differ in these nets only: one via that reaches less than 0.01 mm into a pad
(KiCad joins it, skewgate does not: 0.01 mm is less than drill tolerance); tracks and arcs whose ends miss each other by nanometres (KiCad
leaves them open, their copper overlaps); and boards saved with unfilled zones, whose outlines count as copper here (D-203). In all,
75 false `t1.open_net` errors are gone since 58/01; the findings of the nine boards here are the same.

Step 58/03 read 88 public boards twice: the KiCad file with one reader, `kicad-cli pcb export ipc2581` of it with the other.

| compared | the same on | the rest |
|---|---:|---|
| vias, place by place | 88 of 88 | |
| routed length per net and layer | 78, then 80 | our IPC-2581 reader (34), our KiCad reader (37); left: one net renamed by the export, pens and rounded corners of drawn rectangles on supply nets (up to 4 mm) |
| nets with gaps (6171 the same) | 72, then 84 | our IPC-2581 reader (34, 35); four boards saved with unfilled zones, which the export leaves out |
| findings of tiers 1 and 2, with the constraints `init` writes | 67, then 70 | 18 below; die lengths, which the format lacks, left out |

34. **Shapes from the dictionary of an IPC-2581 file** (rectangles, circles, polygons with a net, custom pads) were not read at all.
35. **A pad at 45 degrees lost its angle** there and counted as its inscribed circle.
36. **Teardrops counted as supplies** there: no signal went on through a series resistor. The file marks them.
37. **A track free of solder mask** (`(layers "B.Cu" "B.Mask")`) had no layer in the KiCad reader (1 track on 88 boards).
38. **An empty board file** gave "0 findings"; it is refused now.

What stays different comes from the export: boards without a stackup get one made up (10: every dielectric the same, er 4.5, now named in "not
checked", also in the 8 KiCad files that carry it), unfilled zones are gone (6), pads without a net are gone, so that stale fills show less (2).
Colons in net names become underscores there, and pads that lie on each other count as one.

The line about a made-up stackup also comes up on a board of this repository: artix-dc-scm has seven dielectrics of 0.1857 mm with er 4.5.
Its findings on impedance and delay rest on that stack.

Steps 59/01 and 59/02 read the public IPC-2581 files that never were KiCad files: Altium exports (revisions A and B) and those of Cadence
Allegro (test cases of the IPC-2581 consortium and BeagleBone Black). The files stay outside the repository.

| file | written by | pads | vias | open nets before | now | what is left |
|---|---|---:|---:|---:|---:|---|
| switch_board, PCB2, LDO-PCB, two bus boards | Altium | 17-68 | 0-14 | "0", without any pad | 0 | |
| testcase 1 | Allegro | 8111 | 5516 | 9 | 0 | 7 nets not judged: four negative planes without a net |
| testcase 5 | Allegro | 3835 | 2817 | 8 | 0 | 4 nets not judged, as above |
| testcases 6, 9, 12 | Allegro | 238-4467 | 143-2250 | 0 | 0 | |
| testcase 10 | Allegro | 1746 | 1759 | 16 | 4 | supply pads with no copper of their net near them in the file; 12 nets not judged |
| testcase 3 | Allegro | 487 | 108 | 5 | 5 | supply pads with no track, via or area in the file |
| testcase 11 | Allegro | 312 | 177 | 3 | 3 | two pads on one layer, their tracks on another; one more pad not joined |
| BeagleBone Black | Allegro | 1710 | 854 | 1 | 1 | an area with a clearance hole around a via of its own net |

39. **Pads and holes under `PadStack`** (Altium) were not read; a file whose pads have no net now has a line under "not checked".
40. **Negative planes** (Allegro) hold what is etched away. Read as copper they joined nothing. Where the reliefs name one net, the plane is
    built from the outer edge less the holes; where the file has no relief, it is named and what may be joined on it is not judged.
41. **Turned and mirrored pads** were mirrored first. Allegro turns first: oblong pads at 45 degrees missed their own tracks.
42. **C-shaped pads** have no copper in their middle, where the pad is said to be; it now stands at the nearest place on its copper.

BeagleBone Black names 1716 pins and has 1710 pads: the six others are unused pins without a component.

Step 59/03 took BeagleBone Black (DDR3, one x16 device, six layers, Allegro) from the IPC-2581 file through `constraints init` and `check`
to tier 2 without an edit.

| | |
|---|---|
| `init` | 7 groups: 2 lanes, 2 strobe pairs, address and command, clock, all over the plane; 28 nets named by the memory's balls |
| routed length of the 52 DDR nets | equal to the sum over the file's own lines and arcs |
| time | `init` 10 s, `check` 16 s |
| planes | gaps up to 23 mm over the memory's supply plane, which `init` offers as a second reference; with it, none above 0.4 mm |
| by hand | a pack for the processor (none here), rise time, limits for stubs, thickness of the solder mask |

43. **Allegro's teardrops** (attribute `FILLET`) counted as areas, 4125 in these files.
44. **KiCad's DRC** was tried on the .xml and reported as failed; it is skipped now, and the report lists the file's own layer names.

Then `init` read three boards of this repository twice, from the KiCad file and from its IPC-2581 export (59/03c).

45. **Zynq-7000 without pin functions** got the limits of the logic side for the processor's memory: which side it is was read from the
    functions alone, which the format lacks. The balls tell it now; also for two public KiCad boards whose footprints have no functions.
46. **A lane without a strobe** was left out without a word (mpsoc-fixture, whose strobes only the pin functions name).

Step 60/01 shortened the reading of files; the board models are the same, value by value, on 36 of these files.

| file | before | after |
|---|---:|---:|
| BeagleBone Black (.xml, 43 MB) | 8.3 s | 2.8 s |
| testcase 1 (.xml, 8111 pads) | 22.7 s | 5.0 s |
| zynq7020-som, exported (.xml) | 4.7 s | 1.3 s |
| artix-dc-scm (.kicad_pcb) | 4.5 s | 2.2 s |
| zynq7035-som (.kicad_pcb) | 2.5 s | 1.3 s |

Half of it was Python's search for reference cycles among a million small objects; the rest corners kept as models, lists searched once per
pad, and track points tested against every area only to be left out of the count. Tier 1 on BeagleBone Black takes 6 s.

## Large boards (phase-61/02)

Tier 1 and tier 2 (constraints as `init` writes them) on the largest public files at hand, on 4 cores; KiCad's DRC is most of tier 2.

| file | pads | tier 1 before | tier 1 | tier 2 | of it KiCad's DRC | memory |
|---|---:|---:|---:|---:|---:|---:|
| barebones (.kicad_pcb) | 6020 | 3.2 s | 2.3 s | 10 s | 9 s | 0.4 GB |
| k410t-devboard (.kicad_pcb, 88 MB) | 4823 | 7.0 s | 6.7 s | 43 s | 43 s | 1.1 GB |
| rdimm (.kicad_pcb) | 3705 | 4.6 s | 4.7 s | 74 s | 73 s | 0.7 GB |
| data-center-dram-tester (.kicad_pcb, 66 MB) | 3419 | 8.1 s | 7.6 s | 23 s | 11 s | 0.9 GB |
| testcase 1 (.xml) | 8111 | 9.0 s | 6.9 s | 12 s | - | 0.9 GB |
| testcase 6 (.xml) | 4467 | 8.9 s | 7.6 s | 9 s | - | 0.5 GB |

All lie within 10 s and 5 min. t1.open_net and t1.stale_fill now look at boxes in one table instead of item by item; their findings (7497)
are the same on all 112 public boards that load.

## Track stubs (phase-63/02)

t2.track_stub over every net (in use it looks at group nets only) of the 104 public KiCad boards that load, against KiCad's `track_dangling`
and `via_dangling`, and of the seven IPC-2581 testcases and BeagleBone Black.

| | |
|---|---|
| boards without a stub longer than its track is wide | 64 of 104, the finished ones; most others are unfinished work |
| only KiCad names it | tracks lying on other tracks of the net (no copper sticks out), ends inside the joint, copper without any pad, vias of areas |
| only skewgate names it | an end on the pad of another net (KiCad calls it a short); an end that copper without a net touches; a project that ignores the rule; tracks to a via that nothing else uses |
| IPC-2581 | none on testcases 3, 5, 9 and 10 and on BeagleBone Black; 14, 3, 29 and 54 on testcases 1, 6, 11 and 12, there mostly hatched areas drawn as lines |
| time | under 3 s with all nets on most files, 46 s on the slowest, for its ground; under 1 s for the groups of the nine boards here |

47. **Long pads turned by 45 degrees** were taken along the axes, so 46 good ends counted as free; a track that meets only the tip of
    such a pad now joins it for every check. t1.open_net gives the same findings on the 121 files that load.
48. **Vias on a negative plane without a net** counted as unused; the file does not say whose the plane is, so they are left out (D-260).
49. **An end on a wrong pad** now names that pad and its net.

## Shorts (phase-65/02)

t1.short on the 102 public KiCad boards that load and have a DRC result, against KiCad's `shorting_items` and `tracks_crossing`, by pairs of
nets; then on the exports of 88 of them and on 20 public IPC-2581 files.

| | |
|---|---|
| pairs of nets named by both | 86 |
| only KiCad names it, with copper of no net | 49: solder jumpers and drawings without a net, looked at in phase-67/03 |
| only KiCad names it, else | 16, all with a track of length zero that it takes for a crossing; the copper is apart |
| only skewgate names it | 10: a pad on which two nets meet, where KiCad names one of them or none; a track over several items, where KiCad names one; two crossings that KiCad reports as a clearance |
| the same board read from its export | the same pairs on 82 of 88; the others are revisions of one board, with free pads (a warning there) and with the KiCad fault below |
| IPC-2581 files of other tools | none on 19 of 20; the one with findings was written by KiCad 9 and shows the fault below |
| exports of the nine boards here | seven written: as the .kicad_pcb on five; 2 and 25 warnings more on zynq7035-som and polarfire-som, for balls that only the .kicad_pcb calls free; kicad-cli did not finish artix-dc-scm and data-center-dram-tester in 20 min |
| time | about 3 s on the slowest file |

50. **Copper off its hole**: a pad whose copper is shifted was looked at around the hole. Now read, turned with the pad.
    KiCad's own IPC-2581 export (9.0.9 and 10.0.9) adds the shift without turning it, so these pads are in a wrong place in the file;
    nothing in the file tells, use the .kicad_pcb.
51. **Vias and pads without a ring on unused layers** were taken as whole: 39 false findings on one board, and 168 on testcase 1, whose rings
    are smaller inside. Now read per layer.
52. **A free pad on which two nets meet** joins them; a free pad alone does not.
53. **Net ties in an export** were errors on zynq7035-som; pads of one part on each other now count as a tie where the file cannot say so.

## Shifted pads and rings per layer in every check (phase-66/01)

132 files (public KiCad boards and IPC-2581 files, and the nine boards of this repository) read by the code before and
after: 70 shifted pads on 6 files, 15889 vias and 443 pads with rings that differ on 21 and 6 files, 7955 pads with a corner radius of their
own on 95. t1.open_net: the same islands on every net, so nothing moves against KiCad's unconnected items. t1.stale_fill: the same.
t2.track_stub: two entries go, none come. Tier 2 on the nine boards: all 2253 findings and all notes the same.

54. **A track into the shifted copper of a connector pad** was a dead branch of 0.145 mm, since the pad was taken at its position.
55. **A track into the corner of a large pad** (corner radius 0.11 of the side, taken as 0.25) was one of length 0.

## Drawn pads in t1.short (phase-66/02)

The 218 files of phase-65/02 that load (KiCad boards, their exports, IPC-2581 files of other tools), before and after:

| | |
|---|---|
| pads left out | 8134 before, 56 then, none since phase-66/04: these were pads in pairs at one place on testcase 5, whose two shapes both went to the first |
| findings | the same; against KiCad's DRC 86 pairs by both, 10 by skewgate alone and 16 by KiCad alone, as in the table of phase-65/02 |
| a speck of copper of another net inside each drawn shape of 16 files | all found, 11,000 places |
| a speck 0.004 to 0.03 mm outside each | named only where it lies on other copper of that net, looked up apart from the check |
| time | 0.6 s on the reference board; 7 s on testcase 1, with 6517 drawn pads, four files at a time |

56. **A pin drawn as three pads**: KiCad calls the nets of an unconnected pin NC, NC_1 and NC_2, which gave three errors on one board. Pads of
    one pin of one part no longer count.

## Copper per layer (phase-67/01)

No public file at hand holds a KiCad padstack, so three files were written by hand. kicad-cli 10 takes them and writes them back unchanged;
what a layer without a word of its own gets was read off its Gerber files. 72,000 points on its plots of all layers against the reader: the
same but for trapezoids (a pad of unknown shape, counted in the note of t1.short) and the hole on layers without a ring, which is copper here.

The public files: t1.open_net, t2.track_stub and t1.stale_fill as before on 132; t1.short as before on 218 but for four exports.

57. **A pad with another size on the back** (4.2 mm in front, 3.65 mm behind) had the larger size on both sides in an IPC-2581 file: two false
    errors on four revisions of one board.

## Back drills (phase-67/02)

None of the public KiCad files and none of 115 IPC-2581 files holds one; reading them for it changed nothing (open nets and shorts the
same on all 115). What a drill cuts was read off kicad-cli 10 with files written by hand, and KiCad files and their exports give the same cut
layers. An IPC-2581 back drill as a wider unplated hole on a drill layer of its own is read too, but no file of that kind was at hand.

## Copper without a net (phase-67/03)

t1.short on the 104 public KiCad boards and 114 IPC-2581 files that load; what it found before is the same on all of them. KiCad's DRC names copper
without a net against one net at a time: 80 pieces of it lie on one net, which is harmless, and 8 on two; all 8 are found.

| New on KiCad boards | 29 on 9 boards |
|---|---|
| pads of one part joined by its own drawing (warning) | 13: resistors and jumpers drawn closed, a net tie without its mark, three antennas |
| one of the nets has a single pad (warning) | 13: tracks without a net, up to several in a row, from a connector to free pins of a module; a shield pad over free pins |
| neither (error) | 3: a thermal hole without a net under two parts of other nets (2, an unfinished revision); a rectangle drawn by hand over pads of GND and GNDPWR |

IPC-2581 has 65 on 19 files; 52 join the pads of one part (net ties and jumpers), which these files do not mark, so the note counts them. Of the
boards here only butterstick changes: warnings for NT1 and JP1 to JP3 (docs/triage/butterstick.md).
