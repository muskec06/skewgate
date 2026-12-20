# Triage — flyby-fixture (synthetic DDR3 fly-by, scripts/make_flyby_fixture.py)

Run: `uv run skewgate check boards/flyby-fixture/flyby-fixture.kicad_pcb --tier 2 --constraints boards/flyby-fixture/constraints.yaml`
Constraints: `constraints init` output, committed as generated (D-134): the ddr3 pack's groups to
U2, `*_D1`-`*_D3` address/command and CK groups to U3-U5, each lane to its own DRAM.
Machine-readable verdicts: flyby-fixture.yaml.

| Finding | Count | Verdict | Reason |
| --- | --- | --- | --- |
| t1.skew ADDR_CMD_D2 A2 vs CK at U4 | 1 | true | seeded fault 1: +8 mm stub, +36.1 ps vs +/-25 ps |
| t1.clock_lag DQS3_pair P and N vs CK at U5 | 2 | true | seeded fault 2: lane 3 12 mm longer, CK minus DQS3 -32.0 ps, below 0 ps (UG586 p. 178) |
| kicad.lib_footprint_issues U1-U5, RN1 | 6 | n/a | the "fixture" footprint library is not installed |

Seeded fault 2 (lane 3 is 12 mm longer, CK-to-DQS out of line at U5) is found by t1.clock_lag
since phase-26/03 (D-135); lanes 0-2 show CK minus DQS in the window (note line of t1.skew).
The t1.skew note lists lane nets as "not measured" for DDR3_T2, the T2 reference group with no
delay limit, which is measured U1 to U2 only.
