# KiCad 10.0.9 against 9.0.9 (phase-33/01, D-164)

`kicad-cli pcb drc --severity-all` on the six boards, 2026-12-23. KiCad lists at most 199 (some types 499) findings
of one type. All are KiCad's own findings; own checks do not depend on the KiCad version.

| Board | 9.0.9 | 10.0.9 | Difference |
| --- | --- | --- | --- |
| artix-dc-scm | 211 | 211 | none |
| butterstick | 322 | 322 | 10 shorting_items (pad against the netless bridge polygon of JP1 to JP3) are now clearance |
| data-center-dram-tester | 223 | 223 | none, also with the project's own rules file |
| flyby-fixture | 6 | 6 | none |
| hdi-fixture | 13 | 13 | wording only ("Blind via", "Micro via") |
| zynq7035-som | does not load | 507 | first DRC |

**Missing rules files.** Two projects have a `.kicad_dru` that scripts/fetch_boards.sh did not copy (tester and
zynq). Without it zynq7035-som had 1278 findings: 499 clearance, 199 hole_clearance, 60 shorting_items, 48
tracks_crossing, 16 copper_edge_clearance, none of which remain with the file. The script now copies both and fetches
again when a file is missing.

**zynq7035-som with its own rules, 507 findings**

| Rule | Count | Reading |
| --- | --- | --- |
| lib_footprint_issues | 199 | n/a: footprint libraries not installed here |
| padstack | 122 | "SMD pad has no outer layers": the project's inner-layer net ties (NT...) |
| pth_inside_courtyard | 95 | net ties placed under the DRAMs |
| solder_mask_bridge | 40 | pad and track of one signal split by a net tie |
| diff_pair_gap_out_of_range | 50 | warnings against the project's 0.18 mm gap; not reviewed one by one |
| length_out_of_range | 1 | PL_B35_IO00_H16 0.00 ps, minimum 225 ps in the project's rule: not routed to J3 |

**Time of the DRC alone:** butterstick about 8 s before (three boards at once), 36 to 38 s now; zynq7035-som about 110 s with three
boards at once, 82 s for its whole T2 run. The limit of the check was 120 s and is now 300 s, the T2 budget. Reference
board artix-dc-scm: T1 7 s, T2 10 s.

**Tests:** all 12 `kicad` tests pass, none skipped (two were with 9.0.9).
**IPC-2581 export:** the shifted dielectric stack of D-056 is still there in 10.0.9.
