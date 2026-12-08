# Hardware reference and review rules

Inspect current CAD, `PIN_MAP.csv` and firmware configuration before relying on implementation details in this document. These sources define the actual pin assignments; the guidance below explains their intended use and constraints.

## Connections

Use `PIN_MAP.csv`, the schematic and `firmware/board_config.py` for the actual GPIO and default shunt assignments. Verify these agree before powering the board. `PIN_MAP.csv` is generated from the CAD by `firmware/export_pinmap.py`.

- JP1 is a 2x8 header: odd pins are the MCU side, even pins the peripheral side. Rows top to bottom: SCK (GPIO10), MOSI (GPIO6), MISO (GPIO7), RAD_CS (GPIO5), RAD_RST (GPIO4), EXP_CS (GPIO2), LED_CTL (GPIO21), IN1 (GPIO20). Power off before remapping: remove the row's shunt, run a short wire from a free compatible GPIO on J3/J14 to the row's peripheral pin, and update the firmware. Do not tie active outputs together.
- JP6 connects GPIO0 to exactly one source with one shunt from its centre pin: radio IRQ/BUSY (DIO0), expander INTA, or IN2. Leave it open when GPIO0 is used for something else, and poll the radio. Radio DIO1 is on J18 for manual remapping.
- IO1 (GPIO3) and IO2 (GPIO1) reach J16 (JST-XH: GND, IO1, IO2, MCU3V3) through 1 kOhm series resistors, with fitted 47 kOhm pull-downs on the MCU side. They have no jumper path to any peripheral output. They are 3.3 V logic for short harnesses; external drivers must be default-OFF and specified by guaranteed thresholds through 1 kOhm.
- IN1 (J15) and IN2 (J17) are dry-contact inputs to board ground: 4.7 kOhm pull-up to MCU3V3, 1 kOhm series, 100 nF filter. Open contact reads high. Confirm the values against the contact's minimum switching load and the low-level margin.
- GPIO2, GPIO8 and GPIO9 are strapping pins: R12 keeps GPIO2 high; GPIO8 drives the module LED and GPIO9 is BOOT. GPIO20/21 are UART0; GPIO21 carries boot-ROM output, so never connect a peripheral output to it. Check ADC and deep-sleep wake constraints (GPIO0-5) and actual firmware support. A damaged MCU should be replaced in permanent pump service.

## Power and optional population

- F1 and D2 protect external input from overcurrent/reverse polarity, not sustained overvoltage. Select ratings after load/voltage-drop review. C5 optional bulk input capacitance. JP2 joins protected external input to MCU5V; open when USB and external supply both connected. Verify actual module USB topology; avoid simultaneous sources until safe.
- JP3 selects MCU3V3 (1–2) or EXT3V3 (2–3), never both. J9 optional regulator interface: input, GND, output; verify actual pinout, required caps, dropout and thermal performance. U3 is powered from SYS3V3 whenever it is fitted, so it is either absent or powered; JP3 must always select a source because a missing shunt leaves the radio and expander unpowered while the MCU runs. Measure expander current by comparing board current with U3 in and out of its socket. Power off before changing jumpers.
- JP5 1–2 always-on LED, 2–3 programmable via the LED_CTL row; D1/R1 mandatory. C3's own LED may remain on. No dedicated peripheral power cutoff currently implemented.
- Verify transient current capacity, rail voltage/ripple during TX, power sequencing, decoupling near each IC, fuse coordination, external cable protection and partial-power backfeed. Use external protected lithium charger/power path/converter; never apply raw cell to 3.3 V.
- Relay coils, motor current and mains are external. Use compatible driver, flyback suppression and fail-OFF bias.

## Footprints and RF release blockers

U1 is assumed two 1x8 headers at 2.54 mm pitch, 15.24 mm row spacing. Supported U1 power inputs are its USB connector or the 5 V pin; injecting 3.3 V directly into the module 3V3 pin is outside the supported profiles. Super Mini variants differ in whether the 5 V pin is on the USB side of the module diode; verify the variant. Verify actual module orientation, all labels, USB access and antenna. J2 is a 2x8 2.54 mm adapter/cable interface, NOT a verified direct RA-02B socket. Bare RA-02 datasheet specifies castellated 2 mm pitch; measure actual breakout and confirm pinout before designing socket. U3 narrow DIP-28 MCP23S17-E/SP in a socket (C3 at pins 9/10); verify pinout and socket. Standard KiCad footprints, copied into the project library, are used for the parts in the reworked areas; check their pads, drills and courtyards against the purchased parts. J8 remains a 2-pin header until the keyed power connector is placed with the U1/left-side rework. Verify all actual lead sizes, body clearances, mounting screws and 1:1 print. Attach correct antenna before TX. Review both antenna keepouts, RF return paths, noisy peripherals and legal regional transmit settings before operation.

## Layout and review

Reference: two layers, 101.6 × 76.2 mm; 0.25 mm signal, 0.50 mm power tracks, 0.20 mm checked clearance; 0.9/0.45 mm vias, nominal 1.6-1.7 mm THT pads, four 3.2 mm NPTH mounting holes and 60 isolated proto pads. These are not universal design requirements. Prefer wider power traces, comfortable pad/connector clearances and thermals where feasible. Verify actual load and fabrication tolerances.

Current ground zones: 0.25 mm clearance, 0.20 mm min width, 0.25 mm thermal gap, 0.30 mm spokes, islands removed. Local F.Cu no-zone-attachment rules on U3.10, J2.16 and J4.2 rely on explicit routed ground tracks (B.Cu for U3.10 and J2.16, F.Cu for J4.2) plus B.Cu pour; without the rule the F.Cu fill starves J2.16. Reverify after routing changes; do not simply suppress starved thermals. Local mounting hole footprint matches existing geometry. Review ignored DRC checks. U1 and U3 symbols use electrical pin types, and PWR_FLAG symbols mark nets supplied through connectors or links; connectors, jumpers and passives are passive by nature, so ERC cannot see conflicts made through jumper links, and clean ERC does not verify component ratings. Keep silkscreen editable and avoid overlapping text/graphics.
