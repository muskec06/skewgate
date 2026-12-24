# Triage — mpsoc-fixture

Synthetic board (`scripts/make_mpsoc_fixture.py`, D-218): a Zynq UltraScale+ with a DDR4 device on the processor's
controller and one on the logic. Machine-readable verdicts: mpsoc-fixture.yaml.

- Four faults are seeded, four own findings come out, each at its place; `kicad-cli` adds only the missing footprint library.
- What this board does not show: whether the packs suit a real design. It was drawn by the author of the checks.

## Search for a real board (2026-12-24)

GitHub code search for XCZU, XCKU, XCAU, XCVU and XCK26 in KiCad board and schematic files, and repository search:

| Board | Part | License | Result |
| --- | --- | --- | --- |
| bbenchoff/UltrascaleSBC (cf042b5) | XCZU3EG, two x16 DDR4, routed | none | not usable in the repo; tried outside it |
| macnetic/xcku035-obdh | XCKU035 | CERN-OHL-S-2.0 | not routed |
| faoziaziz/morganrote | UltraScale+ | none | not routed |
| hamedroghani/ZU64DR_RFSOC_KiCad | ZU64DR | none | not routed |

The trial on the first one led to steps 47/03a and 47/03b (names with `+`, `-`, `#`; strobes named after the chip). Its
findings are not recorded here: they are about someone else's unlicensed design.
