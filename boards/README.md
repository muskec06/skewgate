# Reference boards

Boards used to validate the checks. Third-party board files are added only
when their license allows redistribution; record source URL, commit and
license for each board in the table below.

| Board | Source | Commit | License | Used for |
| --- | --- | --- | --- | --- |
| artix-dc-scm | https://github.com/antmicro/artix-dc-scm (Antmicro, Artix DC-SCM rev 1.1.3) | b9856f78179fce0739a4955dd4ed5f912619efe6 | Apache-2.0 (LICENSE copied with the files) | phase 4 reference board: XC7A100T + DDR3 (AS4C256M16D3), 8 copper layers, KiCad 9 (file version 20241229) |
| data-center-dram-tester | https://github.com/antmicro/data-center-dram-tester (Antmicro, Data Center RDIMM DDR4 Tester) | e7c85ebc9eb35645a6c467b0362270a5792d2726 | Apache-2.0 (LICENSE copied with the files) | phase 5 DDR4 board: XC7K160T-FFG676 + DDR4 RDIMM slot, 12 copper layers, KiCad 7 (file version 20221018); approved by the owner on 2026-12-08 |
| butterstick | https://github.com/butterstick-fpga/butterstick-hardware (Greg Davill, ButterStick r1.0) | 0694ddfa9824a07f0c6c6981186e45f80187659c | CERN-OHL-1.2 (LICENSE copied with the files; notice kept, files unmodified) | phase 8 third board: Lattice ECP5UM5G-85F (caBGA381) + 2x DDR3L MT41K64M16 (shared DQ, two ranks), 8 copper layers, KiCad 6 (file version 20211014); approved by the owner on 2026-12-08 (D-055) |
| hdi-fixture | own work: `scripts/make_hdi_fixture.py` (this repo) | generated | AGPL-3.0-only (same as the code) | phase 10 synthetic HDI board: 8 copper layers, blind/buried/micro vias, DDR-style byte lane with three seeded faults (D-067); committed, 12 kB |
| flyby-fixture | own work: `scripts/make_flyby_fixture.py` (this repo) | generated | AGPL-3.0-only (same as the code) | phase 26 synthetic 4-layer DDR3 fly-by board: FPGA U1, four x8 DRAMs U2-U5 on an address/CK trunk with B.Cu stubs, termination RN1, one lane per DRAM; seeded long A2 stub at U4 and lane 3 +12 mm (D-133, D-134); committed, 46 kB |
| zynq7035-som | https://github.com/yangbrea/zynq7035-hardware (yangbrea, Zynq-7035 SoM, `som/`) | 793bfe36fdf8b492f1cf7e16afc5c89b72594aef | CERN-OHL-W-2.0 (LICENSE and THIRD_PARTY.md copied with the files; files unmodified; footprints CC-BY-SA-4.0 with the KiCad design exception; the PCB carries a Xidian University logo whose rights stay with the university, see THIRD_PARTY.md) | phase 27 public fly-by board: XC7Z035 + four MT41K256M16TW DDR3L (x16), two 32-bit buses (PS: U10 then U9; PL: U12 then U13), address/command and CK split into segment nets by 108 net-tie footprints (NT1001-NT2052) |
| zynq7020-som | https://github.com/pinguz97/Zynq-SoM (pinguz97, Zynq-7020 SoM) | ad96951a225fbf9f263b555ef070a536b09ff710 | CERN-OHL-S-2.0 (LICENSE copied with the files; files unmodified) | phase 35 board for the blind first run: XC7Z020 + one x16 DDR3L, 8 copper layers, KiCad 9 (file version 20241229), 22 ohm series resistors in the address/command nets, die lengths on the FPGA pads |
| polarfire-som | https://github.com/antmicro/polarfire-som (Antmicro, PolarFire SoM) | 1c787f6b8bb91cfc65c87a11866b2d13cb3f11a0 | Apache-2.0 (LICENSE copied with the files; files unmodified) | phase 53 LPDDR4 board: MPFS250T + MT53D512M32D2 (x32, two channels, commands shared), 14 copper layers |
| mpsoc-fixture | own work: `scripts/make_mpsoc_fixture.py` (this repo) | generated | AGPL-3.0-only (same as the code) | phase 47 synthetic Zynq UltraScale+ board: U1 with pin names in the form of UG1075 Table 1-4 (balls made up), one x16 DDR4 on the processor (strobes named after the chip, `+`/`-`, `#`), one on the logic, an XDC; four seeded faults (D-218); committed |

Board files are not committed (about 185 MB); `bash scripts/fetch_boards.sh` downloads
them at the pinned commit into boards/<name>/ together with their LICENSE and
README (D-035). Approved by the owner on 2026-12-08.

Measured on artix-dc-scm: 701 nets, 12,682 segments, 1,558 vias, 2,468 pads on
546 footprints, 53 zones; `skewgate info` 3.8 s, `skewgate lengths --net-pattern
'DDR3_*'` 4.3 s.

Measured on data-center-dram-tester: 919 nets, 16,450 segments + 5,514 arcs, 2,483 vias,
3,419 pads on 691 footprints, 336 zones; `skewgate info` 6.4 s.

Measured on butterstick: 349 nets, 19,487 segments, 1,163 vias, 1,639 pads on 350 footprints,
53 zones; load 0.8 s. KiCad 6 reading matches the kicad-cli 9 IPC-2581 export of the same file
(layers, routed copper per net, vias, pads with a net; D-059).

Measured on zynq7035-som: 863 nets, 12,183 segments + 5,602 arcs, 1,556 vias, 3,000 pads on
523 footprints, 196 zones; KiCad 10 file (version 20260206): kicad-cli 9 cannot load it (DRC skipped).
Added 2026-12-20 under the owner's standing rule for licensed boards (D-138).

Measured on zynq7020-som: 594 nets, 6,304 segments + 1,090 arcs, 941 vias, 1,912 pads on 288 footprints, 81 zones;
`skewgate info` 1.2 s. Added 2026-12-23 under the owner's standing rule for licensed boards (D-138).

Measured on polarfire-som: 771 nets, 11,271 segments + 2,701 arcs, 1,565 vias, 2,495 pads on 473 footprints, 67 zones;
`skewgate info` 4.8 s, tier 1 6.8 s, tier 2 14 s with KiCad's DRC. Added 2026-12-24 under the owner's standing rule for licensed
boards (D-138). Its `.kicad_dru` matters: without it KiCad's DRC reports 202 clearance errors, with it one (D-164).
