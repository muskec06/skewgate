# Writing constraints.yaml

Constraints are data: every limit carries its source (document, revision, section), and
`verified: false` marks a value not yet checked against that document (reports count them).
Units: lengths `mm`/`mil`, delays `ps`/`ns`, impedance `ohm`, ratios `%`/`pct`, factors `x`.
Check a file with `uv run skewgate constraints validate constraints.yaml`.

Each block below is a complete file (they are validated by tests/test_docs.py).

## Rule packs, prefixes and endpoints

Packs in rules/*.yaml derive groups from net names (ddr3, ddr4, artix7). `prefixes` keeps
other buses out; `endpoints` measures delay pad to pad between two parts ("a|b" accepted in
`relative_to` of packs).

```yaml
version: 1
includes: [ddr3, artix7]
prefixes: {ddr3: DDR3_}
endpoints: {"*": [U14, U7]}
```

## layers

Plane layers and the nets allowed on them (t2.layer_role, t2.reference_plane).

```yaml
version: 1
layers:
  - {name: In1.Cu, role: plane, nets: [GND], source: {document: stackup drawing, revision: A, section: "1"}}
```

## impedance

```yaml
version: 1
impedance:
  - name: single-ended
    layers: [F.Cu, B.Cu]
    target: 40 ohm
    tolerance: 10 %
    source: {document: stackup note, revision: A, section: "2"}
  - name: breakout
    layers: ["*.Cu"]
    breakout: 1 mm   # traces whose middle lies within 1 mm of an `endpoints` device pad
    nets: ["DQ*"]    # optional net globs
    target: 50 ohm
    tolerance: 10 %
    source: {document: stackup note, revision: A, section: "3"}
```

The most specific target applies to a trace: `breakout` counts 2, `nets` 1, then file order.

## net_classes

Width, clearance, via and pair geometry; emitted to KiCad (.kicad_dru, .kicad_pro) and Altium (.RUL).

```yaml
version: 1
net_classes:
  - name: DDR
    nets: ["DDR_*"]
    track_width: 0.1 mm
    clearance: 0.1 mm
    diff_pair_gap: 0.15 mm
    source: {document: layout guide, revision: "1.0", section: "3.1"}
```

## groups

Delay groups: skew within the group or against `relative_to`, delay windows, P/N pair skew,
via stubs, reference planes, return vias at reference-plane changes and the crosstalk screen.

```yaml
version: 1
groups:
  - name: DQ_lane0
    nets: ["DDR_DQ[0-7]", DDR_DM0]
    relative_to: DDR_DQS0
    max_skew: 5 ps
    max_stub: 1 mm
    reference: [GND]
    max_return_via: 1 mm   # needs reference; GND via within 1 mm where the reference layer changes
    source: {document: layout guide, revision: "1.0", section: "4.2"}
  - name: CK
    nets: ["DDR_CK_*"]
    pairs: true
    max_pair_skew: 1 ps
    rise_time: 100 ps
    max_crosstalk: 5 %
    verified: false
    source: {document: layout guide, revision: "1.0", section: "4.3"}
```

## spacing

```yaml
version: 1
spacing:
  - name: dq-gap
    nets: ["DDR_DQ*"]
    gap_factor: 2 x
    min_run: 2 mm
    source: {document: layout guide, revision: "1.0", section: "5"}
```

## decoupling

```yaml
version: 1
decoupling:
  - name: FPGA_VCCINT
    device: "U1"
    nets: [VCCINT]
    value: 100nF
    min_count: 4
    max_distance: 5 mm
    source: {document: power design guide, revision: "2", section: "6"}
```

## io_standards and fpga

`io_standards` usually comes from a pack (artix7). `fpga` names the FPGA, its XDC
(t2.fpga_pins) and its package delays: a Vivado `write_csv` file or, when the board stores
pad die lengths, `die_length_ps_per_mm`.

```yaml
version: 1
includes: [artix7]
fpga:
  - name: FPGA
    refdes: U1
    family: artix7
    xdc: top.xdc
    die_length_ps_per_mm: 6.5
    verified: false
    source: {document: package note, revision: "1", section: "assumed substrate"}
```

## t3

Budget of the field-solver tier.

```yaml
version: 1
t3: {max_sections: 5, max_minutes: 60, f_max_ghz: 5}   # optional workers: N (D-091)
```
