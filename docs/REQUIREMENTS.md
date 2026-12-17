# Product requirements

Status vocabulary: **Required** = established user requirement; **Target** = preferred design objective; **Reference** = current implementation, subject to verification; **Open** = unresolved. A requirement is not evidence of implementation.

## Required

- General-purpose bidirectional LoRa communication and automation platform; first application is a water pump remote over roughly 400 m through vegetation, without direct line of sight. Range is a field-test target, not a guarantee.
- One PCB for both endpoints; C3 Super Mini is the only supported MCU footprint. Roles defined by firmware, external devices and population/jumper choices.
- Support buttons, LEDs, buzzers, external relay drivers and digital sensors; preserve native interfaces for external displays, analog sensors and other compatible modules.
- Optional GPIO expansion and independent 3.3 V peripheral regulator; selectable fallback to C3 regulator when adequate. Never parallel regulator outputs.
- Mandatory populated power LED, with a firmware-controlled low-power option. Battery-powered operation must be possible using external battery hardware (the handheld: three replaceable AA cells and an external 5 V boost, no charger); sleep should minimize board consumption.
- Headers/sockets for replaceable MCU, radio and ICs where practical; removable signal links allow failed-pin remapping and troubleshooting without cutting traces.
- Manual assembly, bare PCBs from LionCircuits, approximately ten units. Low-cost and readily available parts in India; comfortable spacing takes precedence over an arbitrary small outline.
- Radio operation within the Indian licence-exempt rules for 433 MHz short-range devices, G.S.R. 347(E) of 9 May 2022: 433.05-434.79 MHz, at most 10 mW e.r.p. (effective radiated power relative to a half-wave dipole, so antenna gain and feed loss count), duty cycle at most 10 % (the notification states no observation interval; the project uses one hour), conforming to EN 300 220, and equipment type approval (rule 5). Firmware never exceeds the conducted level that keeps e.r.p. within the limit for the fitted antenna; see FIRMWARE.md.
- Large maintained case-mounted override toggle for pump, not a tiny PCB switch. See PUMP_SAFETY.md.

## Targets and non-goals

- Display support through I²C/SPI, audio through external UART/I²S modules, camera through compatible SPI/UART modules. These are expansion goals, not guarantees that all can operate simultaneously. No live audio/video over narrowband LoRa; compressed snapshots are experimental. No dedicated onboard camera, speaker amplifier, charger, relay bank or crossbar.
- Regulated 5 V input or USB; no direct raw lithium, 12/24 V or mains input. Input protection should be proportionate to real risks.
- Board outline around 110 × 80 mm (Rev 0.5) is reference only. Optimize total cost after layout and fabrication quotes; do not crowd connectors.
- Low-power remote may sleep; mains-powered pump receiver normally listens continuously. Unsolicited status cannot reach a sleeping radio. Clarify status freshness and listening policy before deploying.
