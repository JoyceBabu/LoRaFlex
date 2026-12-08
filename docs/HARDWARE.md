# Hardware reference and review rules

Inspect current CAD, `PIN_MAP.csv` and firmware configuration before relying on implementation details in this document. These sources define the actual pin assignments; the guidance below explains their intended use and constraints.

## Connections

Use `PIN_MAP.csv`, the schematic and `firmware/board_config.py` for the actual GPIO and default shunt assignments. Verify these agree before powering the board. In the pump profile, disconnect radio interrupts and expander interrupts when polling is used; reserve the relay GPIO for the external driver. Enable expander CS only when the expander is powered.

JP1 is column-major: MCU pins 1–11, peripheral pins 12–22. Rows 7 and 9 share GPIO0; never close both. Power off before remapping, remove default shunt, connect short wire to free compatible GPIO, update firmware. Do not tie active outputs together. Damaged MCU should be replaced in permanent pump service. GPIO2/8/9 are strapping pins; check board LED/BOOT functions, UART0 use on 20/21, ADC/wake constraints and actual firmware interface support. Polling radio is required if DIO0 reclaimed.

## Power and optional population

- F1 and D2 protect external input from overcurrent/reverse polarity, not sustained overvoltage. Select ratings after load/voltage-drop review. C5 optional bulk input capacitance. JP2 joins protected external input to MCU5V; open when USB and external supply both connected. Verify actual module USB topology; avoid simultaneous sources until safe.
- JP3 selects MCU3V3 (1–2) or EXT3V3 (2–3), never both. J9 optional regulator interface: input, GND, output; verify actual pinout, required caps, dropout and thermal performance. JP4 powers expander; never drive an installed unpowered expander over SPI. Power off before changing jumpers.
- JP5 1–2 always-on LED, 2–3 programmable via JP1 row 10; D1/R1 mandatory. C3's own LED may remain on. No dedicated peripheral power cutoff currently implemented.
- Verify transient current capacity, rail voltage/ripple during TX, power sequencing, decoupling near each IC, fuse coordination, external cable protection and partial-power backfeed. Use external protected lithium charger/power path/converter; never apply raw cell to 3.3 V.
- Relay coils, motor current and mains are external. Use compatible driver, flyback suppression and fail-OFF bias.

## Footprints and RF release blockers

U1 is assumed two 1x8 headers at 2.54 mm pitch, 15.24 mm row spacing. Supported U1 power inputs are its USB connector or the 5 V pin; injecting 3.3 V directly into the module 3V3 pin is outside the supported profiles. Super Mini variants differ in whether the 5 V pin is on the USB side of the module diode; verify the variant. Verify actual module orientation, all labels, USB access and antenna. J2 is a 2x8 2.54 mm adapter/cable interface, NOT a verified direct RA-02B socket. Bare RA-02 datasheet specifies castellated 2 mm pitch; measure actual breakout and confirm pinout before designing socket. U3 narrow DIP-28 MCP23S17-E/SP reference; verify pinout and socket. Verify all actual lead sizes, body clearances, mounting screws and 1:1 print. Attach correct antenna before TX. Review both antenna keepouts, RF return paths, noisy peripherals and legal regional transmit settings before operation.

## Layout and review

Reference: two layers, 101.6 × 76.2 mm; 0.25 mm signal, 0.50 mm power tracks, 0.20 mm checked clearance; 0.9/0.45 mm vias, nominal 1.6/1.0 mm THT pads, four 3.2 mm NPTH mounting holes and 60 isolated proto pads. These are not universal design requirements. Prefer wider power traces, comfortable pad/connector clearances and thermals where feasible. Verify actual load and fabrication tolerances.

Current ground zones: 0.25 mm clearance, 0.20 mm min width, 0.25 mm thermal gap, 0.30 mm spokes, islands removed. Local F.Cu no-zone-attachment rules on U3.10, J2.16 and J4.2 rely on existing routed B.Cu ground. Reverify after routing changes; do not simply suppress starved thermals. Local mounting hole footprint matches existing geometry. Review ignored DRC checks. U1 and U3 symbols use electrical pin types, and PWR_FLAG symbols mark nets supplied through connectors or links; connectors, jumpers and passives are passive by nature, so ERC cannot see conflicts made through jumper links, and clean ERC does not verify component ratings. Keep silkscreen editable and avoid overlapping text/graphics.
