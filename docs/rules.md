# Rules

Every finding carries rule id, tier, severity, net or refdes, location (x, y, layer),
measured value, limit and the source of the limit. Values are screening results of the
model described here, not sign-off.

| Rule | Tier | Measures | Against | Known limits of the model |
| --- | --- | --- | --- | --- |
| kicad.drc | 1 | KiCad's own DRC (`kicad-cli`) | the board's KiCad rules | skipped without kicad-cli; KiCad files only |
| t1.open_net | 1 | copper islands per net (tracks, arcs, vias, pads, zone outlines; overlap counts) | 1 island | zone fills and thermal spokes not modelled: isolated pads in a zone can show as open |
| t1.delay_range | 1 | routed delay per net | group `min_delay` / `max_delay` | delay per layer from the stackup (closed form); package delay only with `fpga` data |
| t1.skew | 1 | delay spread in a group, or offset from `relative_to` | `max_skew` | pad-to-pad between `endpoints`; package delay from `fpga.package_delays` or die lengths |
| t1.pair_skew | 1 | P to N delay difference (`_P`/`_N` names) | `max_pair_skew` | `_T`/`_C` pairs are not paired |
| t1.parallel_spacing | 1 | gap of parallel runs longer than `min_run` | `min_gap` or `gap_factor` x width | straight segments; arcs are not screened |
| t2.layer_role | 2 | track length of other nets on a plane layer | 0 (or `max_escape`) | layer roles come from constraints |
| t2.reference_plane | 2 | track length without the reference net's zone above/below | 0 | zone outlines treated as filled; antipads not modelled |
| t2.return_via | 2 | centre distance from a via that changes the reference plane layer to the nearest via of a shared reference net spanning both planes | `max_return_via` | zones treated as filled; transitions between different plane nets (stitching capacitor) counted, not checked (D-089) |
| t2.via_stub | 2 | unused via barrel below the last used layer | `max_stub` | backdrill not modelled |
| t2.crosstalk | 2 | coupled-length screen K/(1+(D/H)^2) | `max_crosstalk` | upper-bound screen; K = 1 until calibrated (D-032, D-038); per-cell calibration (D-078); summed over up to three aggressors per victim (D-085) |
| t2.decoupling | 2 | capacitors with the value on the net within `max_distance` of the device | `min_count` | value parsed from the footprint Value field |
| t2.fpga_pins | 2 | XDC pin/IOSTANDARD against bank VCCO and clock-capable pins | io_standards table | needs an XDC and pin functions in the board |
| t3.field_solve | 3 | openEMS input impedance of selected sections | impedance target | outer-layer microstrips only; skipped without openEMS |
