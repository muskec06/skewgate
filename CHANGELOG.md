# Changelog

Decision numbers (D-NNN) point to docs/DECISIONS.md (replaced ones: docs/history/decisions-archive.md).
Step detail per phase: docs/history/phase-N.md. skewgate is screening, not sign-off.

## 0.32.0 — 2026-12-29

Phase 76 (not published to a package index, D-093). On request a run that found no error because it could not look does not pass. Without the new
options findings, reports and exit codes are those of 0.31.0; no check, limit or reader changed.

### Added

- `skewgate check --fail-on-missing`: exit code 3 in place of 0 when the report has a `MISSING:` line (D-316).
- `skewgate check --require <check>`, repeatable: exit code 3 in place of 0 when that check did not run or, for t1.skew, when a group of the
  constraints meets no net of the board. `INCOMPLETE:` lines say why (D-316).
- The GitHub Action has both as `fail-on-missing` and `require`.

## 0.31.0 — 2026-12-29

Phase 75 (not published to a package index, D-093). AMD's skew limits follow the rate the memory runs at. Nothing changes for constraints that do
not give it: a tier 1 run over 247 board files, 21 of them not usable, and a tier 2 run over the nine boards of the repository give the same
findings with 0.30.0 and with this version (KiCad's own DRC left out; constraints written by each version's init where a file has none).

### Added

- `data_rate: {<pack>: {fpga, memory, actual}}` in constraints.yaml: skew limits from the maker's table for that rate, for ddr3 (UG586), ddr4 and
  ultrascale-ddr3 (UG583) and zynq-ps-ddr3 (UG933, its DDR3L tables) (D-313, D-314).
- Without it a `MISSING:` line says how many t1.skew findings are within what the table allows at some lower rate; `constraints init` writes the
  entry as a comment to fill in for AMD parts (D-315).

### Changed

- Groups of a board that carry a pack's own limit and source, as init writes them per fly-by device, follow `data_rate` (D-315).

## 0.30.0 — 2026-12-28

Phase 74 (not published to a package index, D-093). What a pilot board, BerkeleyLab's Marble, showed about the report. A tier 1 run over 247
board files, 21 of them not usable, with 0.29.0 and with this version differs in 3 files, all by the new reading of a bus on several sheets
(D-309; KiCad's own DRC left out; constraints written by each version's init where a file has none). At tier 2 three of the nine boards of the
repository differ: 22 impedance findings are info now, and one track on a plane layer is measured without the pieces inside vias.

### Added

- `MISSING:` lines under the counts, on the HTML page, and `missing_input` in findings.json: no stackup, KiCad's own made-up stackup, no filled
  zones, and for AMD parts no package delays, each with the way to add it. `constraints init` asks for stackup and fills (D-310, D-312).
- Causes say how many findings are less than 0.1 mm over their limit; one line counts KiCad's findings on libraries, silkscreen and text (D-312).

### Changed

- Impedance is listed as info, without a verdict, on a stackup nobody entered and where a net has 2 mm or less in that section (D-310).
- A track covered by a via of its own net is no finding of t2.layer_role. DRC violations that the project excludes are counted, not reported (D-310).
- `diff`, `--baseline` and `triage update` follow a net to another sheet of the schematic (D-311).
- `constraints init` finds a memory bus whose nets lie on several sheets, and takes a part with 32 data nets or more for a DIMM socket when a larger
  part has as many (D-309).

## 0.29.0 — 2026-12-28

Phase 73 (not published to a package index, D-093). Limits come from the part that has the memory, and LPDDR5 and DDR5 have limits. A
tier 1 run over 247 board files, 21 of them not usable, with 0.28.0 and with this version (KiCad's own DRC left out; constraints written by
each version's init where a file has none) differs in 4 files: one board had another maker's limits before, one has LPDDR5, and one DDR5
board is there in two formats. The nine boards of the repository give the same tier 1 and 2 reports.

### Added

- Rule packs `lpddr5` and `ddr5` with AMD's limits for Versal, from UG863 v1.12. For another controller init says whose limits they are.
  No public board with a Versal part and one of these memories was found to try them on (D-305 to D-307).
- `constraints init` finds LPDDR5 by the balls of the 315-ball package or by net names, and DDR5 by net names, soldered or in a DIMM slot. Half
  a DIMM is a bus of its own; two strobes per byte give groups per nibble; one clock pair can serve both halves (D-306, D-307).
- `trace_only: true` on a group: its shortest and longest delay or length are for the trace on the board, without the package (D-307).
- AMD Versal is known by part name (memory limits only). Vivado's package delays may be given with the header `pin,min_ps,max_ps`.

### Changed

- `constraints init` gives a memory the limits of the part that has its data nets, also behind series resistors, and per bus. Before, a known
  part anywhere on the board was enough, so a board could get the limits of a part that has no memory. **Constraints files written before
  keep their packs: run init again, or look at `includes`, when the memory is not on the part that init named** (D-304).
- PolarFire part numbers need the T behind the digits, so a power chip named MPF5302 is no FPGA any more (D-304).

## 0.28.0 — 2026-12-28

Phase 72 (not published to a package index, D-093). The second processor family, as a trial: TI Sitara AM6x. A tier 1 run over 247 board
files, 21 of them not usable, with 0.27.0 and with this version (KiCad's own DRC left out; constraints written by each version's init where a
file has none) gives the same findings in every file; none of them carries one of these processors with a routed memory.

### Added

- Rule packs with TI's own memory limits: AM62x and AM62Lx, AM64x and AM243x (DDR4, LPDDR4), AM62Ax, AM62Px and AM62Dx, J722S and AM67x
  (LPDDR4), from SPRAD06C, SPRAD66B, SPRACU1A and SPRACN9F. `constraints init` picks them by part name; before, AMD's limits were taken
  (D-300, D-301).
- `min_skew`: the lower side of a skew against a reference, for documents that allow more on one side than on the other (D-301).
- `microstrip_factor`: track on outer layers counts as its length divided by it, as TI asks for DDR4. `max_pair_skew` takes a length too (D-302).
- `with_package: true` holds for limits given as delays too: without package delays the findings are warnings (D-301). A file of package
  delays may name pins by their function, not only by ball.

### Changed

- Files made by converters: a fill without a net takes the net of the vias in it, if there are 3 or more and all are of one net. An inner
  layer whose plane was poured again without its net counts as not known, so nothing that reaches it is reported open. The report names
  both under "not checked" (D-303).
- The report says when 10 or more vias have another net's track in their hole: the converter has probably made blind and buried vias into
  through vias. The findings stay (D-303).
- A clock lag that is only listed, without a limit, no longer keeps t1.skew from judging a board without a stackup when the group's limits are lengths.
- The "not checked" line on negative planes now reads "planes whose net the file does not give".

## 0.27.0 — 2026-12-27

Phase 71 (not published to a package index, D-093). The first processor family, as a trial: ST STM32MP. **Boards that are not fully routed
can have fewer t1.skew findings than before.** A tier 1 and 2 run over 247 board files, 21 of them not usable, with 0.26.0 and with this
version (KiCad's own DRC left out; constraints written by each version's init where a file has none) changes in 25 files: 14 carry an
STM32MP, the other 11 are not fully routed.

### Added

- Rule packs with ST's own memory limits: STM32MP13x and STM32MP15x (DDR3), STM32MP23x and STM32MP25x, STM32MP21x (DDR3L, DDR4, LPDDR4), from
  AN5122, AN5692 and AN5724. `constraints init` picks them by part name where no FPGA has the memory; before, AMD's limits were taken. Not
  checked, as the packs say: the second memory against the first, layers, spacing (D-293, D-295).
- `max_skew`, `min_clock_lag`, `max_clock_lag`, `min_delay` and `max_delay` take lengths (`40 mil`, `1 mm`). They are judged on trace lengths,
  not turned into a delay, on a board without a stackup too for nets without vias. One group holds one unit (D-294). A pair counts as the mean of P and N (D-299).
- `with_package: true` on a group says that its limits count the package. Where the pads store no die length, its skew and lag findings are
  warnings and the report lists the group as not decided (D-297).

### Changed

- With an ST pack, `constraints init` writes the memory's supply plane as a reference beside ground, as ST's guides ask for (D-298).
- pydantic 2.12 or later is needed. Reports of boards whose limits are delays keep their form.

### Fixed

- With `endpoints`, a net that has no track path from one end to the other is not judged for skew, clock lag or delay, and nothing is
  compared with it; the report names it as not checked. Before, the pieces it has were taken as its length, and t1.skew could fail as a
  whole where the strobe or clock was open (D-296). t1.open_net names these nets as before.

## 0.26.0 — 2026-12-27

Phase 70 (not published to a package index, D-093). Pads of IPC-2581 files have the corners that the file gives; KiCad files are read as
before.

### Fixed

- Pads of IPC-2581 files have the corner radius that the file gives. Before, every round corner was taken as a quarter of the pad's smaller
  side, so two pads whose corners nearly meet could be judged wrongly by t1.open_net and t1.short. Of 115 public IPC-2581 files 78 have pads
  with another radius (4,040 of 158,535 pads); no finding of tier 1 and 2 changes on any of the 115.

## 0.25.0 — 2026-12-27

Phase 69 (not published to a package index, D-093). **t1.open_net can name more open places than before**: neighbouring pads of a net that
do not meet no longer count as joined. A tier 1 and 2 run over 247 board files, 20 of them not readable, changes in 55 files, in no other
check (KiCad's own DRC left out).

### Fixed

- Two pads of a net are joined only where their shapes meet, an edge on an edge included, whichever of them comes first. Before, one pad was
  grown by the longer half side of the other: pins side by side counted as joined, which could hide an open net (D-291). In the 55 files
  419 nets have more open places and 10 of them were not named at all before; no file without an open net gets one. On the files whose
  open places kicad-cli lists in full, 38 of 42 changed nets have its count (none before), the other 4 come nearer to it.

### Changed

- Board files are read in about two thirds of the time over 248 files, the largest KiCad files in a third, the largest IPC-2581 files in
  half. The board model and all messages are the same. Graphics on layers that are no copper are skipped before the file is parsed.

## 0.24.0 — 2026-12-26

Phase 68 (not published to a package index, D-093). Checks on large files take less time; no finding changes. The tier 1 and 2 reports of
247 board files, 20 of them not readable, are those of the code of 0.23.0 (KiCad's own DRC left out).

### Changed

- Finding which copper touches takes about a quarter of the time (t2.track_stub a third, t2.via_stub a tenth), t1.open_net two thirds; on
  one board with a plane of 290,000 corners t1.open_net went from 25 s to 3 s. No finding changes (D-287).
- t1.short takes about half the time on the largest files; t2.reference_plane takes less too, t1.stale_fill only where a net has many areas
  on a layer. No finding changes (D-288).

## 0.23.0 — 2026-12-26

Phase 67 (not published to a package index, D-093). Copper that the readers named as unread is read. A run has one check more and can name
new places in t1.short; on the nine boards of this repository that is four warnings on butterstick, for a net tie and three closed jumpers.
The message of t2.via_stub no longer says "backdrill not modelled".

### Added

- Check t1.back_drill: back drills that cut a layer where a track or pad of the net joins the via or pad (D-284).
- t1.short names two nets that a piece of copper without a net joins: tracks, vias, pads, and what footprints and the board draw on copper;
  a warning for closed solder jumpers and antennas (D-285).

### Changed

- Back drills of vias and pads are read (KiCad 10 and IPC-2581): t2.via_stub counts the barrel up to the end of the drill, a layer that is
  drilled no longer connects, and the planes have the drill's hole (D-284).
- Vias and pads with their own copper per layer (KiCad padstacks) are read as they are and no longer named as "not checked"; pads of IPC-2581
  files keep a shape of their own per layer (D-283).

## 0.22.0 — 2026-12-26

Phase 66 (not published to a package index, D-093). The checks take copper where the file has it. A run can lose false dead branches
(t2.track_stub) and find shorts on pads that t1.short left out; on the nine boards of this repository no finding changes.

### Changed

- All checks take a pad's copper where the file has it: shifted from its hole, with its own corner radius, and vias and pads with the ring of
  each layer. Before, t1.short alone did (D-280). On 132 public files two false dead branches (t2.track_stub) go; nothing else changes.
- t1.short compares pads of a drawn shape, chamfered pads and areas drawn on copper by their outline; on 218 public files and exports the
  pads left out go from 8134 to none (D-281).

## 0.21.0 — 2026-12-25

Phase 65 (not published to a package index, D-093). One new check at tier 1, for files that KiCad's DRC cannot read above all; it can name
places on boards that had none. Findings of the other checks stay.

### Added

- t1.short: tracks, arcs, vias and pads of two nets that overlap on a layer, also on files that KiCad's DRC cannot read (IPC-2581). A
  warning where one of the nets has a single pad, else an error (D-277).
- The readers take the shift of a pad's copper from its hole, the corner radius of KiCad pads, and rings that are not the same on every layer
  (KiCad's removed unused layers, pads per layer of IPC-2581); t1.short uses them, the other checks do not yet (D-278).

## 0.20.0 — 2026-12-25

Phase 64 (not published to a package index, D-093). No finding changes; the report says how close the groups are to their limits.

### Added

- `margins` in findings.json and a line in the text: the worst value of every group against each of its delay limits, over the limit or not,
  so that a lane at 8.2 of 8.3 ps no longer reads like one at 0.5 ps (D-273).
- The same for impedance, via stubs, return vias and crosstalk; the page lists them under "Limits per group", and `skewgate diff` names groups
  that kept their limit but came closer to it by more than a tenth.

## 0.19.0 — 2026-12-25

Phase 63 (not published to a package index, D-093). One new check at tier 2; findings of the others stay.

### Added

- t2.track_stub: tracks of group nets that lead nowhere, by length from the last junction to the free end or to a via that nothing else uses;
  a warning, on files of every tool (D-271).

### Fixed

- A track that meets only the tip of a long pad turned by 45 degrees is joined to it.

## 0.18.0 — 2026-12-25

Phase 62 (not published to a package index, D-093). No finding changes; the report says more about what "0 open" rests on.

### Changed

- t1.open_net names the nets that are complete only if areas without a fill in the file are poured, in its note and under "not checked";
  the report said "0 open" on boards with hundreds of missing connections in KiCad's DRC (D-268).
- Reports write net names as KiCad shows them, `EN/PWRON` for `EN{slash}PWRON`; findings.json and constraints.yaml keep the stored form. A
  group's net pattern typed from the screen gets a hint (D-269).
- A change below 0.01 mm reads "under 0.01 mm" instead of "0.00 mm".

## 0.17.0 — 2026-12-25

Phases 60 and 61 (not published to a package index, D-093). Findings of KiCad files stay the same. On IPC-2581 files reports read
differently, findings.json keeps its values; t2.fpga_pins changes on boards whose pads carry no pin functions. Reports of 0.16.0 and before
are still read; 0.16.0 does not read those of 0.17.0 on IPC-2581 files, which have two fields more.

### Added

- IPC-2581 files: the text report, the page and `diff` name copper layers as the file does; constraints.yaml accepts those
  names beside KiCad's. findings.json keeps its names and gains `layer_names`.
- IPC-2581 files: places in the reports are those of the file, y pointing up, in its unit; findings.json keeps its own and gains
  `file_axes`.
- t2.fpga_pins takes the pin functions from the maker's package file (`package_delays` or `pinout`) when the board has none.

### Fixed

- t2.fpga_pins no longer reports "not clock-capable" on a board whose pads carry no pin functions.

### Changed

- Boards load in half the time or less, KiCad and IPC-2581 files alike; findings are the same.
- t1.open_net and t1.stale_fill take about half the time on boards with many areas; findings are the same.

## 0.16.0 — 2026-12-25

Phase 59 (not published to a package index, D-093). **Findings change on IPC-2581 files that Altium or Cadence Allegro wrote.** Findings of
KiCad files stay the same; `init` can write other limits for a Zynq-7000 whose footprint has no pin functions.

### Added

- Pads, vias and nets of pins of Altium's IPC-2581 files (revisions A and B). Before, such a file had none and still "0 open nets" (D-259).
- Negative planes: built from their thermal reliefs and holes. Where the file has no relief, "not checked" names the plane, nets that may
  be joined on it are counted as not judged, and t2.reference_plane reports no gap over it (D-260).
- "Not checked" says when tracks have nets and no pad has one (D-259).
- The report lists the layer names of the file beside those used here.
- `init` names byte lanes without a strobe, which it left out without a word, under `fill:`, and asks for `--pack` where a Zynq-7000's
  processor and logic sides cannot be told apart (D-261).

### Changed

- kicad.drc is skipped on files that are not KiCad's; it was reported as failed.

### Fixed

- `init` takes the processor's memory limits for a Zynq-7000 (400, 484 or 676 balls) also when its pads carry no pin functions, as in every
  IPC-2581 file; it took those of the logic side (D-261).
- IPC-2581 files: a pad both turned and mirrored lies as drawn; a C-shaped pad connects by its copper; Allegro's teardrops are no areas; a
  word in place of a number is read as "not given" (D-259, D-260).

## 0.15.0 — 2026-12-25

Phase 58 (not published to a package index, D-093). **Findings change on boards with drawn copper, pads of a drawn shape or fills that touch
along an edge**: false open nets are gone. Findings from IPC-2581 files change more, as listed below.

### Added

- "Not checked" names the copper of a KiCad file that is not taken as drawn, with the group nets concerned: curves, back-drilled vias, pads
  off their hole, vias and pads with a size per layer, pads of a drawn shape (D-255).
- "Not checked" names a stackup nobody entered: three or more dielectrics, all the same, with er 4.5, as KiCad fills them in. Figures for
  impedance, delay and via stubs rest on it (D-257).

### Changed

- A board file without copper layers is an error; it gave "0 findings" before (D-257).

### Fixed

- KiCad files: lines, arcs, rectangles, circles and polygons with a net on a copper layer are copper of that net (D-255); a pad of a drawn
  shape connects by its shape, a long pad by its ends, two fills by a common edge (D-256); a track free of solder mask has its layer.
- IPC-2581 files: shapes from the file's dictionary are copper, pads keep their angle, and teardrops are no supply. Before, a net with
  teardrops did not go on through its series resistor, and its group was "not routed" (D-257).

## 0.14.0 — 2026-12-25

Phase 57 (not published to a package index, D-093). **Findings change on boards whose stackup has a dielectric of several sheets**: only the
first sheet was read. On other boards with your own constraints they stay the same.

### Added

- t2.via_stub and t2.return_via without their limit are still not run, but their note lists the longest via stubs, with the quarter-wave
  resonance, and the farthest return vias (D-251).

### Changed

- `constraints init` prints `fill:` lines (what it may not invent and a check waits for) before `check:` lines (what it chose itself).
  A script that reads the `check:` lines misses what is now under `fill:` (D-252).

### Fixed

- KiCad's `addsublayer`: every sheet of a dielectric counts. Before, plane distances, via lengths, inner-layer impedance and delay came from
  the first sheet alone, which gave false impedance findings and could hide real ones (D-253).
- A dielectric with a sheet of unknown eps_r is unknown as a whole; the sheet was left out of the height before.
- A board file without layer thicknesses: t2.via_stub is not run instead of finding nothing (D-253).

## 0.13.0 — 2026-12-25

Phases 55-56 (not published to a package index, D-093). DDR3 on Altera and Gowin and LPDDR4 on Efinix get their maker's limits, and the
report starts with skewgate's own findings. Findings on a board with your own constraints do not change; the text around them does.

### Added

- Packs `altera-ddr3` (Arria 10, Cyclone 10 GX, Stratix V, Arria V GZ), `altera-ddr3-balanced` (Cyclone V, Arria V: no write leveling),
  `efinix-lpddr4` (Titanium, Topaz) and `gowin-ddr3` (GW2A, GW3A, GW5A); `constraints init` takes them by part name. Altera and Efinix
  call their numbers recommendations, and the packs say so (D-245).
- `within` in a pack: groups whose nets are matched to each other, whatever the lane rules of the other pack refer to.
- `unverified` in findings.json: the sources of findings that are marked `verified: false` in the constraints (D-249).

### Changed

- The summary and the page count KiCad's DRC apart from skewgate's findings and after them. A count at which KiCad stops listing reads
  "499 or more" or "199 or more" (D-248).
- Findings against a value that `constraints init` guessed read "limit not verified" and come after those against a cited limit. The five
  worst show at most two of one cause (D-249).

### Fixed

- `constraints init` no longer writes DDR3 limits for SDR SDRAM, HyperRAM or PSRAM (D-246).
- `constraints init` no longer asks for the package's speed when the pads store delays in ps.

## 0.12.0 — 2026-12-25

Phases 51-54 (not published to a package index, D-093). LPDDR4 is checked, and DDR3, DDR4 and LPDDR4 on Microchip PolarFire get their
maker's limits instead of AMD's. More memories are found from their balls. Findings on a board with your own constraints change only
where a via sits on the end of a long pad, or where a pair is named in one of the new ways.

### Added

- Pack `lpddr4`: AMD's skew limits, clock window and impedance for LPDDR4 at the Zynq UltraScale+ PS (UG583), with groups per
  channel. `DQS0_T_A`/`DQS0_C_A` and `CK_T_A`/`CK_C_A` are read as pairs (D-236).
- Packs `polarfire-ddr3`, `polarfire-ddr4` and `polarfire-lpddr4`: Microchip's limits for PolarFire and PolarFire SoC;
  `constraints init` takes them for an `MPF` or `MPFS` part. A pack can use another pack's lane rules with `derive_from` (D-240).
- `constraints init` finds LPDDR4 buses by net names or by the balls of the 200-ball package, whatever the nets are called (D-237).
- `constraints init` reads DDR3 x8, DDR4 x16 and DDR4 x8 memories by their balls too; a command ball that is tied off with a
  resistor or goes to a test point only is no part of the bus (D-232).
- Pair names `DQS0P_A`/`DQS0N_A` and `DQS0_t_a`/`DQS0_c_a`.

### Changed

- `constraints init` gives a HyperRAM or flash with eight DQ nets no DDR limits, and names LPDDR4 strobes that reach no other part
  (D-238).

### Fixed

- `t1.open_net` no longer reports a net open where a via sits on the end of a long pad (D-241).
- `constraints init` no longer writes DDR3 limits for an LPDDR4 bus with usual DQ names. A soldered memory whose footprint name has
  DIMM in it is no socket (D-233).

## 0.11.0 — 2026-12-24

Phases 49-50 (not published to a package index, D-093). `constraints init` was run on 39 public boards it had not been written for
(docs/triage/blind-runs.md) and now finds DDR3 buses from the balls of the memory, whatever the nets are called. Findings on a
board with your own constraints change only where series resistors, arrays or teardrops are on its nets, or where a pair is named
in one of the new ways.

### Added

- `constraints init` checks a DDR3 bus against the balls of x16 memories and lists nets whose names say something else under the
  new field `names` (D-226).
- `constraints init` finds a memory bus without `_` before the signal names (`/S0SDQ0`, `/S0SA0`) and one whose data nets
  are called `D<n>` (`RAM_D0` with `RAM_LDQS+`); masks may be called `DQM0` (D-225).
- Pair names: `DQS_P0`/`DQS_N0` and `DQS0P`/`DQS0N` (D-224), `CK`/`~{CK}` (D-226), `DRAM_SDQS0`/`DRAM_SDQS0_B` and
  `ddr_ck_p`/`ddr_ck_n` (D-230).
- Each resistor of an array (RN<n>) joins its two nets as a single series resistor does (D-229).

### Changed

- Series resistors count up to 51 Ohm (47 before); the middle of a split termination joins nothing (D-230).
- Teardrops no longer count as supply zones, which had kept series parts from being seen on boards with teardrops (D-229).
- A DDR3 memory known by its balls is never taken for the controller, nor a second controller for a memory (D-230).
- Tier 1 takes about a third less time on a board with two DDR3 buses (D-227).
- What a run lacked is said: a DRC without `.kicad_pro` used KiCad's default rules; `constraints init` says when no AMD or Lattice
  part was found for the memory pack's limits, and when the memory's supply has a plane. The refusal of a KiCad 5 file names
  `kicad-cli pcb upgrade`.

## 0.10.0 — 2026-12-24

Phases 45-48 (not published to a package index, D-093). A new check, t1.stale_fill, may report boards whose zone fills are older
than their routing; a finding over a slot in a plane now names its cause; `constraints init` knows all 7-series, UltraScale and
UltraScale+ parts and nets named `+`/`-` and `#`. Gaps inside one clearance hole are warnings instead of errors.

### Changed

- A t2.reference_plane finding over a slot names the two vias whose clearance holes meet there and the clearance, or the
  distance, at which copper stays between them (`change`: `clearance`). A gap inside one clearance hole of another net's via
  is a warning now, as for the net's own vias (D-210).
- IPC-2581 files: contours with their cutouts are read as filled copper, so the plane checks see slots and holes as in a KiCad
  file. A file with drawn plane outlines is still checked by outline, and the report says so. Tried on KiCad's exports only
  (D-211).
- `constraints init` proposes plane layers from the zone fills in the board file: supplies that share a layer count together,
  and a net whose zone has no copper there is not listed. A plane with a few short tracks stays a plane (D-216).
- Crosstalk between an outer strip and a strip on the next layer is solved under the solder mask, 1 to 14 % more than without
  it. None of the boards here has such a pair.
- `constraints init` leaves a data bus without address nets (NAND) out when it looks for the memory (D-215).
- t2.fpga_pins no longer reports I/O pins that the board leaves open: KiCad gives each a net of its own, which was taken for a
  signal without a port (D-222).
- The t1.skew note counts and names only groups with a delay limit.

### Added

- t1.stale_fill: copper of one net inside the zone fill of another, so the fills are older than the routing (or two nets are
  shorted). The plane checks rest on these fills.
- Pack `ultrascale`: VCCO per I/O standard of UltraScale and UltraScale+ banks (UG571 Table 1-77); pack `ultrascale-ddr3`
  (UG583). `constraints init` picks them and `ddr4` from the part name (D-213, D-214). Spartan UltraScale+ XP5IO banks are not
  covered.
- Pack `7series` for Kintex-7, Virtex-7 and Spartan-7 (UG471 Table 1-55; D-221).
- `prefixes` takes several prefixes for one pack: two memory buses of one kind get groups of their own (D-215).
- Differential pairs may be named with `+` and `-`, active-low nets with `#` (D-216).
- `constraints init` takes a lane's strobe and mask from the memory's pins when the net names do not tell (D-217).

## 0.9.0 — 2026-12-24

Phases 42-44 (not published to a package index, D-093). Boards whose file holds zone fills get new t2.reference_plane
findings: 0.8.0 and before took each zone as filled up to its outline and could not see slots. `measured` of that rule is now
the longest gap in one piece, no longer the sum.

### Changed

- summary.txt, the terminal output and report.html sum up findings by cause, one line per rule and group with the range of
  what would meet the limit; the "per rule" counts of summary.txt are gone. findings.json: each finding has `group` and
  `change` (D-201).
- t2.reference_plane tests tracks and arcs against the copper as filled in the board file, not the zone outlines: slots,
  clearance holes that run into each other and areas of other nets are found. A finding gives the longest gap in one piece
  instead of the sum. Expect new findings on filled boards; files without fills are checked as before (D-203, D-204).
- t1.open_net and t2.return_via use the same filled copper: two filled areas of one zone are apart unless something joins
  them, and a return via counts where it meets both planes (D-203).

### Added

- An impedance finding names the trace width at which the target would be met in the same cross-section, for a pair with its
  drawn gap (D-199).
- A crosstalk finding names how much farther away its strongest aggressor, or all that are summed, would have to run
  (D-200).
- The board model holds the filled copper of zones as the board file stores it; `skewgate info` prints how many filled areas
  there are (D-203).
- A t2.reference_plane finding names the copper above and below the gap: none, or the plane of another net. findings.json:
  `over` holds these nets; the summary counts them per cause.
- report.html shows where the findings lie: one small picture per layer, each mark links to its row. findings.json: `extent`
  is the area of the board's pads and tracks.

## 0.8.0 — 2026-12-24

Phases 40-41 (not published to a package index, D-093). 0.7.0 and before read the crosstalk of outer-layer traces under
solder mask too low; rerun boards that set `max_crosstalk`.

### Changed

- t2.crosstalk solves outer-layer traces under their solder mask, which raises the coupling by 4 to 29 %; its bound table
  covers the mask too. t2.impedance and t2.crosstalk take `solder_mask` of the constraints, as t1.skew does (D-193).
- Impedance of traces and pairs is solved in tier 2 as `t2.impedance`, no longer in tier 3 (up to 3 s per board). In a
  triage file, change `t3.field_solve` to `t2.impedance` on the impedance rows. Tier 3 keeps via-stub resonance and, with
  `t3: {openems: true}`, the openEMS runs (D-192).

### Added

- With a mask range in `solder_mask`, t2.impedance solves outer sections at its ends too: a finding gives the range and says
  when it holds for part of it only; sections outside only at an end are named in the note (D-196).
- A group may set `rise_time` without `max_crosstalk`: t2.crosstalk then reports no finding and lists the five victims with
  the largest solved noise in its note (D-197).
- `skewgate triage retire` moves rows a run no longer reports to the triage file's `retired` list, with a reason;
  `triage rename` gives a row its finding's new name, and `triage update` offers likely matches and keeps the file's own
  leading comments and other keys (D-194).

## 0.7.0 — 2026-12-23

Phases 38-39: tiers 2 and 3 report solved values instead of bounds, for every section, without an external tool (not
published to a package index, D-093). Behaviour changes come first; a board checked with 0.6.0 can give other findings,
so rerun its triage (`skewgate triage update`).

### Changed

- Tier 3 solves every section; `t3.max_sections` limits openEMS runs only. Nets with the same layer, cross-section and
  target share one finding, so the subject of an impedance finding is now `<net> <layer> <width> mm (<target>)`: rows of
  a triage file with the old subjects must be written again (D-188).
- t2.crosstalk reports the solved noise instead of an upper bound: it solves the victims whose bound is over the limit
  (one finding per victim). With trial limits it flags 7 of 18 data nets on artix-dc-scm and 6 of 64 on the DDR4 tester,
  before 18 and 54. Tier 3 no longer solves crosstalk (D-185).
- Outer-layer impedance in tier 3 is solved by skewgate itself, with the solder mask, and no longer needs openEMS: tier 3
  on the reference board takes seconds instead of 9 minutes. Values rise by 2 to 3 % on narrow lines (openEMS read low
  there). `t3: {openems: true}` brings openEMS back; `skewgate doctor` asks for it only then (D-184).
- Pair impedance on outer layers is solved with the solder mask the stackup describes; it lowers Zdiff by 4 to 12 %
  (D-190).

### Fixed

- The solve of pairs, inner-layer traces and crosstalk rounded dimensions to grid cells (Zdiff up to 6 % off) and read
  outer-layer crosstalk too low at wide gaps; the tier-2 bound table follows (D-189).
- Tier 3 waits for its worker processes to close; it could print "Bad file descriptor" when the program ended.

## 0.6.0 — 2026-12-23

Phases 35-37: one signal is followed through series resistors and net ties, Zynq-7000 has an I/O pack, and the 2D
solves take milliseconds (not published to a package index, D-093). Behaviour changes come first; a board checked with
0.5.0 can give other findings, so rerun its triage (`skewgate triage update`).

### Changed

- A net cut by a series resistor (R<n>, up to 47 ohm, between two signal nets) is measured from chip to chip, with the
  distance between the resistor's pads; before, only the part up to the resistor counted (D-172).
- t2.crosstalk takes a signal that goes on behind a series resistor or a net tie as one victim or aggressor, named as in
  its group; before, only the nets named in the group were looked at (zynq7035-som trial: 2 mm of coupled address
  length before, 2.6 m now; D-177).
- `constraints init` puts a net cut by a resistor into its group under the name it has at the DRAM, and lists every part
  of such a signal for the tier-2 checks. The packs know KiCad overbar names (`~{CAS}`) and `CK_E` in address groups.
- t2.fpga_pins no longer asks for a port on I/O pins that hold a bank's references: VREF pins on a reference net, VRN
  and VRP pins with nothing but their DCI resistor (D-182).
- Tier-3 results of 0.5.0 are not taken from the cache; each section is solved once again.

### Added

- Family pack `zynq7` (Zynq-7000 PL banks); `constraints init` includes it and writes the `fpga` entry (D-178).
- `constraints emit-kicad --board` warns when KiCad would stay silent on a rule in ps because the project beside the
  board gives its nets no tuning profile, and says so above the rule in the file (D-179).
- `constraints init` and t1.skew say when the FPGA's pads store die lengths that are not in the delay (D-173).

### Faster, same findings

- The 2D cross-section solves of tier 3 are direct: the crosstalk trial on zynq7020-som takes 1 s instead of 13 minutes
  (D-181). skewgate sets `OPENBLAS_NUM_THREADS=1` for itself unless you set it.
- Boards read from IPC-2581 are checked in seconds instead of minutes (artix-dc-scm export, tier 2: about 4 minutes
  before, 10 s now; D-175).
- t2.crosstalk drops far-apart tracks before it compares net names: three times faster on butterstick.

## 0.5.0 — 2026-12-23

Phases 32-34: limits that act inside KiCad 10, coupled noise added up along the route, and a length fix found by
comparing with KiCad net by net (not published to a package index, D-093). Behaviour changes come first; a board
checked with 0.4.0 can give other findings, so rerun its triage (`skewgate triage update`).

### Changed

- Routed length counts the track between two vertices inside the same pad. It was skipped, so a net came out up to 1 mm
  (5.6 ps) short; two pair-skew findings on ButterStick were false alarms for this reason (D-167).
- t2.crosstalk adds coupled noise up piece by piece along the route, each piece at its own gap, instead of taking
  the smallest gap for the whole coupled length; one constant gap gives the same value as before (D-160).
- The tier-3 crosstalk solve adds up the same pieces with solved coupling; a finding names the number of solved
  cross-sections and the share that still rests on tier-2 bounds (D-161).
- Both place noise in time on nets with three to eight pads too (two ranks, fly-by), for every driver and every pad;
  such nets counted all pieces as if in one place (D-170).
- `emit-kicad --board` and `emit-altium --board` write no delay rule for nets whose package delay the tool cannot see: a
  `package_delays` file that does not exist (named in the output line), or package delays that are not on the pads (D-169).
- A net that matches several net classes gets the class KiCad 10 names: lowest priority, then name; it was the first
  matching pattern (D-169).

### Added

- `constraints emit-kicad` and `emit-altium` take `--board FILE` and then write the limits the included packs derive
  from the board's nets; without it the output line names the missing packs. The KiCad line also counts the limits
  that are only comments.
- `emit-kicad` says when its rules are in ps: KiCad applies those only to nets whose net class has a tuning profile,
  and KiCad 9 ignores a file that holds them (D-162).
- `constraints kicad-pro --apply` writes the tuning profiles into the project and names them in the net classes, so
  emitted rules in ps act in KiCad 10 (D-165).
- `emit-kicad --board` writes skew against a strobe or clock, and pair skew, as KiCad rules for the groups KiCad measures
  as skewgate does; the others stay comments that give the reason (D-166).
- `constraints kicad-pro` gives new net classes a priority by how specific their patterns are; with equal priorities
  KiCad took the first class by name (D-165).
- KiCad 10: scripts/install_tools.sh installs it, and kicad.drc waits up to 300 s instead of 120 s, because KiCad 10
  is slower on some boards (D-164).

## 0.4.0 — 2026-12-22

Phases 20-31: reports that name their gaps, constraints files from the board, Lattice ECP5, several DRAMs per bus
and solved outer-layer delays (not published to a package index, D-093). Behaviour changes come first; a
board checked with 0.3.0 can give other findings, so rerun its triage (`skewgate triage update`).

### Changed

- KiCad's DRC (kicad.drc) is a tier-2 check; `--tier 1` no longer runs it. Run `--tier 2` for DRC findings (D-148).
- Outer-layer delay in the tier-1 delay checks comes from a 2D solve with solder mask, pairs in odd mode at the
  routed gap, when the mask's thickness and eps_r are known; else the closed form as before. The t1.skew note
  names the source per layer. zynq7035-som: 14 -> 37 findings (D-150, D-151, D-152).
- With a solder-mask tolerance in constraints.yaml, a delay finding that does not hold at every end of the range
  is a warning with its value range and does not set exit code 1. Without a range nothing changes (D-155).
- `skewgate lengths`, the tuning profiles of `constraints kicad-pro` (new "(pair)" profile) and the saturation
  length of t2.crosstalk use the same solved speed (D-156).
- DQS pairs are judged against CK in the ddr3 pack (0 to 1600 ps, UG586) and the ddr4 pack (-149 to +1796 ps,
  UG583): new rule t1.clock_lag (D-135, D-142).
- findings.json has the new keys `method` (per finding), `not_checked` and `devices`; `skewgate diff` and
  `--previous` still read older files (D-110, D-111, D-143).

### Added

- Reports: how each value was measured, what was not checked, one row per DRAM with its worst
  address/command skew and CK-DQS lag (D-110, D-111, D-143).
- Commands: `constraints init` writes a starting constraints.yaml from the board, `--compare` checks a file
  against it (D-113, D-117); `explain` describes a check (D-114); `doctor` says which tiers can run here (D-118).
- `solder_mask` in constraints.yaml: thickness and eps_r with source, optional ranges (D-154, D-155).
- Lattice ECP5: packs `ecp5-ddr3` (FPGA-TN-02038) and `ecp5` (FPGA-TN-02032), LPF pin files and pinout CSV for
  t2.fpga_pins (D-120, D-124, D-125, D-126).
- Several DRAMs per bus: two ranks (D-129 to D-131), fly-by (D-133 to D-135), Zynq PS bus with pack
  `zynq-ps-ddr3` (UG933) and buses cut by net ties (D-139, D-141), DIMM sockets with `topology: {<pack>: dimm}` (D-146).
- Names: nets on KiCad sub-sheets match the packs (D-116); pairs named `_T`/`_C` count as pairs (D-145).
- KiCad 10 pad `die_delay` is used as package delay in t1.skew (D-140).
- Boards: flyby-fixture (synthetic, D-133) and zynq7035-som (public, fetched, D-138).
- Documents: docs/quickstart.md; docs/constraints.md on values for the crosstalk screen, which no pack sets
  because no DDR noise ratio was found to cite (D-158); tests run the quick start and docs/review.md.

### Fixed

- Routed length: neighbouring legs of a tight tuning pattern that overlap in copper are no longer a shortcut;
  t1.skew values move by up to 1.4 ps on the public boards, more on tightly tuned nets (D-147).
- docs/workflows.md says which limits `emit-kicad` / `emit-altium` leave out, pack-derived groups among them.

## 0.3.0 — 2026-12-18

Phases 17-19: review in CI, speed II and repeatability (not published to a package index, D-093).

- `skewgate watch --tier 3` reuses unchanged T3 sections like `check` (`--no-cache`); cache files
  not used for 30 days are deleted at the next T3 run (D-107).
- openEMS values repeat run to run: the run goes to energy 1e-6 and the probes are cut where the
  signal has settled, not where openEMS stopped (artix DDR3 line 80.98 ohm, was 80.86-81.10; D-106).
- `python -m skewgate.ci --base-ref REF` and the Action input `compare-base`: diff against the pull
  request base in the job summary and report.html (D-102).
- t2.via_stub builds the board's net items once instead of once per net: DDR4 tester 21 s -> 0.2 s,
  same findings on all four boards.
- t2.return_via and the T3 via-stub selection build net items once per board too: DDR4 tester T3
  field solve 23.5 s -> 3.0 s.
- `skewgate check --tier 3` reuses unchanged T3 section results from `<out>/cache/t3`; `--no-cache`
  turns it off (D-104).
- `skewgate watch` prints only the findings that are new, gone or changed since the previous run;
  `--full` keeps printing the whole summary.

## 0.2.0 — 2026-12-18

Phases 14-16: coverage, workflow and review speed (not published to a package index, D-093).
Review loop: docs/review.md.

- T3 solves single-ended impedance on inner layers with the own 2D solver (D-084).
- Crosstalk (T2 screen and T3 solve) is summed over the victim's two largest same-layer and
  largest adjacent-layer aggressors (D-085).
- `skewgate check --baseline triage.yaml` and the Action input `baseline` compare a run with a
  triage file (D-086).
- Gate results count only while fresh for the current code (D-087).
- New T2 check `t2.return_via`: a return via of a shared reference net within `max_return_via`
  where a group net changes its reference plane layer (D-089); HDI fixture seeded fault 4.
- `skewgate triage init/update` starts and updates a triage file from a run's findings.json (D-090).
- T3 solves own-solver sections in parallel processes; `t3.workers` also runs openEMS in parallel (D-091).
- A `package_delays` file that is absent leaves the package delay out with a note instead of failing
  t1.skew (D-096).
- kicad-cli DRC runs in a background thread from before the board is read; `t1_wall` in
  evals/runtimes.json (D-097).
- `skewgate diff old.json new.json [--out diff.md]` lists new, gone and changed findings (D-098).
- HTML report: verdict and change columns with `--baseline` / `--previous`; Action input `previous`;
  unquoted YAML true/false verdicts accepted (D-099).

## 0.1.0 — 2026-12-11

First versioned release (not published to a package index).

- Phase 0, foundation: package skeleton, own KiCad board reader, findings model and report
  (summary.txt, findings.json), fixture boards (D-001..D-019).
- Phase 1, T1 fast checks: KiCad DRC through `kicad-cli`, open nets, length/delay windows,
  skew groups, pair skew, parallel spacing (D-020..D-025).
- Phase 2, constraint compiler: constraints.yaml schema with a source on every limit,
  KiCad .kicad_dru output, net classes and tuning, rule packs ddr3/ddr4/artix7 (D-026..D-029).
- Phase 3, T2 checks: layer roles and reference planes, via stubs, crosstalk screen,
  decoupling count, FPGA pins/banks/clocks from an XDC (D-030..D-034).
- Phase 4, reference board: artix-dc-scm run and triaged, seeded faults (D-035..D-041).
- Phase 5, T3 + DDR4: openEMS wrapper (subprocess), section selection, DDR4 pack and board
  (D-042..D-046).
- Phase 6, ECAD interop: IPC-2581 reader equal to the KiCad reader on the committed boards,
  Altium rule import, export and watch docs (D-047..D-049).
- Phase 7, product: HTML report, GitHub Action, user docs, wheel with rule packs inside,
  licensing (AGPL-3.0-only + commercial) (D-050..D-052).
- Phase 8, field validation: pack values checked against the vendor PDFs, own 2D coupled-line
  solver for crosstalk, KiCad 6 boards, ButterStick as third board (D-053..D-063).
- Phase 9, accuracy: crosstalk screen calibrated from the 2D solve, segment and breakout
  impedance targets, broadside coupling between planes (D-064..D-068).
- Phase 10, coverage: differential impedance solve (Zdiff = 2 Zodd), outer-layer broadside,
  synthetic HDI fixture board with blind/buried/micro vias (D-069..D-072).
- Phase 11, solver reach: T3 budget shared per section kind, via-stub quarter-wave
  resonance, fixtures that kicad-cli loads (D-073..D-076).
- Phase 12, hardening: via kind from its span in the KiCad reader, crosstalk screen table per
  w/H and S/H cell, run-time record per board (D-077..D-080).
- Phase 13, release readiness: docs/t3.md, version 0.1.0, this changelog, wheel install test
  that runs all three tiers on the HDI fixture outside the repo.
