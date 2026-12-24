# Triage — polarfire-som (LPDDR4, phase 53)

Board: https://github.com/antmicro/polarfire-som at 1c787f6b (Apache-2.0; fetched by scripts/fetch_boards.sh, not committed;
boards/README.md). MPFS250T U1, one x32 LPDDR4 U12 (two channels, one set of commands), 14 copper layers. Limits: Microchip's own
(rules/polarfire-lpddr4.yaml). This is screening of the checks on a real board, not a judgement of the board.

| Run | Own findings | Cause |
| --- | --- | --- |
| phase 52, AMD's limits | 34 t1.open_net, 16 t1.skew, 1 t1.pair_skew, 7 t2.impedance | limits of another maker, die lengths not counted |
| 53/02, Microchip's limits | 34 t1.open_net | false: see below |
| **53/03** | none | |

## The 34 open nets were false

KiCad's DRC finds every pad of these nets connected. The board sets vias on the ends of long narrow pads: U13.16 is 0.825 x 0.28 mm with
a 0.35 mm via centred 0.0005 mm outside it. skewgate joined a via beside a pad only through the pad's inscribed circle (D-058), as it
did not know how the pad is turned. The model has the pad's angle now, and the ring has to reach 0.01 mm into the pad's copper (D-241).
On the boards here nothing else changed; C111.1 of zynq7035-som, where the ring reaches 0.003 mm, is still reported.

## Why nothing else is reported

- Skew: copper summed from the file text by a separate script without skewgate code agrees within 0.0001 mm on all 56 memory nets. Copper
  plus die length of each data net equals that of its strobe to 0.1 ps in all four bytes, with the same number of vias. Address and
  command are within 0.8 ps of CK; the limit is 50 ps.
- CK arrives 39.9 to 68.2 ps after the strobes; the window is -100 to 100 ps.
- Impedance: 9 cross-sections solved, none outside the band. The band is wide (36 to 55 ohm, 72 to 110 ohm), because the guide leaves the
  choice between 40/80 and 50/100 ohm to the designer.
- Not judged: crosstalk, via stubs, return vias, decoupling (no cited limits), bank voltages (no PolarFire pack).

## KiCad's DRC

One missing connection, on LPDDR4.DQ7: two arcs of 0.09 mm width whose ends are 0.000001 mm apart on In2.Cu. The copper overlaps, so
skewgate counts it as connected.
