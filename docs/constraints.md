# Writing constraints.yaml

Constraints are data: every limit carries its source (document, revision, section), and
`verified: false` marks a value not yet checked against that document (reports count them).
Units: lengths `mm`/`mil`, delays `ps`/`ns`, impedance `ohm`, ratios `%`/`pct`, factors `x`.
Check a file with `uv run skewgate constraints validate constraints.yaml`.

Each block below is a complete file (they are validated by tests/test_docs.py).

## Start from the board: `constraints init`

```bash
uv run skewgate constraints init board.kicad_pcb --out constraints.yaml
```

writes a skeleton, then prints `fill:` lines for what it may not invent and a check waits for, and `check:` lines for
what it chose itself (D-113, D-252). From the board
model alone it picks the memory pack (ddr3 or ddr4, or the vendor's own) and its net-name prefix (the prefix with the
most `DQ<n>` nets; ddr4 when that prefix also has `BG<n>` or `ACT`), the artix7 pack when a
footprint names an XC7A part, `endpoints` (the two footprints with the most pads on the lane
nets, FPGA first), plane layers (the zone fills cover half the copper area,
or one net's outlines do when the file has no fills; "mixed" when more
than three other nets have tracks there) and a `<PACK>_T2` group of the lane nets over the
ground plane. Guessed entries carry `verified: false` and cite the board file; limits come only
from the packs. It writes no `max_stub`, `max_crosstalk`, `package_delays` or `xdc`: those need a
cited value or a file. `--pack NAME` (repeatable) adds a pack or forces the memory pack;
`--force` overwrites. On artix-dc-scm and the DDR4 tester it gives the committed files' groups,
plane layers and endpoints; on butterstick (sheet-path nets, D-116; ECP5 U4) it picks
ecp5-ddr3 and gives the hand-written file's group names (differences: `--compare` below).

Which packs init picks (D-121):

| Footprint names | Memory nets | Packs written | Notes |
| --- | --- | --- | --- |
| Artix-7 (`XC7A...`) | DDR3 / DDR4 | ddr3 or ddr4, artix7, `fpga:` entry | Xilinx MIG values |
| Kintex-7, Virtex-7, Spartan-7 (`XC7K`, `XC7V`, `XC7S`) | DDR3 / DDR4 | ddr3 or ddr4, 7series, `fpga:` entry | the limits and the I/O table of Artix-7: UG586 and UG471 do not differ by family (D-221) |
| Lattice ECP5 (`LFE5U...`, `ECP5U...`) | DDR3 | ecp5-ddr3, ecp5, `fpga:` entry | FPGA-TN-02038 values; add `lpf:` and `pinout:` for t2.fpga_pins |
| Zynq-7000 (`XC7Z...`) | DDR3 on PS and/or PL | zynq-ps-ddr3 for the bus on PS_DDR pins, ddr3 for a PL bus; zynq7, `fpga:` entry | UG933 Table 5-9 for PS (D-141), UG471 Table 1-55 for PL banks (D-178) |
| UltraScale, UltraScale+ (`XCKU`, `XCVU`, `XCAU`, `XCSU`, `XCZU`, `XCK24`, `XCK26`) | DDR3 / DDR4 on PL or PS | ultrascale-ddr3 or ddr4; ultrascale, `fpga:` entry | UG583 gives PL and PS the same limits (D-214); UG571 Table 1-77 for the banks (D-213) |
| any | LPDDR4 | lpddr4 | UG583's limits for the Zynq UltraScale+ PS; a note for every other controller (D-237) |
| any | LPDDR5, LPDDR5X | lpddr5 | UG863's limits for AMD Versal (`XCVE...`, `XCVM...`, `XCVC...`, `XCVP...`, `XCVH...`); a note for every other controller (D-306) |
| any | DDR5 | ddr5 | as for LPDDR5; limits of their own for soldered memories and for a DIMM slot (D-307) |
| PolarFire, PolarFire SoC (`MPF...`, `MPFS...`) | DDR3 / DDR4 / LPDDR4 | polarfire-ddr3, polarfire-ddr4, polarfire-lpddr4 | Microchip's limits (D-240); no family pack |
| Altera Arria 10, Cyclone 10 GX, Stratix V, Arria V GZ (`10A...`, `10CX`, `5SG`, `5SE`, `5AGZ`) | DDR3 | altera-ddr3 | the maker's recommendations for write leveling (D-245); no impedance target, no family pack |
| Altera Cyclone V, Arria V (`5CE`, `5CG`, `5CS`, `5AG`, `5AS`) | DDR3 | altera-ddr3-balanced | no write leveling: the maker's table for balanced trees (D-245) |
| Efinix Titanium, Topaz (`Ti...`, `TJ...`, `Tz...`) | LPDDR4 | efinix-lpddr4 | Efinix's limits (D-245); no family pack |
| Gowin GW2A, GW3A, GW5A | DDR3 | gowin-ddr3 | Gowin's lengths at the speed it gives (D-245); no family pack |
| ST STM32MP13x, STM32MP15x | DDR3 | stm32mp1-ddr3 | ST's lengths, judged as lengths with the package (D-293, D-294); a processor: no family pack, no `fpga:` entry |
| ST STM32MP23x, STM32MP25x; STM32MP21x | DDR3 / DDR4 / LPDDR4 | stm32mp2-ddr3, -ddr4, -lpddr4; stm32mp21-... | the same; STM32MP21x has a wider window for DQS to CLK |
| TI AM62x, AM62Lx; AM64x, AM243x | DDR4 / LPDDR4 | ti-am62x-ddr4 for both; ti-am62x-lpddr4; ti-am64x-lpddr4 | TI's limits: DDR4 as lengths, LPDDR4 as delays (D-300 to D-302); a processor: no family pack; an `fpga:` entry only for package delays |
| TI AM62Ax, AM62Px, AM62Dx; J722S (AM67x, TDA4VEN, TDA4AEN) | LPDDR4 | ti-am62a-lpddr4; ti-j722s-lpddr4 | the same |
| none known | DDR3 / DDR4 | ddr3 or ddr4 | note: add an fpga entry by hand |

Several buses (a Zynq PS bus beside a PL bus) or fly-by trunks cut by net ties (D-139) get one
`prefixes` entry per bus and per-DRAM groups `<name>_<refdes>` on the chain nets that reach each
DRAM; strobe pairs are written with that DRAM's clock net; endpoints are listed per group (D-141).

A memory gets the limits of the part that has its data nets, per bus, also behind series resistors (D-304). A known part that is only on
the board gives none: where another large part has the memory, AMD's limits are taken and a note names that part.

Two buses of one pack (DDR4 on the processor and on the logic) are written as a list,
`prefixes: {ddr4: [PL_DDR4_, PS_DDR4_]}`. Group names then end in the prefix (`DQ_lane0_PS_DDR4`), as they do whenever two
buses would give the same name (D-215). A further bus counts when it has a DRAM's address nets, so NAND flash is left out.

For DDR3 and DDR4 memories with 16 bits (96 balls) or 8 bits (78 balls) init compares its groups with what the balls are. Where net names say
something else, it lists those nets under `names`, in the words of the packs, and the groups follow (D-226):

```yaml
names:
  "RAM_LDQS+": "RAM_DQS1_P"   # on the UDQS ball, whatever it is called
  "DDR_CASN": "DDR_CAS_N"
```

The same list joins a bus whose nets lie on several sheets of the schematic, as `/FPGA/DDR3_DQ0` and `/SDRAM/DDR3_DQS0_P` do (D-309).

LPDDR4 memories in the 200-ball package are read in the same way, each channel with its own commands and clock (D-237). Without
such a package a bus with `CA0` to `CA5` and no address nets gets the lpddr4 pack. LPDDR5 is known by its 315-ball package, or by `CA0` to `CA6` with `WCK` nets (D-306). DDR5 is known by its net
names alone: `CA0` to `CA12` or `CA13`, or half an RDIMM with `CA0` to `CA6` and 32 data nets, each with `DQS` nets (D-307).
Any other bus with `CA` nets (LPDDR3) gets no pack and a note.

`names` can be written by hand for any pack. Findings and groups keep the board's own names. When the data nets end at series
resistor arrays, init writes no groups for that bus and says so.

When a lane's strobe has another name than the bus (`U2_LDQS+` beside `DDR_DQ0`), init takes strobe and mask from the
memory's pins: the byte of the DRAM on which the lane's DQ nets end has its own DQS and DM pins (D-217). A note names them.

`--pack ddr3` (or ddr4, lpddr4, lpddr5, ddr5, ecp5-ddr3) forces the memory pack over the vendor choice.

To review a hand-written file against what the board suggests (D-117):

```bash
uv run skewgate constraints init board.kicad_pcb --compare constraints.yaml
```

writes nothing and prints one line per difference, after both sides are resolved with their
packs: groups and layers only on one side, group nets (the board nets the globs match),
`pairs`, `reference`, `relative_to`, layer `role` and plane `nets`, and `endpoints`. Limits,
`verified` and `source` are not compared (the skeleton has no limits of its own). Exit 0 when
equal, 1 when different, 2 on an error. On artix-dc-scm:

```
compare: skeleton of artix-dc-scm.kicad_pcb vs constraints.yaml: 1 difference(s)
group DDR3_T2: nets only in the skeleton [DDR3_CS], only in the file []
```

(DDR3_CS has no FPGA pin, so the file leaves it out on purpose.)

Two ranks: when a third footprint holds about as many lane pads as the first DRAM and some nets of
a non-lane pack group (CS1, CKE1, ODT1, CK1) reach it but not the first DRAM, init writes that group
per rank: `<name>` measured to the first DRAM and `<name>_R1` to the second (relative_to `...0`
becomes `...1`), with the pack template's limits and source, and `endpoints: {"*_R1": [FPGA, DRAM2],
"*": [FPGA, DRAM1]}` (D-130). The first `endpoints` pattern that matches a group name wins.

Fly-by: when the lanes go to different DRAMs that all sit on the address/command bus (each with
pads on at least 90 % of its nets), the pack's groups measure to the first DRAM, each further DRAM n
gets `<name>_D<n>` copies of the non-lane groups (ADDR_CMD, CK pair; template limits and source)
with `"*_D<n>": [FPGA, DRAM n]`, and each lane group is measured to the DRAM that holds it (D-134).

## Rule packs, prefixes and endpoints

Packs in rules/*.yaml derive groups from net names (ddr3, ddr4: Xilinx MIG values; lpddr4: AMD's values for the
Zynq UltraScale+ PS; ecp5-ddr3:
Lattice FPGA-TN-02038 values; artix7, zynq7, ultrascale, ecp5: FPGA family data). `prefixes` keeps
other buses out; `endpoints` measures delay pad to pad between two parts ("a|b" accepted in
`relative_to` of packs).

```yaml
version: 1
includes: [ddr3, artix7]
prefixes: {ddr3: DDR3_}
endpoints: {"*": [U14, U7]}
```

Sheet-path nets: KiCad names nets on a sub-sheet `/<sheet>/<label>` (`/FPGA-DDR3L/DQ0`). Pack
patterns match the part after the last `/`; the path becomes the front of the prefix, so such a
board uses `prefixes: {ddr3: "/FPGA-DDR3L/"}` (`constraints init` writes it). Nets under the prefix
that fit no pack pattern (for example `RST` on boards/butterstick; `LDQS_P` and `UDM` under the
generic ddr3 pack) get no group from the pack; `constraints init` names them in its notes so they can be grouped by hand.

x16 parts name their lanes with letters (`LDQS_P`, `UDM`). A pack derive member maps such text to
a lane with `lane_names` (ecp5-ddr3: `{L: 0, U: 1}`), and `relative_to` may use `{lane_name}`
(`"{prefix}{lane_name}DQS|{prefix}DQS{lane}"`: LDQS for lane 0 when the board has it, else DQS0).
Text not in `lane_names` is not taken.

## layers

Plane layers and the nets allowed on them (t2.layer_role, t2.reference_plane).

```yaml
version: 1
layers:
  - {name: In1.Cu, role: plane, nets: [GND], source: {document: stackup drawing, revision: A, section: "1"}}
```

## impedance

```yaml
version: 1
impedance:
  - name: single-ended
    layers: [F.Cu, B.Cu]
    target: 40 ohm
    tolerance: 10 %
    source: {document: stackup note, revision: A, section: "2"}
  - name: breakout
    layers: ["*.Cu"]
    breakout: 1 mm   # traces whose middle lies within 1 mm of an `endpoints` device pad
    nets: ["DQ*"]    # optional net globs
    target: 50 ohm
    tolerance: 10 %
    source: {document: stackup note, revision: A, section: "3"}
```

The most specific target applies to a trace: `breakout` counts 2, `nets` 1, then file order.

## net_classes

Width, clearance, via and pair geometry; emitted to KiCad (.kicad_dru, .kicad_pro) and Altium (.RUL).

```yaml
version: 1
net_classes:
  - name: DDR
    nets: ["DDR_*"]
    track_width: 0.1 mm
    clearance: 0.1 mm
    diff_pair_gap: 0.15 mm
    source: {document: layout guide, revision: "1.0", section: "3.1"}
```

## groups

Delay groups: skew within the group or against `relative_to`, delay windows, P/N pair skew,
via stubs, reference planes, return vias at reference-plane changes and crosstalk.

```yaml
version: 1
groups:
  - name: DQ_lane0
    nets: ["DDR_DQ[0-7]", DDR_DM0]
    relative_to: DDR_DQS0
    max_skew: 5 ps
    max_stub: 1 mm
    reference: [GND]
    max_return_via: 1 mm   # needs reference; GND via within 1 mm where the reference layer changes
    source: {document: layout guide, revision: "1.0", section: "4.2"}
  - name: CK
    nets: ["DDR_CK_*"]
    pairs: true
    max_pair_skew: 1 ps
    rise_time: 100 ps
    max_crosstalk: 5 %
    verified: false
    source: {document: layout guide, revision: "1.0", section: "4.3"}
```

`max_skew`, `min_skew`, `min_clock_lag`, `max_clock_lag`, `min_delay` and `max_delay` take a delay (`5 ps`) or a length (`40 mil`, `1 mm`); the first
four of a group are all delays or all lengths, and so are the last two. A length is compared with lengths: track plus via, plus the die length where the pads store
it (the finding says when they do not). Write the limit as the document gives it; skewgate does not turn a length
into a delay (D-294). `with_package: true` says that the document counts the package in these limits: where the pads
store no die length (a limit given as a length) or no package delay is known (a limit in ps, D-301), t1.skew and t1.clock_lag findings of the group are warnings and the report lists the group as not
decided (D-297). `max_pair_skew` is a delay or a length, on its own.

`microstrip_factor: 1.1` is for a document that wants the length on outer layers divided by a factor before lengths are compared, as TI does
for DDR4 (D-302): each track on an outer layer counts as its length divided by it, vias as they are. All limits of the group are then lengths.
KiCad and Altium cannot count that way, so the exported files name these limits as left out.

`min_skew` is for a document that allows more on one side than on the other: with `relative_to`, each net minus the reference must lie in
[`min_skew`, `max_skew`]. TI's AM62x, for one, lets a DQ be 150 ps longer than its DQS and 49 ps shorter: `max_skew: 150 ps`,
`min_skew: -49 ps`. Without it the limit is +/-`max_skew`.

`clock` (with `min_clock_lag` / `max_clock_lag`) names a net or a pair (`_P`/`_N`, `_T`/`_C`, `+`/`-`, `P`/`N`; `DQS_P0`/`DQS_N0` is the pair DQS0, D-224) whose delay,
measured between the group's endpoints, minus each member's delay must lie in the window
(rule `t1.clock_lag`). The ddr3 pack sets it on `DQS<n>_pair` to the board's CK: 0 to 1600 ps
(UG586 p. 178, CK after DQS at each DRAM); the ddr4 pack to CK0/CK: -149 to +1796 ps (UG583
Table 26, p. 54, component interfaces); the lpddr4 pack to the channel's CK: -500 to 2500 ps (Table 54, p. 78). A lag limit without `clock` is refused.

An LPDDR4 device has two channels with commands and a clock of their own. The lpddr4 pack makes groups per channel from names
that end in the channel (`DQ3_A`, `DQS0_A_P` or `DQS0_T_A`, `CA2_B`: `DQ_lane0_A`, `ADDR_CMD_B`), and one set of groups from
names numbered through (`DQ0` to `DQ31`, `CA0` to `CA5`).

An LPDDR5 byte has two references: writes follow WCK, reads follow RDQS. The lpddr5 pack makes two groups of the same data nets,
`DQ_lane0_A` (to WCK, +/-50 ps) and `DQ_lane0_A_read` (0 to 80 ps later than RDQS); without RDQS nets the second one is left out.
CA and CS have limits of their own (`ADDR_A`, `CS_A`). All of them count the controller's package, so without package delays their
findings are warnings. UG863 requires blind or back-drilled vias for LPDDR5; no check looks at that.

Half a DDR5 DIMM (a sub-channel) is a bus of its own: `prefixes: {ddr5: ["/DDR5/A.", "/DDR5/B."]}`. The ddr5 pack holds each byte to
its strobe, `DQ_lane0`; a bus with two strobes per byte (x4 memories, as an RDIMM slot has) gets `DQ_nibble0` (DQ0 to DQ3, to
DQS0), `DQ_nibble1` (DQ4 to DQ7, to DQS5) and so on. A clock pair that serves both halves under a prefix of its own is taken for
both when it is the only one on the sheet. A DDR5 slot is recognized by its 32 or more data nets, whatever it is called.

`trace_only: true` says that `min_delay` and `max_delay` are for the trace on the board, as AMD's longest lengths are: a die length
or package delay is left out of them, and stays in the skews of the group (D-307).

`topology: {ddr4: dimm}` (pack name -> `component`, the default, or `dimm`) takes a pack's limits for an
FPGA routed to a DIMM socket (D-146); init takes a part with 32 data nets or more for one when a larger part has them too (D-309). ddr4: CK to DQS +/-150 ps to the socket (UG583 Table 43, p. 68).
ddr3: the lag is reported without a limit, because UG586 p. 178 bounds it at the memory components on the
module. Impedance targets do not change. `constraints init` writes the line when the memory end is a
footprint whose own name or value holds DIMM (single-bus boards); a pack without DIMM limits is refused.

`data_rate` chooses a pack's skew limits for the rate the memory runs at (D-313). AMD's tight limits, 5 ps for DDR3 data, are for the highest
rate; its tables (for DDR3 on 7 series UG586 Tables 68 and 69) allow more below it. Without the entry the highest rate counts, and the report says so.

```yaml
version: 1
includes: [ddr3]
data_rate:
  ddr3: {fpga: 1600, memory: 1600, actual: 1066}   # Mb/s per data line, which is twice the clock in MHz
```

`fpga` is the highest rate of the FPGA's speed grade in its package (data sheet), `memory` the speed bin of the memory or module, `actual` the rate
of the design. Between two rates of a table the tighter side counts. A rate that the table does not give is an error, as is a pack without
a table: ddr3 (UG586), ddr4 and ultrascale-ddr3 (UG583 Appendix B) and zynq-ps-ddr3 (UG933 Appendix A, its DDR3L tables, D-314) have one. P to N skews, the clock lag and impedance do not change.

`constraints init` writes the entry as a comment to fill in for boards with an AMD part. Groups of the board that carry a pack's own limit with
its source, as init writes them for each device of a fly-by bus, follow the rate; a limit from another source stays. While the rate is not given,
the head of the report says how many findings are within what the table allows at some lower rate (`MISSING: data rate of the memory`).

### Values for the crosstalk check

`t2.crosstalk` judges a group that sets `rise_time` and `max_crosstalk`. With `rise_time` alone it reports no
finding; its note lists the five victims with the largest solved noise, their aggressors and the place (D-197).
No pack sets them: the memory and FPGA documents searched give an edge rate but no coupled-noise ratio (docs/triage/pack-sources.md, D-158).

- `rise_time`: the fastest edge of the aggressors. From the memory data sheet: the voltage window of the output
  slew rate divided by its maximum. DDR3 at 1.5 V: 0.2 x 1.5 V / 6 V/ns = 50 ps (Micron 1Gb DDR3, Table 47). A
  whole edge takes longer than that window, so the value keeps the screen an upper bound for DRAM-driven edges;
  for the FPGA's own edges use its IBIS model.
- `max_crosstalk`: your guideline or noise budget. A general starting point is 5 % of the swing from all sources
  (E. Bogatin, EDN Rule of Thumb #19, 2014). It is not a DDR limit.

```yaml
version: 1
groups:
  - name: DQ_noise
    nets: ["DDR_DQ[0-9]*", "DDR_DM[0-9]"]
    rise_time: {value: 50 ps, source: {document: Micron 1Gb DDR3 SDRAM data sheet, revision: "Rev. L 03/13", section: "Table 47, p. 69: SRQse max 6 V/ns over 0.2 x VDDQ"}}
    max_crosstalk: {value: 5 %, source: {document: your noise budget, revision: "1.0", section: "coupled noise"}}
    verified: false
    source: {document: your noise budget, revision: "1.0", section: "coupled noise"}
```

Read the result with care: the screen adds a pair's parallel pieces up over one rise time, each at its own gap
(D-160). It can place the pieces in time only on nets with two to eight pads (D-170); on other nets, and for pieces next to
a track the route crosses only in part, all pieces count as if in one place, which reads high. A signal that goes
on behind a series resistor or a net tie is one victim, named as in its group; the part passes the noise on in full (D-177). The tier-3
solve adds up the same pieces with solved coupling instead of the bound (D-161). Neither value is sign-off.

## spacing

```yaml
version: 1
spacing:
  - name: dq-gap
    nets: ["DDR_DQ*"]
    gap_factor: 2 x
    min_run: 2 mm
    source: {document: layout guide, revision: "1.0", section: "5"}
```

## decoupling

```yaml
version: 1
decoupling:
  - name: FPGA_VCCINT
    device: "U1"
    nets: [VCCINT]
    value: 100nF
    min_count: 4
    max_distance: 5 mm
    source: {document: power design guide, revision: "2", section: "6"}
```

## io_standards and fpga

`io_standards` usually comes from a pack (artix7, zynq7, ultrascale, ecp5). `fpga` names the FPGA, its pin file
for t2.fpga_pins (`xdc:` for Xilinx or `lpf:` for Lattice, not both) and its package delays: a
Vivado `write_csv` file or, when the board stores pad die lengths, `die_length_ps_per_mm`.
Lines `pin,min_ps,max_ps` do as well, for a processor too (`family` is then a mere name): the pin is the ball, or the pin's
function if the board's footprints name it (`DDR0_DQ0`). TI prints such a table in its guides for AM62x and AM62A/P/D.
A footprint without an fpga entry whose pads carry a KiCad 10 `die_delay` (ps) gets that delay as
its package delay in t1.skew, no entry needed (D-140). A `die_length` is only a length: `constraints init` says when
the pads store one, but the package's ps/mm has to come from you, with its source (D-173).
From an LPF, skewgate reads `LOCATE COMP "port" SITE "pin"`, `IOBUF PORT|GROUP ... IO_TYPE=`,
`DEFINE PORT GROUP` and `FREQUENCY PORT` (clock ports); statements it does not know are listed
in the check's note by line, not fatal (D-125).

t2.fpga_pins needs the function of each pin (`IO_L12P_T1_MRCC_15`, `VCCO_15`). IPC-2581 files and some footprints name
only the balls; then the functions come from the file in `package_delays:` (Vivado's CSV has them) or in `pinout:` (AMD's
package file, .txt or .csv, or a Lattice pinout CSV), if it covers at least 90 % of the pins. Without functions the check
compares ports with nets and says what it left out.

ECP5 pin functions (`PL35C/VREF1_7/LDQ41`) carry no bank number. For bank VCCIO checks give the
device pinout CSV from the device's product page in `pinout:` (user data, not committed; D-096).
skewgate finds its header row by the `Bank` and `Pin/Ball Function` columns and takes the package
column (`CABGA381`, ...) whose ball names cover at least 90 % of the footprint's pads, or the one
named in `pinout_package:`; the check's note says which column it used, or why banks were not
checked (D-126).

```yaml
fpga:
  - {name: FPGA, refdes: U4, family: ecp5, lpf: top.lpf, pinout: ECP5UM5G-85_pinout.csv,
     source: {document: board pin plan, revision: "1", section: "LPF"}}
```

```yaml
version: 1
includes: [artix7]
fpga:
  - name: FPGA
    refdes: U1
    family: artix7
    xdc: top.xdc
    die_length_ps_per_mm: 6.5
    verified: false
    source: {document: package note, revision: "1", section: "assumed substrate"}
```

## solder_mask

```yaml
version: 1
solder_mask:
  thickness: 0.02 mm
  eps_r: 3.5
  source: {document: fab stackup sheet, revision: "2", section: "solder mask"}
```

The tier-1 delay checks solve outer-layer speeds in 2D when copper thickness, mask thickness and mask
eps_r are known (docs/t3.md). Each value given here replaces the one in the board's stackup, on both
sides; a missing one still comes from the stackup. The t1.skew note names the source and, when the value
differs, the stackup value it replaces. No default is assumed (D-151): without data the layer keeps the
closed form. eps_r is a plain number of at least 1; a source is required. `constraints init` writes the entry
commented out when the board lacks a value. Rule packs cannot set it: the mask belongs to the board (D-154).

Tolerance (D-155): `min_thickness`/`max_thickness` and `min_eps_r`/`max_eps_r`, each pair together, same source
rules. t1.skew, t1.pair_skew, t1.clock_lag and t1.delay_range then also judge every net at the ends of the
ranges (two ranges: all four combinations), the same mask on both sides:

```yaml
version: 1
solder_mask:
  eps_r: 3.5
  min_thickness: 0.0127 mm
  max_thickness: 0.0254 mm
  source: {document: fab stackup sheet, revision: "2", section: "solder mask tolerance"}
```

- Over the limit at the nominal mask and at every end: reported as before (error).
- Over the limit at the nominal mask but not at every end: a warning with the range of values. Warnings do
  not set exit code 1; decide them with the fab's measured mask.
- Over the limit only at an end: no finding; the check's note counts and names these nets.

t2.impedance solves its outer-layer sections at the same ends (D-196). Its findings are always warnings; the message gives
the range of Z0 or Zdiff and says when it lies within the tolerance for part of the mask's range. Sections outside the
tolerance only at an end are named in the note. t2.crosstalk uses the nominal value.

The nominal value is the one given here, else the stackup's, else the middle of the range. A stackup value
outside the range is refused until the nominal is given here. Only the ends are judged, not the values
between them. Without a range nothing changes.

## t3

Budget of the field-solver tier.

```yaml
version: 1
t3: {max_sections: 5, max_minutes: 60, f_max_ghz: 5}   # max_sections: openEMS runs only (D-188); optional workers: N (D-091), openems: true (docs/t3.md)
```
