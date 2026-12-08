# Reference boards

Boards used to validate the checks. Third-party board files are added only
when their license allows redistribution; record source URL, commit and
license for each board in the table below.

| Board | Source | Commit | License | Used for |
| --- | --- | --- | --- | --- |
| artix-dc-scm | https://github.com/antmicro/artix-dc-scm (Antmicro, Artix DC-SCM rev 1.1.3) | b9856f78179fce0739a4955dd4ed5f912619efe6 | Apache-2.0 (LICENSE copied with the files) | phase 4 reference board: XC7A100T + DDR3 (AS4C256M16D3), 8 copper layers, KiCad 9 (file version 20241229) |
| data-center-dram-tester | https://github.com/antmicro/data-center-dram-tester (Antmicro, Data Center RDIMM DDR4 Tester) | e7c85ebc9eb35645a6c467b0362270a5792d2726 | Apache-2.0 (LICENSE copied with the files) | phase 5 DDR4 board: XC7K160T-FFG676 + DDR4 RDIMM slot, 12 copper layers, KiCad 7 (file version 20221018); approved by the owner on 2026-12-08 |

Board files are not committed (45 MB); `bash scripts/fetch_boards.sh` downloads
them at the pinned commit into boards/<name>/ together with their LICENSE and
README (D-035). Approved by the owner on 2026-12-08.

Measured on artix-dc-scm: 701 nets, 12,682 segments, 1,558 vias, 2,468 pads on
546 footprints, 53 zones; `skewgate info` 3.8 s, `skewgate lengths --net-pattern
'DDR3_*'` 4.3 s.

Measured on data-center-dram-tester: 919 nets, 16,450 segments + 5,514 arcs, 2,483 vias,
3,419 pads on 691 footprints, 336 zones; `skewgate info` 6.4 s.
