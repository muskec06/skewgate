# 04 — STM32MP boards

**Goal:** the packs give findings that hold when looked at on the public boards.

**To do**
- The routed public boards (two DDR3, two LPDDR4) from `init` to the report. Look at every finding: true, false or not to be decided. Net
  names that the lanes miss are the likely fault.
- Package lengths: ST has them in the Excel files of its routing example zips. Look at the terms of use before downloading; if an account or
  an agreement is needed, stop and ask the owner. How much do they change on one board?
- Boards and findings stay outside the repo; the repo gets counts and faults of skewgate only. Tests on fixtures of our own.

**Done when:** no false finding left without a known cause; pushed.

**Out of scope:** judging the designs in the repo.

**From 71/03:** a board file without a stackup (one of the four routed boards) skips t1.skew for want of eps_r, which a
limit in mm does not need; judge what the via lengths allow.

**Boards:** the four routed ones, and a fourth STM32MP2 board (armv, MP255, tracks present) that 71/01 did not count.
