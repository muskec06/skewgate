# 04 — Decoupling count

**Goal:** Count decoupling capacitors per power pin group and their distance to the pins.

**To do**
- Constraints: power nets per device (refdes + pin pattern or net), required capacitor count by value class, max distance (mm) from pin to capacitor pad, source per rule.
- Capacitor detection from footprints whose refdes starts with C and whose two pads sit on the power net and a ground net; value from the footprint's Value property (extend the board reader to keep `value`).
- Check `t2.decoupling`: missing count per device/net and capacitors placed beyond the distance limit.
- New fixture `decoupling` with one device short of capacitors and one capacitor too far.

**Done when:** tests green; check clean; pushed.

**Out of scope:** PDN impedance analysis, capacitor ESR/ESL models.
