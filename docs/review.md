# Reviewing a board change with skewgate

skewgate is screening, not sign-off: every finding names what was measured, the limit and the
source of the limit. This page walks the review loop on the committed HDI fixture
(boards/hdi-fixture, `kicad-cli` installed). Outputs are excerpts from skewgate 0.31.0;
tests/test_review_page.py runs the commands and compares.

## 1. Run the checks

```bash
# exit 1: error findings
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 \
  --constraints boards/hdi-fixture/constraints.yaml --out out/a
```

```
findings: 4 error, 2 warning, 0 info
KiCad's own DRC: 5 error, 8 warning, 0 info
  error t1.skew DQ3 at (0, 2.4, F.Cu): measured 20.098 ps, limit 10 ps (routed-delay) [skewgate HDI fixture targets 1, ...]
```

KiCad lists at most 499 or 199 violations of a kind; a count that reaches that reads "499 or more" (D-248).

Exit code 1 means error findings, 2 that a check could not run. `--tier 1` is the fast loop
of own checks; tier 2 adds KiCad's DRC (kicad-cli, D-148); `--tier 3` adds the field solves. A rerun
with the same `--out` takes unchanged sections from `out/a/cache/t3` ("N from cache" in the
field-solve line, D-104); `--no-cache` solves them all again.

The block "per cause" puts findings of one rule and group in one line, with what would bring them within the limit
(D-201); the 82 own findings of artix-dc-scm are nine lines. Here:

```
  error t2.via_stub LANE0: 2 findings, measured 0.675 mm
  error t1.skew LANE0: 1 finding, to shorten by 1.47 mm
```

report.html has the same list above the findings; in findings.json each finding holds `group` and `change` (`action`, `mm`).
The numbers are for a person to judge: skewgate does not look at the room on the board and changes nothing.

With `endpoints` in the constraints, summary.txt, report.html and findings.json (`devices`) also
hold one row per receiving device (DRAM): its groups, the worst address/command skew against its
limit, the CK minus DQS lag against its window (or "no limit") and its t1.skew findings. The rows
come from what t1.skew measured; they add no check (D-143). Example (flyby-fixture):

```
  U5 from U1: 4 groups, addr/cmd 11.3 of 25 ps (ADDR_CMD_D3), lag -32.0 ps, window 0 to 1600 ps, 2 findings
```

### Warnings from the mask tolerance

When constraints.yaml gives the solder mask as a range (docs/constraints.md, `solder_mask`), a delay finding that
does not hold at every end of the range is a warning, and its message ends with the values over the range.
Example (zynq7035-som with a trial range of 0.0127 to 0.0254 mm, not a fab value):

```
PS_DDR_A0_TAP0: +12.8 ps against PS_DDR_CLK_TAP0, limit +/-10 ps; within the limit for part of the mask tolerance (2.5 to 12.8 ps)
```

Read it as "undecided", not as "minor": with one mask the net is over the limit, with the other it is not.
Ask the fab for the measured mask thickness, or shorten the net until the whole range is inside. Warnings do
not set exit code 1, so look at the warning count as well as the exit code. Nets that go over the limit only
at an end of the range are named in the t1.skew note and are not findings.

## 2. Start a triage file

```bash
# exit 0
uv run skewgate triage init out/a/findings.json --out out/triage.yaml
```

```
out/triage.yaml: 6 finding(s) as undecided rows
```

Set each `verdict` to `true` (real finding by the rule), `false` (false alarm) or keep
`undecided`, and write the measured value, the limit and what was looked at in `reason`.
KiCad DRC findings (kicad.*) are not triaged (D-086). docs/triage/hdi-fixture.yaml is a filled
example.

## 3. Check against the triage

```bash
# exit 0: every finding has a verdict
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 \
  --constraints boards/hdi-fixture/constraints.yaml --out out/b --baseline docs/triage/hdi-fixture.yaml
```

```
baseline: true 6
baseline: OK
```

Exit code 1 on a finding triaged `false`, an untriaged (new) finding or a `true` row the run no
longer reports. After a board change, `skewgate triage update out/b/findings.json triage.yaml`
appends new findings as `undecided` and keeps every verdict (D-090).

A `true` row that goes missing is a missed fault until someone says why it is gone (D-194):

```bash
# exit 0: rows of this rule that the run no longer reports move to the list `retired`; none here
uv run skewgate triage retire out/b/findings.json out/triage.yaml --rule t1.skew --reason "limit is 20 ps now"
```

```
out/triage.yaml: 0 row(s) retired
```

When a finding only got a new name, `triage update` prints "perhaps renamed" with both names, and
`skewgate triage rename triage.yaml t2.impedance "<old subject>" "<new subject>"` applies it with the old verdict.

Retired rows are not compared. If the finding comes back it is untriaged, and `triage update` puts the row back as
`undecided` with its earlier verdict and both reasons. docs/triage/data-center-dram-tester.yaml holds 40 such rows.

## 4. See what a change did

Keep the findings.json of the run before the change and compare:

```bash
# exit 0
uv run skewgate diff out/a/findings.json out/b/findings.json --out out/diff.md
```

```
hdi-fixture.kicad_pcb -> hdi-fixture.kicad_pcb: 0 new, 0 gone, 0 changed, 19 same
```

With DQ0 made 10 mm longer (phase-16 gate, evals/phase16_gate.json) the markdown reads:

```
1 new, 0 gone, 0 changed, 19 same

| Change | Rule | Subject | Layer | Before | After |
| --- | --- | --- | --- | --- | --- |
| new | t1.skew | DQ0 | F.Cu | | 68.516 ps (limit 10 ps), error |
```

A finding is "changed" when its severity changed or its measured value moved more than 1 %
(D-098). The exit code is always 0; failing is the baseline's job.

A net that is drawn on another sheet of the schematic gets another name, `/FPGA/DQ0` for `/SDRAM/DQ0`. When nothing else in the
subject changed and only one finding fits, `diff`, `--baseline` and `triage update` take it for the same finding (D-311).

While editing, `uv run skewgate watch <board> --tier 1 --constraints <c.yaml>` prints the same
new/gone/changed lines after every save (full summary on the first run, `--full` for every run).

## 5. One page for the reviewer

```bash
# exit 0
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 \
  --constraints boards/hdi-fixture/constraints.yaml --out out/b \
  --html out/report.html --baseline docs/triage/hdi-fixture.yaml --previous out/a/findings.json
```

report.html is one self-contained file. Its pictures, one per layer, mark where the findings lie; a mark links to its row. Each finding row gets a verdict (true, false, undecided,
untriaged; `-` for kicad.*) and a change mark (new, changed); the header lists the baseline
result, missed rows, the diff counts and the gone findings (D-099):

```
baseline: true 6; OK
against hdi-fixture.kicad_pcb (earlier run): 0 new, 0 gone, 0 changed, 19 same
```

The "Not checked" section (and the last block of summary.txt, at most 8 lines there) lists what
the run did not look at: skipped or failed checks with their reason, tiers not run, T3 sections
left out by the budget, groups without a limit for a check that ran, and group net patterns that
match no net. A short findings list next to a long "not checked" list is not a clean board (D-110).
What the file lacks for a main check stands right under the counts as `MISSING:` with the way to add it: a stackup, filled zones (D-310), package delays (D-312), the data rate of the memory (D-315).

In CI the Action takes the same files as `baseline:` and `previous:` (docs/workflows.md).
