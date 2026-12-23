# Triage — zynq7020-som (a board the tool had not seen, phase 35)

Board: https://github.com/pinguz97/Zynq-SoM at ad96951a (CERN-OHL-S-2.0; fetched by scripts/fetch_boards.sh, not
committed; boards/README.md). XC7Z020 U2, one x16 DDR3L U1, 8 copper layers, KiCad 9. Address and command nets pass a
22 ohm series resistor each (R49-R73). Its README: "First prototype is under testing".

## First run with 0.5.0, nothing tuned (phase-35/01)

| Step | Time | Result |
| --- | --- | --- |
| `info` | 1.2 s | 594 nets, 6,304 segments + 1,090 arcs, 941 vias, 1,912 pads, 288 footprints, 81 zones |
| `constraints init` | 1.5 s | pack zynq-ps-ddr3, prefix, 6 groups, plane layers In1/In2/In4/In6: all right |
| `check --tier 1` | 2.0 s | 32 t1.skew errors, no crash |
| `check --tier 2` | 6.8 s | the same 32, and 242 KiCad DRC rows (199 of them missing footprint libraries) |

Left open by `init`, and rightly: no Zynq-7000 I/O pack, no solder mask eps_r, no crosstalk and stub limits.

**What was wrong**, by cause:

1. Series resistors. DDR_A0 ends at R53 and goes on as DDR_A0_T. Only the first part was measured, so 19 address nets
   were called 130 to 213 ps short: false numbers, all 19.
2. Pin names. `DDR_~{CAS}`, `~{CS}`, `~{RAS}`, `~{WE}` (KiCad overbar) and `DDR_CK_E` fit no pattern of the pack.
   `init` listed them in a note, but nothing checked them.
3. Die lengths. 352 of 484 U2 pads store a die length, and the designer matched copper plus die length (all lane 0
   nets are 33.67 to 33.69 mm). The tool left them out of the delay and only said "package delay not included", so
   13 DQ/DM nets were reported at 11 to 18 ps: false alarms.

All 32 findings of the first run were wrong or had a wrong value.

## After the fixes (phase-35/02, D-172, D-173)

`init` now writes the address group on the nets at the DRAM, measured through the resistors, and says that the pads
store die lengths. One edit by hand is left: `die_length_ps_per_mm: 6.5` (assumed er 3.8, as on
data-center-dram-tester). Result: 24 findings, all address/command against CK, 23 to 33 ps against +/-10 ps (UG933).

**Second measurement.** The copper of each net was summed per layer from the file text by a separate script that uses
no skewgate code, then multiplied by a range of speeds:

| Package, ps/mm | Outer layers, ps/mm | Inner, ps/mm | Address nets short by, ps | Over 10 ps |
| --- | --- | --- | --- | --- |
| 6.5 | 5.75 (closed form) | 6.75 | 25.2 to 35.0 | 24 of 24 |
| 5.5 | 5.75 | 6.75 | 24.8 to 35.6 | 24 of 24 |
| 7.5 | 5.75 | 6.75 | 14.8 to 38.0 | 24 of 24 |
| 6.5 | 5.95 | 6.75 | 20.2 to 27.4 | 24 of 24 |
| 6.5 | 6.10 (thick mask) | 6.75 | 16.5 to 25.5 | 24 of 24 |
| 5.5 | 6.10 | 6.75 | 18.7 to 26.9 | 24 of 24 |
| 7.5 | 6.10 | 6.75 | 6.1 to 28.6 | 22 of 24 |

KiCad 10's own DRC gives the same lengths, die length included: 48 memory nets within 0.07 mm (gate 35; the 0.07 mm is
the outer copper KiCad adds to a via from F.Cu to B.Cu). Note that the project's setting leaves via height out of
KiCad's lengths, so the designer saw numbers without the vias.

- True (22): over the limit in every row.
- Undecided (2): CK_E and WE. Their die lengths (20.6 and 18.1 mm) are the longest of the group, so the package speed
  decides; the maker's package delays would settle it.
- One cause for all: the 24 nets agree with each other within 10 ps (285 to 294 ps). CK runs almost wholly on In5,
  where a mm takes about 1 ps longer than on the outer layers, and arrives at 318 ps. A CK about 4 mm shorter would
  bring the whole group inside the limit. That is for the board's designer to judge; a +/-10 ps guideline exceeded by
  15 to 25 ps does not say whether the board runs.
