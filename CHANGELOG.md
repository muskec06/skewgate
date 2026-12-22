# Changelog

Decision numbers (D-NNN) point to docs/DECISIONS.md (replaced ones: docs/history/decisions-archive.md).
Step detail per phase: docs/history/phase-N.md. skewgate is screening, not sign-off.

## Unreleased

- Documents checked against the current output: warnings from the mask tolerance explained (docs/review.md), and
  docs/workflows.md says which limits `emit-kicad` / `emit-altium` leave out (pack-derived groups among them).
- t2.crosstalk names what it needs when it skips, and `constraints init` says where the two values come from;
  docs/constraints.md has a section on them. No pack sets them: no DDR noise ratio was found to cite (D-158).
- One outer-layer speed everywhere: `skewgate lengths` (new `--constraints` option for solder_mask), the tuning
  profiles of `constraints kicad-pro` (new "(pair)" profile at the class's pair width and gap) and the
  saturation length of t2.crosstalk use the solved speed and name its source (D-156).
- `solder_mask` takes a tolerance (min/max thickness and eps_r): the tier-1 delay checks also judge at its ends;
  a finding that does not hold at every end becomes a warning with its value range, nets over the limit
  only at an end are named in the note. No range: output unchanged (D-155).
- `solder_mask: {thickness, eps_r, source}` in constraints.yaml fills or replaces the stackup's mask values for
  the solved outer-layer speeds; the t1.skew note names the source; `constraints init` hints at it (D-154).
- zynq7035-som re-triaged with solved outer-layer speeds: 10 true, 27 undecided until the made board's mask
  thickness is known; the solver gives the designer's five tuning-profile speeds within 0.1 % (D-152).
- Outer-layer delay in the tier-1 delay checks comes from a 2D solve with solder mask, pairs in odd mode at
  the gap measured along the route, when the stackup gives the mask's thickness and eps_r; else the closed
  form as before. The note of t1.skew names the source per layer. zynq7035-som: 14 -> 37 findings, because
  the CK pair is 3 to 4 % faster than the closed form (D-150, D-151).
- Changed: KiCad's DRC (kicad.drc, kicad-cli) is a tier-2 check; `--tier 1` no longer runs it. Run `--tier 2`
  for DRC findings (D-148).
- Routed length: neighbouring legs of a tight tuning pattern that overlap in copper are no longer a shortcut;
  t1.skew values move by up to 1.4 ps on the public boards, more on tightly tuned nets (D-147).
- `topology: {<pack>: dimm}`: cited limits for an FPGA routed to a DIMM socket (ddr4: UG583 Tables 43/44; ddr3:
  lag reported, no limit); written by init, shown by `--compare`; data-center-dram-tester uses it (D-146).
- Pairs named `_T`/`_C` (DDR4 CK_T/CK_C, DQS0_T/DQS0_C) get pair skew, clock lag, relative skew, T3 pair
  sections and the same-pair exemption of spacing/crosstalk, as `_P`/`_N` pairs do (D-145).
- Per-device rows (one per DRAM: groups, worst address/command skew, CK-DQS lag vs window, findings) in
  summary.txt, report.html and findings.json; findings.json format: new top-level key `devices`, older
  files read without it (D-143).
- ddr4 pack: DQS pairs judged against CK, -149 to +1796 ps (UG583 Table 26, t1.clock_lag); 16 findings on
  data-center-dram-tester triaged true (D-142).
- `constraints init` on Zynq boards with several buses and net-tie trunks: pack zynq-ps-ddr3 (UG933) for
  the PS bus, ddr3 for PL, per-DRAM groups on the chain nets; zynq7035-som constraints from init (D-141).
- KiCad 10 pad `die_delay` read and used as package delay in t1.skew; zynq7035-som screened per DRAM
  (22 groups, PL UG586 / PS UG933), 14 findings triaged (D-140).
- Delay through net ties: KiCad `net_tie_pad_groups` read; a net split by net-tie footprints is measured
  from the driver through the ties to the receiver, and the finding names the ties (D-139).
- boards/zynq7035-som: public DDR3L fly-by board (XC7Z035 + 4 DRAMs, CERN-OHL-W-2.0) fetched by
  `scripts/fetch_boards.sh`; search record in docs/triage/zynq7035-som.md (D-138).
- t1.clock_lag: `clock` minus member delay per group at the same DRAM; ddr3 pack DQS pairs judged against CK at
  0 to 1600 ps (UG586 p. 178), ecp5-ddr3 reported only; flags the flyby-fixture's seeded DQS3 at U5 (D-135).
- `constraints init` on a fly-by bus: `<name>_D<n>` address/command and CK groups per DRAM and lane endpoints
  to each lane's DRAM; flyby-fixture constraints from init flag only the seeded U4 stub (D-134).
- boards/flyby-fixture: synthetic DDR3 fly-by board (FPGA + 4 DRAMs, seeded long stub and DQS outlier) from
  `scripts/make_flyby_fixture.py`, for per-device checks (D-133).
- t1.skew note: branch delay per rank (`G_R1` minus `G`) on nets both groups measure; reported, not judged
  ("not checked" line); butterstick: U12 branch +82 to +123 ps over U11 (D-131).
- `constraints init` finds a second rank (shared lane nets, own CS/CKE/ODT/CK) and writes per-rank groups
  (`*_R1`) and endpoints; on butterstick `init --compare` no longer lists the rank-1 ADDR_CMD nets (D-130).
- butterstick: rank 1 (U12) measured with groups ADDR_CMD_R1 and CK_pairs_R1 (endpoints `*_R1`: U4 to U12,
  pack limits 9.10/9.11); 22 new findings, all triaged true (D-129).
- `constraints init` on Lattice ECP5 boards now adds the `ecp5` pack and an `fpga:` entry; butterstick names
  U4 as ecp5 (t2.fpga_pins skips: no LPF upstream; findings unchanged) (D-127).
- `fpga[].pinout` (+ `pinout_package`): bank per ball from a device pinout CSV, so t2.fpga_pins checks
  ECP5 bank VCCIO; the note names the package column used or why banks were not checked (D-126).
- t2.fpga_pins reads Lattice LPF pin files (`fpga[].lpf`, beside `xdc`): LOCATE COMP, IOBUF PORT/GROUP,
  DEFINE PORT GROUP, FREQUENCY PORT; unknown statements are listed in the note (D-125).
- Rule pack `ecp5`: Lattice ECP5 bank VCCIO per IO_TYPE (FPGA-TN-02032 rev 1.4, Tables 3.1 and 5.1),
  VCCIO and PCLK pin patterns; bank of a pin needs the device pinout (D-124).
- boards/butterstick/constraints.yaml uses the ecp5-ddr3 pack; it keeps only rank-0 ADDR_CMD and
  DDR3_T2; T2 findings unchanged (D-122).
- `constraints init` recognises Lattice ECP5 footprints and writes the ecp5-ddr3 pack instead of the
  Xilinx-valued ddr3 pack (D-121); `--pack` still forces a memory pack.
- Rule pack `ecp5-ddr3`: Lattice ECP5 DDR3/DDR3L lane, DQS, address/command and pair limits from
  FPGA-TN-02038 rev 2.1; pack derive members may name lanes (`lane_names`, x16 LDQS/UDQS; D-120).
- `skewgate doctor [--constraints FILE] [--out DIR]`: Python, kicad-cli (version), openEMS, T3 cache size
  and the constraints file, one line each with what a missing item leaves out; exit 1 if any is missing (D-118).
- `skewgate constraints init BOARD --compare FILE`: lists how a constraints file differs from the
  board's skeleton (groups, nets, references, layers, endpoints; not limits); exit 1 on a difference (D-117).
- Rule packs match nets on KiCad sub-sheets (`/<sheet>/DQ0`): the sheet path is part of the prefix;
  `constraints init` now finds the ddr3 pack on boards/butterstick and names nets no pattern fits (D-116).
- docs/quickstart.md: from a board file to a first report in five commands; a test runs every command.
- `skewgate explain [RULE]`: methods, constraint fields read and skip reasons per rule id (D-114).
- `skewgate constraints init <board>` writes a constraints.yaml skeleton (packs, prefix, endpoints,
  plane layers, T2 group; guesses `verified: false`) and lists what to check (D-113).
- Every finding names how its value was measured (`method`, a fixed vocabulary in docs/rules.md;
  shown in summary.txt and as a column and legend in report.html; D-111).
- Reports list what was not checked (`not_checked` in findings.json, last block of summary.txt,
  "Not checked" in report.html): skipped checks, tiers not run, T3 sections over the budget, groups
  without a limit for a check that ran, group patterns that match no net (D-110).

## 0.3.0 — 2026-12-18

Phases 17-19: review in CI, speed II and repeatability (not published to a package index, D-093).

- `skewgate watch --tier 3` reuses unchanged T3 sections like `check` (`--no-cache`); cache files
  not used for 30 days are deleted at the next T3 run (D-107).
- openEMS values repeat run to run: the run goes to energy 1e-6 and the probes are cut where the
  signal has settled, not where openEMS stopped (artix DDR3 line 80.98 ohm, was 80.86-81.10; D-106).
- `python -m skewgate.ci --base-ref REF` and the Action input `compare-base`: diff against the pull
  request base in the job summary and report.html (D-102).
- t2.via_stub builds the board's net items once instead of once per net: DDR4 tester 21 s -> 0.2 s,
  same findings on all four boards.
- t2.return_via and the T3 via-stub selection build net items once per board too: DDR4 tester T3
  field solve 23.5 s -> 3.0 s.
- `skewgate check --tier 3` reuses unchanged T3 section results from `<out>/cache/t3`; `--no-cache`
  turns it off (D-104).
- `skewgate watch` prints only the findings that are new, gone or changed since the previous run;
  `--full` keeps printing the whole summary.

## 0.2.0 — 2026-12-18

Phases 14-16: coverage, workflow and review speed (not published to a package index, D-093).
Review loop: docs/review.md.

- T3 solves single-ended impedance on inner layers with the own 2D solver (D-084).
- Crosstalk (T2 screen and T3 solve) is summed over the victim's two largest same-layer and
  largest adjacent-layer aggressors (D-085).
- `skewgate check --baseline triage.yaml` and the Action input `baseline` compare a run with a
  triage file (D-086).
- Gate results count only while fresh for the current code (D-087).
- New T2 check `t2.return_via`: a return via of a shared reference net within `max_return_via`
  where a group net changes its reference plane layer (D-089); HDI fixture seeded fault 4.
- `skewgate triage init/update` starts and updates a triage file from a run's findings.json (D-090).
- T3 solves own-solver sections in parallel processes; `t3.workers` also runs openEMS in parallel (D-091).
- A `package_delays` file that is absent leaves the package delay out with a note instead of failing
  t1.skew (D-096).
- kicad-cli DRC runs in a background thread from before the board is read; `t1_wall` in
  evals/runtimes.json (D-097).
- `skewgate diff old.json new.json [--out diff.md]` lists new, gone and changed findings (D-098).
- HTML report: verdict and change columns with `--baseline` / `--previous`; Action input `previous`;
  unquoted YAML true/false verdicts accepted (D-099).

## 0.1.0 — 2026-12-11

First versioned release (not published to a package index).

- Phase 0, foundation: package skeleton, own KiCad board reader, findings model and report
  (summary.txt, findings.json), fixture boards (D-001..D-019).
- Phase 1, T1 fast checks: KiCad DRC through `kicad-cli`, open nets, length/delay windows,
  skew groups, pair skew, parallel spacing (D-020..D-025).
- Phase 2, constraint compiler: constraints.yaml schema with a source on every limit,
  KiCad .kicad_dru output, net classes and tuning, rule packs ddr3/ddr4/artix7 (D-026..D-029).
- Phase 3, T2 checks: layer roles and reference planes, via stubs, crosstalk screen,
  decoupling count, FPGA pins/banks/clocks from an XDC (D-030..D-034).
- Phase 4, reference board: artix-dc-scm run and triaged, seeded faults (D-035..D-041).
- Phase 5, T3 + DDR4: openEMS wrapper (subprocess), section selection, DDR4 pack and board
  (D-042..D-046).
- Phase 6, ECAD interop: IPC-2581 reader equal to the KiCad reader on the committed boards,
  Altium rule import, export and watch docs (D-047..D-049).
- Phase 7, product: HTML report, GitHub Action, user docs, wheel with rule packs inside,
  licensing (AGPL-3.0-only + commercial) (D-050..D-052).
- Phase 8, field validation: pack values checked against the vendor PDFs, own 2D coupled-line
  solver for crosstalk, KiCad 6 boards, ButterStick as third board (D-053..D-063).
- Phase 9, accuracy: crosstalk screen calibrated from the 2D solve, segment and breakout
  impedance targets, broadside coupling between planes (D-064..D-068).
- Phase 10, coverage: differential impedance solve (Zdiff = 2 Zodd), outer-layer broadside,
  synthetic HDI fixture board with blind/buried/micro vias (D-069..D-072).
- Phase 11, solver reach: T3 budget shared per section kind, via-stub quarter-wave
  resonance, fixtures that kicad-cli loads (D-073..D-076).
- Phase 12, hardening: via kind from its span in the KiCad reader, crosstalk screen table per
  w/H and S/H cell, run-time record per board (D-077..D-080).
- Phase 13, release readiness: docs/t3.md, version 0.1.0, this changelog, wheel install test
  that runs all three tiers on the HDI fixture outside the repo.
