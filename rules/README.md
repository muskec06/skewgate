# Rule packs

Interface and device-family constraints as data (YAML), one file per pack,
for example `ddr3.yaml` or `artix7.yaml`. Every value cites its source
(document name, revision, section). Filled in phase 2.

## Format

A pack is a constraints file (schema v1, skewgate/constraints/schema.py) with
a `pack` header, optional lane `templates` and `derive` rules that build one
group per lane from board net names (or `derive_from: <pack>` to use another pack's rules). Use it with `includes: [ddr3, artix7]`
in a board's constraints.yaml; the board's own entries replace pack entries
of the same name.

| Pack | Content | State |
| --- | --- | --- |
| ddr3.yaml | DQ lanes vs DQS, address/command vs CK, CK/DQS pair skew, impedance targets (UG586) | all values `verified: false` |
| artix7.yaml | notes on package delay, bank VCCO, clock-capable pins | no limits yet |
| 7series.yaml | Kintex-7, Virtex-7, Spartan-7: VCCO per I/O standard (UG471 Table 1-55) | bank VCCO |
| zynq7.yaml | VCCO per I/O standard of the PL banks (UG471 Table 1-55) | bank VCCO |
| ultrascale.yaml | VCCO per I/O standard of HP, HR and HD banks (UG571 Table 1-77), GC and HDGC clock pins | bank VCCO |
| polarfire-ddr3.yaml, polarfire-ddr4.yaml | DDR3 and DDR4 on Microchip PolarFire (same guide, 7.1 and 7.3); derive rules of ddr3.yaml and ddr4.yaml | skew, impedance |
| polarfire-lpddr4.yaml | LPDDR4 on Microchip PolarFire (memory controller guide rev. H, 7.4.2); derive rules of lpddr4.yaml | skew, CK to DQS, length, impedance |
| ultrascale-ddr3.yaml | DDR3 on UltraScale and UltraScale+, PL and PS (UG583 Tables 29-34, 40, 41) | skew, CK to DQS, impedance |

A value is set to `verified: true` only after the owner has checked it
against the cited document revision and section. Reports count unverified
limits and mark findings that use one.
