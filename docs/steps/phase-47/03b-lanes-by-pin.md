# 03b — Strobes and masks found by pin

**Goal:** a lane finds its strobe and mask when their nets are named after the memory chip (`U2_LDQS+`, `U3_UDM#`), not after
the bus.

**Read:** constraints/init.py `_lane_nets`, `_flyby`; constraints/packs.py `derive_groups`; pin functions in board/model.py

**To do**
- For a lane whose strobe is not found by name, init looks at the pins: PS_DDR_DQ and PS_DDR_DQS_P at the FPGA; DQL, DQU, DQSL_t,
  LDQS, UDQS, DML at the memory. It writes the lane with that strobe and mask, and the strobe pair with its clock.
- The names win where they fit; a note says which lanes came from pins.

**Done when:** tests with pins of a x16 DDR4 and DDR3 device; init on seven boards unchanged; pushed.

**Out of scope:** boards without pin functions.
