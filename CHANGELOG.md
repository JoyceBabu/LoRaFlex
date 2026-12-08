# Changelog

This file records significant release-level changes to LoRaFlex. Git retains the detailed development history.

## Unreleased

Initial development; no manufacturing release recorded.

### Hardware (pin map and connectors changed; earlier jumper settings and harnesses do not apply)

- JP1 reduced to eight rows on a 2x8 header (odd pins MCU side): EXP_CS moved from GPIO1 to GPIO2, the override input renamed IN1.
- New GPIO0 selector JP6: one shunt connects GPIO0 to radio IRQ/BUSY, expander INTA or IN2. Radio DIO1 moved to J18.
- New dedicated IO1 (GPIO3) and IO2 (GPIO1) on J16 (JST-XH 4-pin) with 1 kOhm series resistors and fitted 47 kOhm pull-downs; no jumper path to any peripheral output.
- New conditioned dry-contact inputs IN1 (J15, now JST-XH 2-pin, 4.7 kOhm pull-up) and IN2 (J17, JST-XH 3-pin).
- GPIO2 strap pull-up R12 added. JP4 removed: the expander is powered from SYS3V3 whenever fitted. TP1 pin 6 is now GND.
- Standard KiCad footprints for the reworked parts (7.62 mm resistor pitch, DIP-28 socket, 3 mm LED); expander bypass C3 moved to U3.
- Stale stroked silkscreen removed pending the editable silkscreen pass.
