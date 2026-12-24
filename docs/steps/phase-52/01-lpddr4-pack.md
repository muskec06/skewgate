# 01 — LPDDR4 pack

**Goal:** an LPDDR4 bus has limits with a source.

**To do**
- `rules/lpddr4.yaml` from AMD UG583 v1.29, Ch. 2, PCB Guidelines for LPDDR4 Memories without ECC (PS), Tables 48 to 54 (pp. 69-78;
  Table 67 with ECC gives the same skew limits): address, command, control to CK of the channel 8 ps; DQ/DMI to DQS 5 ps;
  CK to DQS -500 to 2500 ps; pairs 2 ps; impedance as in the tables. Read each value from the page, not from this file.
- Lanes and commands per channel from net names: `DQ0_A`, `DMI0_A`, `DQS0_T_A`, `CA0_A`, `CK_T_A`, and forms with the channel left out
  or bits numbered 0 to 31. `CS`, `CKE` as the tables have them; `ODT_CA` and `RESET_N` stay out.
- docs/constraints.md, docs/triage/pack-sources.md, tests on built boards.

**Done when:** pack tests; the boards here unchanged; pushed.

**Out of scope:** init (02); LPDDR4X, LPDDR5 and DDR5 limits.
