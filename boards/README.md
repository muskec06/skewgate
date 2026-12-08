# Reference boards

Boards used to validate the checks. Third-party board files are added only
when their license allows redistribution; record source URL, commit and
license for each board in the table below.

| Board | Source | Commit | License | Used for |
| --- | --- | --- | --- | --- |
| artix-dc-scm | https://github.com/antmicro/artix-dc-scm (Antmicro, Artix DC-SCM rev 1.1.3) | b9856f78179fce0739a4955dd4ed5f912619efe6 | Apache-2.0 (LICENSE copied with the files) | phase 4 reference board: XC7A100T + DDR3 (AS4C256M16D3), 8 copper layers, KiCad 9 (file version 20241229) |

Board files are not committed (45 MB); `bash scripts/fetch_boards.sh` downloads
them at the pinned commit into boards/<name>/ together with their LICENSE and
README (D-035). Approved by the owner on 2026-12-08.

Measured on artix-dc-scm: 701 nets, 12,682 segments, 1,558 vias, 2,468 pads on
546 footprints, 53 zones; `skewgate info` 3.8 s, `skewgate lengths --net-pattern
'DDR3_*'` 4.3 s.
