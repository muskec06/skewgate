# Rules

Every finding carries rule id, tier, severity, net or refdes, location (x, y, layer),
measured value, limit and the source of the limit. Values are screening results of the
model described here, not sign-off.

| Rule | Tier | Measures | Against | Known limits of the model |
| --- | --- | --- | --- | --- |
| kicad.drc | 2 | KiCad's own DRC (`kicad-cli`) | the board's KiCad rules | skipped without kicad-cli; KiCad files only |
| t1.open_net | 1 | copper islands per net (tracks, arcs, vias, pads, zone fills; overlap counts, two pads by their shapes, edge on edge included, D-291) | 1 island | zones as filled in the board file, thermal spokes included; a file without fills, or IPC-2581 with drawn outlines (D-211): outlines, where a pad cut off inside a zone does not show (D-203) |
| t1.back_drill | 1 | copper layers that a back drill cuts while a track or pad of the net joins the via or pad there (D-284) | 0 | every net; no constraints needed; the depth is that of the file, no tolerance |
| t1.short | 1 | overlap of tracks, arcs, vias, pads and drawn areas of two nets on a layer, one finding per pair of nets and place | 0: edge on edge is a finding | copper without a net counts where one connected piece of it joins two nets (one finding for each net beside the one with the most pads); a warning where a part joins its own pads with it, as a closed solder jumper or an antenna does, and in a file that does not mark net ties only named in the note (D-285). Left out: text and curves on copper, fills (t1.stale_fill), pads whose shape the file does not draw (the note counts them), nets that a net tie joins; pads of pins that KiCad calls free, unless two nets meet on one; pads of one pin whose nets differ in name only; no clearances. A net with one pad gives a warning (often a ball that is not connected inside the part). A file of another tool has no word for net ties: pads of one part that lie on each other count as one (D-277, D-278, D-281). KiCad 9 and 10 write turned pads whose copper is off the hole to a wrong place in IPC-2581, so for a KiCad board use the .kicad_pcb |
| t1.stale_fill | 1 | tracks, vias and pads of other nets inside a zone fill, per zone net and layer | 0 | KiCad keeps fills clear of other nets, so this is a board changed after its last fill, or a short; a fill that became too small because copper went away is not seen (D-207) |
| t1.delay_range | 1 | routed delay per net | group `min_delay` / `max_delay` | delay per layer from the stackup, outer layers as in t1.skew; package delay only with `fpga` data. Limits given as lengths are judged on lengths, as in t1.skew; with `trace_only` on the part on the board alone (D-307) |
| t1.skew | 1 | delay spread in a group, or offset from `relative_to` | `max_skew`, `min_skew` | pad-to-pad between `endpoints`; package delay from `fpga.package_delays` or die lengths; groups `G` and `G_R1` (two ranks): branch delay rank 1 minus rank 0 on shared nets in the note, not judged (no limit); outer layers: solved speed with pair coupling when the stackup gives mask thickness and eps_r, else closed form (docs/t3.md, D-151); the note names the source. A limit given as a length (mm, mil) is judged on lengths: track plus via plus the die length the pads store, a pair as the mean of P and N, no speed (D-294); warnings where the limit counts the package and the pads store no die length (D-297). Between `endpoints` a net without a track path from one to the other is not judged and named under what was not checked (D-296) |
| t1.pair_skew | 1 | P to N delay difference (`_P`/`_N` or `_T`/`_C` names) | `max_pair_skew` | other pair names (`+`/`-`, `#`) are not paired |
| t1.clock_lag | 1 | `clock` delay minus each member's delay, both between the group's endpoints (pair: mean of P and N) | `min_clock_lag`, `max_clock_lag` | judged only where the clock is routed to the same DRAM; ddr3 pack: CK after DQS at each DRAM, 0 to 1600 ps (UG586 p. 178, D-135). Limits given as lengths are judged on lengths, as in t1.skew |
| t1.parallel_spacing | 1 | gap of parallel runs longer than `min_run` | `min_gap` or `gap_factor` x width | straight segments; arcs are not screened |
| t2.layer_role | 2 | track length of other nets on a plane layer | 0 (or `max_escape`) | layer roles come from constraints |
| t2.reference_plane | 2 | longest piece of track without the reference net's copper above/below | 0 | uses the fills in the board file, as old as the last fill in KiCad (t1.stale_fill); a file without fills: outlines (D-203). Voids around the net's own vias do not count; a gap no longer than one such void, or than the clearance hole of another via it lies in, is a warning (D-204, D-210); the finding names the copper that lies there instead, and for a slot between two clearance holes the clearance at which copper stays between them (geometry of the file: pitch, copper size, zone minimum width; whether that clearance can be made is for the owner to judge) |
| t2.return_via | 2 | centre distance from a via that changes the reference plane layer to the nearest via of a shared reference net spanning both planes | `max_return_via` | planes and return vias read off the fills in the board file, else outlines (D-203); transitions between different plane nets (stitching capacitor) counted, not checked (D-089); without any `max_return_via` the check counts as not run and its note names the farthest (D-251) |
| t2.via_stub | 2 | unused via barrel below the last used layer | `max_stub` | the barrel of a back-drilled via counts up to the last layer that the drill cuts, not to where the drill may stop short of it (D-284); without any `max_stub` the check counts as not run and its note names the longest stubs, with their quarter-wave resonance (D-251) |
| t2.track_stub | 2 | track of a group net from a free end back to the last pad, area, junction or via that leads on (D-271) | the width of the track | warning; needs only groups; a via that nothing else uses counts as an end, its barrel is t2.via_stub's; one that reaches a negative plane without a net does not (D-260); copper without a pad is left out |
| t2.impedance | 2 | Z0 of every trace and Zdiff of every pair with a target, own 2D solve per cross-section (D-192) | `impedance` target +/- `tolerance` | one finding per layer, cross-section and target, with the width that would meet the target (D-199); roughness, etch shape and loss not modelled; without mask data in the stackup outer layers are solved bare (the message says so) |
| t2.crosstalk | 2 | coupled noise added up along the route, % of the aggressor swing, by the 2D solve of each cross-section (D-185) | `max_crosstalk` | runs only when a group sets `rise_time`, judges only with `max_crosstalk` (no pack sets them, D-158), else lists the largest noise in the note (D-197); a finding names the distance that would meet the limit (D-200); a victim whose upper bound is within the limit is not solved. Upper bound: same-layer pairs calibrated on the 2D solve (D-078), others K/(1+(D/H)^2) (D-032); each parallel piece counts with its own gap, added up over one rise time (D-160); summed over up to three aggressors per victim (D-085) |
| t2.decoupling | 2 | capacitors with the value on the net within `max_distance` of the device | `min_count` | value parsed from the footprint Value field |
| t2.fpga_pins | 2 | XDC or LPF pin/I/O standard against bank VCCO and clock-capable pins | io_standards table | needs an XDC or LPF; pin functions from the board or the maker's package file, without them ports against nets only |
| t3.field_solve | 3 | quarter-wave resonance of via stubs over `max_stub`; with `t3: {openems: true}` also Z0 of the worst outer-layer traces by openEMS | 2 x `f_max_ghz`; impedance target | pad capacitance ignored; openEMS lines without mask; limits and models in docs/t3.md |

## Measurement methods (D-111)

Every finding names how its measured value was obtained (`method` in findings.json, after the
value in summary.txt, a column and a legend in report.html). `skewgate diff` ignores it.

| Method | How the value is obtained |
| --- | --- |
| kicad-cli-drc | KiCad's own DRC, run as `kicad-cli pcb drc` (subprocess); value as KiCad reports it |
| back-drilled-layer | copper layers that a back drill cuts while a track or pad of the net joins the barrel there |
| connectivity | pads, tracks, vias and zones joined by touching copper per net; open = more than one island |
| in-foreign-fill | tracks, arcs (points at most 0.1 mm apart), via and pad centres of other nets inside a zone fill |
| routed-delay | routed length per layer x stackup delay per mm, plus via, die and package delay where given |
| routed-length | routed track plus via length, plus the pads' die length where the board stores it (D-294) |
| copper-overlap | how far tracks, arcs, vias and pads of two nets lie over each other on a layer; fills left out |
| segment-gap | edge-to-edge gap of parallel track segments of two nets over the overlap length |
| layer-role | tracks found on a layer whose role in the constraints is plane |
| zone-under-track | track points at most 0.1 mm apart tested against the reference nets' copper on adjacent layers: the fills in the board file, else zone outlines; longest gap |
| via-stub-length | via barrel length beyond the last copper layer the net uses at that via, up to the end of a back drill |
| track-stub-length | track length from a free end back to the last pad, area, junction or via that leads on |
| crosstalk-screen | closed-form bound from gap, height and coupled length; calibrated on the 2D solve in range |
| decoupling-count | capacitors (C*, power and ground pad) per device, each given to the nearest power pin |
| decoupling-distance | centre distance from a capacitor to the nearest rail pin of the device |
| xdc-pins | XDC or LPF ports matched by normalised name to nets on the FPGA pads; banks, clocks from pin functions |
| return-via-distance | centre distance from a layer-change via to the nearest via of a shared reference net |
| openems-fdtd | openEMS FDTD line with lumped port and load; probes cut where the signal has settled (D-106) |
| 2d-solver | own 2D electrostatic cross-section solve (single line) |
| 2d-solver-coupled | own 2D electrostatic cross-section solve of coupled lines (even/odd modes) |
| stub-quarter-wave | quarter-wave resonance of the via stub length with the stackup's effective permittivity |
