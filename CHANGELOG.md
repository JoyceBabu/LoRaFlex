# Changelog

This file records significant release-level changes to LoRaFlex. Git retains the detailed development history.

## Unreleased

### Hardware revision 0.5 (new board; Rev 0.4 harnesses, jumper settings and enclosures do not apply)

- New 110 x 80 mm layout from the approved redesign proposal: all cable connectors side-entry on the bottom edge (J8 5 V, J20 J_FIELD_OUT, J25 J_FIELD_IN, J21 J_IO, J22 J_I2C), LoRa carrier at the top edge, Super Mini rotated with its USB-C flush with the left edge, power LED D1 right-angle at the left edge.
- Pump field interface: logic-level START (GPIO3), PERMIT (GPIO1) and WARN (GPIO2, active low) outputs and dry-contact IN1, IN2 and WFB (GPIO8) inputs with an unused position between signals; the interface box needs an opto-isolated relay module with high-level-trigger START and PERMIT channels. J15, J16 and J17 are gone.
- Field interface split into J20 (JST-XH 8 side-entry, outputs: 1 START, 3 PERMIT, 5 WARN, 7 GND) and J25 (JST-XH 7 side-entry, inputs: 1 IN1, 3 IN2, 5 WFB, 7 GND) in place of one 13-pin J20, because 13-pin XH parts are hard to obtain; Rev 0.5 field harnesses change (two plugs, XHP-8 and XHP-7).
- 100 nF capacitors (C1, C3, C6, C7, C8) now 5.0 mm lead pitch, matching the locally available parts.
- EXP_CS moved from GPIO2 to GPIO9; 470 Ohm series resistors on the bus lines after JP1; START/PERMIT pull-downs 10 kOhm; GPIO8 strap pull-up added.
- JP6 gains a fourth position (VBAT sense divider on J23). Handheld buttons and LEDs on J21; optional display on J22; optional receiver lid status LED on a soldered lead (J24, GPIO9).
- F1 is a soldered Bourns MF-R090 PTC (0.9 A hold); C4 removed (J9 takes a regulator module with its own capacitors); prototype grid J12 removed.
- Schematic, placement, BOM and silkscreen legends are generated from `cad/design.py`; the board is routed with Freerouting.

## v0.4

Initial development; no manufacturing release recorded.

### Firmware

- Adaptive transmit-power policy with a reference controller: start at 2 dBm, reach the legal e.r.p. cap within 30 s while the peer does not answer, step back down when margin allows, STOP always at the cap.
- Antenna gain set for the BAT Wireless BW433JWX108-7KJ whip (−5.18 dBd): the legal transmit cap rises from 10 to 15 dBm conducted, within 10 mW e.r.p. Units with a different antenna need their own gain before use.
- Radio code for MicroPython: polled SX1278 driver with per-frame power, protocol 1.0 link (encrypted, authenticated, versioned; units of different major versions refuse to interoperate; requests and replies carry RSSI, SNR and unanswered counts), and a one-hour 10 % duty-cycle budget. Not compatible with the earlier bench firmware; existing pairings are reused.
- Breadboard pump/switch bench firmware ported to the radio code with adaptive transmit power; firmware run limit 29 minutes.

### Hardware revision 0.4 (pin map and connectors changed; earlier jumper settings and harnesses do not apply)

- JP1 reduced to eight rows on a 2x8 header (odd pins MCU side): EXP_CS moved from GPIO1 to GPIO2, the override input renamed IN1.
- New GPIO0 selector JP6: one shunt connects GPIO0 to radio IRQ/BUSY, expander INTA or IN2. Radio DIO1 moved to J18.
- New dedicated IO1 (GPIO3) and IO2 (GPIO1) on J16 (JST-XH 4-pin) with 1 kOhm series resistors and fitted 47 kOhm pull-downs; no jumper path to any peripheral output.
- New conditioned dry-contact inputs IN1 (J15, now JST-XH 2-pin, 4.7 kOhm pull-up) and IN2 (J17, JST-XH 3-pin).
- GPIO2 strap pull-up R12 added. JP4 removed: the expander is powered from SYS3V3 whenever fitted. TP1 pin 6 is now GND.
- Standard KiCad footprints for the reworked parts (7.62 mm resistor pitch, DIP-28 socket, 3 mm LED); expander bypass C3 moved to U3.
- New editable silkscreen for hardware revision 0.4: designators, pin and jumper labels, connector legend and the low-voltage/external-interlock warning. The old stroked silkscreen was removed.
- D1 and D2 orientation corrected: pad 1 (band, flat side, square pad) is the cathode. Fit them by the silkscreen marks.
- J2 is now a direct socket for a 7SEMI-style Ra-02 breakout (two 1x8 female headers 25.4 mm apart), at the top centre; the 2x8 cable interface is gone. C1/C2, J6, R2 and R3 moved beside and below it.
- J8 is now a JST-VH 2-pin input at the left edge; the U1 socket footprint uses measured module dimensions.
- Antenna keepout under the U1 antenna end and 3.5 mm screw keepouts added; every footprint has a courtyard and the missing-courtyard check is enabled.
