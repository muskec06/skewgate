# 01b — Delay through net ties

**Goal:** a net split by net-tie footprints (KiCad `net_tie_pad_groups`) is measured end to end,
as on zynq7035-som where every fly-by address/CK net is cut into `_S0/_TAP0/_S1/_TAP1/_TERM`.

**To do**
- skewgate/board/: read `net_tie_pad_groups`; the board model lists tie groups (refdes, pads, nets).
- Delay of a chain: routed path from the driver pad through the tie pads to a receiver pad on
  another net of the chain (the tie itself counts as zero length); used where a group's member
  has no pad on an endpoint but its chain does.
- Tests: builder board with a two-tie chain; zynq7035-som: U1 to U10 and U1 to U9 on PS_DDR_A0.

**Done when:** tests pass; pushed.

**Out of scope:** constraints for zynq7035-som (01c); new limits.
