# 03a — Pair names with + and -, active-low names with #

**Goal:** a board whose nets are named CK+, CK- and CS# is checked like one with CK_P, CK_N and CS_N.

**Read:** skewgate/constraints/pairs.py; rules/ddr4.yaml `derive`; constraints/init.py `layer_roles`

Found with a public UltraScale+ board that has no license (tried outside the repository, step 03): KiCad takes `+` and `-`
as a pair, skewgate did not, so the clock and strobe pairs were not judged and the command group had no clock. Its ground plane
with short tracks of 22 nets was not taken for a plane.

**Done when:** tests with such names for every memory pack; init on seven boards unchanged; pushed.

**Out of scope:** strobes named after the memory chip (step 03b).
