# 03b — Track vertices inside pads

**Goal:** the routed length counts the piece of track between a pad's center and a vertex inside the pad.
Found in 33/03: board/length.py joins every track end that lies inside a pad to the pad at 0 mm. When a route has a
vertex inside the pad, the path starts at that vertex and skips the piece to the center: up to 0.24 mm per pad,
2.9 ps per net on zynq7035-som (PL_DDR_DQS3_P, PL_DDR_DQ12, PS_DDR_DQ25, PS_DDR_DM3), against limits of 5 to 10 ps.

**To do**
- Convention: the end nearest to the center joins at 0 mm, any other end in the pad at its distance from that end.
  Measured with kicad-cli 10.0.9 on a 30 mm track between 0.4 mm pads: end 0.1 mm short of the center 29.90 mm (not
  added), both ends 0.1 mm beside the center 30.00 mm, vertex 0.14 mm from the center 30.02 mm per pad.
- Test against KiCad: 80 lane nets of zynq7035-som with skewgate's profiles (single nets within 0.25 ps, corners inside pads; pairs differ up
  to 1.4 ps because a KiCad profile has one pair speed).
- Rerun the public boards; triage rows and goldens that change, each with its reason.

**Done when:** the nets above agree with KiCad; no untriaged finding; pushed.

**Out of scope:** the speed of coupled pairs.
