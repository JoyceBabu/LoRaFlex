# Decision log and unresolved items

This records user decisions and reference implementation choices. Do not mistake historical implementation for approval of its electrical correctness. Add dated entries for material changes, recording rationale, alternatives, consequences and validation evidence.

| Decision | Status / rationale |
|---|---|
| LoRaFlex project name, stable filenames | Accepted; Git versioning; hardware revision printed and in schematic field |
| Identical boards for all roles | Accepted; reuse reduces recurring cost |
| C3 Super Mini only | Accepted; no multiple MCU footprint or active crossbar |
| RA-02B radio, socket/adapter | Radio selected; J2 is a direct socket for the 7SEMI-style Ra-02 breakout (measured, rows 25.4 mm apart) |
| Optional MCP23S17 | Reference choice over MCP23S08 for 16 IO on shared SPI; verify actual device and power |
| Passive signal jumper bank | Accepted design direction; remap or isolate pins without cutting traces |
| Optional external 3.3 V regulator, manual selector | Accepted; cheaper than automatic mux; never parallel outputs |
| Mandatory power LED, sleep-friendly mode | Accepted; current JP5 selection; C3 onboard LED remains concern |
| External lithium charging/conversion | Design direction; no onboard charger; verify low-current converter |
| External relay/audio/display/camera modules | Design direction; avoid unnecessary PCB complexity; verify actual interface combinations |
| 5 V only, fuse + Schottky, manual USB isolation | Reference design; power review still required; not overvoltage protected |
| Large external override toggle | Accepted; independent external interlock mandatory; DPDT proposed reference |
| Board size relaxed | Accepted; comfort over smallest footprint; 101.6 × 76.2 mm reference |
| LionCircuits bare PCB, hand assembly | Accepted; no PCBA rails/CPL; standard HASL selected for price |
| Local ground rule correction | Reference implementation; local zone exclusions rely on explicit B.Cu ground traces; independently review return paths and thermal connections |

## 2026-12-06: independent design review outcomes

Accepted by the user after independent review. Items marked "to implement" are not yet in the CAD. Slices 2 and 3 implemented the changes below; silkscreen and the fabrication outputs remain.

| Decision | Status / rationale |
|---|---|
| Dedicated IO1 (GPIO3) and IO2 (GPIO1) | Implemented (J16, R8-R11). No jumper path to any peripheral output, so a misplaced shunt can never connect the radio or expander to an actuator driver. Mandatory 47 kΩ pull-down (MCU side) and 1 kΩ series resistor on each. Both share one keyed 4-pin JST-XH connector, `GND / IO1 / IO2 / MCU3V3`, so START and PERMIT harnesses cannot be swapped; 5 V stays on J8. Usable as inputs or outputs. External drivers are specified by guaranteed ON/OFF thresholds and loading through 1 kΩ, and must be default-OFF. |
| EXP_CS on GPIO2 | Implemented (R12, R4). Frees GPIO1. A separate MCU-side 10 kΩ pull-up to MCU3V3 keeps the GPIO2 strap high regardless of expander population; R4 (10 kΩ to SYS3V3) deselects U3 when the EXP_CS row is open. GPIO2 and both rails must be scoped through startup and brownout in both JP3 positions, because the strap is sampled before firmware runs. |
| Expander power | Implemented. JP4 removed: U3, C3 and its pull-ups connect directly to SYS3V3, removing the deliberate unpowered-expander configuration: U3 is either absent or fitted and powered. Separate rail ramps (for example with the external regulator selected) and a missing JP3 shunt can still create partial power, so JP3 must select a source whenever the MCU drives the peripheral bus and power-up behaviour is checked on the bench. Expander current is measured by comparing board current with U3 in and out of its socket. |
| GPIO0 T-selector | Implemented (JP6, J18). One 2.54 mm header in a T: GPIO0 in the centre, RAD IRQ/BUSY, EXP INTA and IN2 around it, so only one can connect. DIO1 on a labelled header pin. JP1 reduced to eight rows (SCK, MOSI, MISO, RAD_CS, RAD_RST, EXP_CS, LED_CTL, IN1). Physical shunt fit to be checked. |
| Pump starter interface | Accepted subject to qualified electrician review. IO1 = START pulse, IO2 = PERMIT; IN2 = contactor-position feedback (not proof of motor operation); pump end polls the radio. The starter must independently prevent restart after power interruption, including during a START pulse. Independent runtime backstop trips at or before 30 min including tolerance and dropout delay, resets only after confirmed dropout; firmware stops at 29 min; duplicate START never extends a run. Warning buzzer on an expander output with a default-OFF driver. START requires a fresh OFF-to-ON warning and the full five seconds; failure to initialise or read back the expander inhibits START. Readback cannot prove the buzzer sounded. A stuck-on warning during an MCU hang, reset or flashing is accepted (see Warning output on reset). |
| Silkscreen | Correction to the first review: the committed board did carry silkscreen, as about 6,500 non-editable stroked lines (designators, pin labels, warnings and outlines), not text objects. Slice 2 removed these strokes because they described the old layout; new silkscreen is generated as editable text in the silkscreen pass, with square pin-1 pads and polarity marks. Footprint designators stay on F.Fab until then. The board is not fabricated before that pass. |
| Module placement (slice 3) | Accepted by the user. J2 at the top centre with its IPEX corner toward the top edge, short SPI routes from JP1, C1/C2 beside its power pins and continuous ground under the carrier. U1 keeps USB at the top edge; its antenna end, about 8.5 mm above the board on the female headers, gets a rule-area keepout (no tracks, vias or pour on either layer) rather than a board-edge position, because USB and antenna are at opposite ends of the module and Wi-Fi/BLE are optional. Coupling risk judged low enough to proceed, pending a weak-signal packet-loss test in the enclosure (normal MCU activity, then contactor cycling, then Wi-Fi/BLE if used) and a scope check of the J2 3V3 voltage during a transmit burst. |
| Measured modules | ESP32-C3 Super Mini: about 22.5 x 18 mm, rows 15.24 mm (breadboard rows c-g), USB-C 1.5 mm beyond the module, 5V row on the right viewed from the top with USB away, antenna at the far end. Ra-02 breakout: about 28 x 20 mm, rows 25.4 mm (breadboard rows a-i), pins on the short ends, IPEX next to GND/GND/3.3V. A 1:1 print fit check remains before ordering. |
| Warning output on reset (review finding LF-03) | Accepted by the user. The expander has no MCU-controlled reset and no native GPIO is free, so a powered U3 may leave the warning buzzer on during an MCU hang, reset or flashing; this replaces the earlier requirement that reset and flashing force it off. Conditions: START and PERMIT stay hardware-default OFF and boot holds both inactive while firmware clears and checks the retained warning output; flashing requires the remote actuator path to be physically inhibited; every START needs a verified OFF state, a fresh warning command and the full five seconds, and an expander communication fault, expander reset or loss of the commanded warning cancels the pending START; register readback verifies only the commanded electrical state, so audible operation is verified in bench and installation tests; the independent starter and runtime backstop keep authority over the pump; stuck-warning behaviour and recovery are qualified on dummy loads before deployment. If the warning must ever go silent immediately on reset, this needs hardware instead (see 2026-12-08). |
| Field connectors and feedback | Implemented; J8 is a JST-VH input at the left edge, beside the fuse/diode input chain. IO1/IO2: one 4-pin JST-XH; IN1 override sense: 2-pin JST-XH; IN2 contactor feedback: 3-pin JST-XH; J8 5 V input: 2-pin JST-VH, so no harness fits a wrong socket. Mating-view pinouts are published and the first harness continuity-checked. IN1 and IN2 use dry contacts to board ground with pull-up, series resistor and RC filter; values are frozen after checking low-level margin and the contacts' minimum switching load. IN2 uses an NC mirror contact: low confirms dropout if the circuit is intact; high means dropout unconfirmed (pickup, open wire or unplugged) and inhibits a new START. A short to ground is indistinguishable from dropout, so the external backstop qualifies dropout independently. |
| Footprints | Implemented: standard KiCad footprints for all common parts; custom footprints, built from measurements or part envelopes, for U1, J2, JP6, F1, the prototype grid and the mounting holes. Standard KiCad footprints for the selected parts, copied into the project library, replace the per-reference custom footprints in the areas being rerouted; each is checked for pad numbering, drill, annular ring, body and mated envelope and library parity. U1, J2, the T-selector and the prototype grid stay custom; U1 and J2 remain provisional until measured. |
| Basic remote LED profile | Accepted; see ARCHITECTURE.md. Power LED on LED_CTL remapped to GPIO0, pump status on GPIO20, override status on GPIO21; expander optional. |
| Alternative radio (option D) | Accepted. SX1278 remains the primary radio; field test at legal power decides further work. An SX1262 could later use a J2-socket adapter (BUSY through the GPIO0 selector, interrupt polled over SPI), but this is a possibility, not an implemented or validated capability; no hardware, GPIO reservations or firmware for it. No radio output may connect to GPIO21. Indian 865–868 MHz limits depend on the device category under G.S.R. 853(E) and must be verified before use. |
| ERC electrical types | Implemented. U1 and U3 use real pin types; PWR_FLAG marks GND, MCU5V and EXP3V3, which are supplied through connectors or links. Connectors, jumpers and passives stay passive. |
| Courtyards and screw keepouts | Implemented: every footprint has a courtyard, the missing-courtyard DRC check is an error, mounting holes have washer courtyards and 3.5 mm rule-area keepouts. Every footprint needs a courtyard from its selected part, and the missing-courtyard check is enabled once coverage is complete; a trial with provisional envelopes found overlaps that need placement changes. |

## 2026-12-08: warning buzzer verification

Accepted in principle by the user; not yet implemented in firmware or in a sounder module. A warning that fails to sound when required matters more than one that sounds when it should not.

| Decision | Status / rationale |
|---|---|
| Warning current feedback | To implement. The external sounder module puts a PC817 optocoupler LED in series with the sounder; the opto output pulls a free expander input low against the expander's internal pull-up. No PCB change and no native GPIO; one extra harness conductor. Recommended for the pump receiver, optional elsewhere. It proves only that sounder current flowed: a shorted sounder reads as OK and audibility is not proven, so audibility is checked at installation. A visual beacon on another expander output remains an option for a second, independent warning. |
| Pulsed warning pattern | To implement. Firmware sounds the five-second warning as beeps, initially 1 s on and 1 s off (adjustable). START requires the feedback to follow every on and off phase, so feedback stuck either way is detected; otherwise START is cancelled and a warning fault is reported to the remote. The pattern is firmware only and does not end a beep during a hang. |
| MCU watchdog in the pump receiver | To implement. The C3 hardware watchdog turns most hangs into resets, after which boot clears the retained warning output. |
| Expander reset hardware (LF-03) | Not added; LF-03 stands. A stuck-on warning cannot start the pump and, with the watchdog enabled, is limited to flashing and firmware faults. Linking EXP_RST to the MCU EN pin is rejected: the U1 headers carry no EN pin, and internal watchdog, software, brownout and USB resets do not drive it. If immediate silencing is ever required, prefer a sounder driver that sounds only while its input keeps toggling (external module, no PCB change) over a watchdog or supervisor on EXP_RST (PCB change). |

Open items: check the sounder supply voltage and current against the opto LED (about 1.2 V drop, 50 mA maximum; a 12 V sounder is preferred); filter pulsed piezo current with a capacitor on the opto output or by sampling several times per beep; assign the warning output and feedback input in the pump-receiver configuration.

## Open before fabrication

- 1:1 print fit check (printed at 100 %; the outline must measure 101.6 x 76.2 mm) of the C3, radio breakout, JST connectors, JP6 shunt in all three positions and M3 hardware.
- Bench: J2 3V3 voltage during a transmit burst at the configured power; weak-signal packet-loss test in the enclosure.
- Silkscreen pass: editable labels, pin-1 and polarity marks, and the hardware revision updated on the board and in the schematic together.
- Independent electrical review: real pinouts, supply capacity/voltage drop, partial-power SPI, startup/reset, protection, actual component ratings and optional-population dependencies.
- Verify keepouts, ground/return geometry, mechanical clearance, ignored DRC rules, actual standard fabrication capability and drill count.
- Run native checks on the current checkout and inspect fresh Gerbers. Do not label hardware release-ready solely from prior validation.

## Open before deployment

- Actual application firmware integration, crypto/freshness persistence, link-loss and status freshness policies; tests against real implementation.
- Exact battery module, measured sleep and TX current, wake sources.
- External starter/interlock design, physical motor feedback, qualified pump safety verification.
- Field range and regulatory compliance for the 433 MHz configuration, at legally permitted power.
