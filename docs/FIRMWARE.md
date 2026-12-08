# Firmware requirements and reference implementation

Use a shared configurable firmware core with application-specific policy. MicroPython is the current diagnostic environment; preserve the ability to integrate the existing application firmware. Do not claim a deployable implementation exists merely because reference tests pass.

## Configuration and transport

- Centralize board pins, shunt map, population flags and role configuration. Validate duplicate GPIO use, strapping/wake/ADC constraints, optional hardware and safe outputs before enabling peripherals. Default to safe OFF on invalid configuration.
- Shared SPI must use mutually exclusive CS, correct mode/speed and reset handling. Probe SX1278 RegVersion (0x12), repeat reads and test reversible register readback. Optional MCP23S17 must be powered before SPI access; verify address, reset, direction, pull-ups and interrupts.
- Bidirectional authenticated command/status protocol; use reviewed cryptographic primitives, unique device identities, secure provisioning and authenticated freshness. Define nonce/counter persistence and reboot behaviour to prevent replay; no home-grown encryption. Never commit secrets.
- Explicit acknowledgements, bounded retries, deduplication, timeouts and state reconciliation. ACK of receipt is not evidence that an actuator physically changed state. STOP takes priority; stale START must never restart a pump. Document packet-loss and link-loss policy. Test rate/range within applicable radio regulations.
- Keep application safety policy separate from transport and generic GPIO mapping. Configuration must not disable pump safety constraints.
- Pump warning: enable the hardware watchdog in the pump receiver, clear the retained warning output at boot, and sound the warning as a pulsed pattern (initially 1 s on, 1 s off). Where warning feedback is fitted, sample it during each on and off phase, filtering pulsed piezo current, and cancel START and report a warning fault unless it follows every phase. Toggle and check the pattern from the main loop that handles STOP, not from an independent timer.
- Pump run limit: application firmware stops at 29 minutes from START assertion, below the 30-minute maximum in PUMP_SAFETY.md, and enforces deadlines on the output path rather than only on a periodic tick.
- Budget airtime per transmitter from the actual frame length, spreading factor, bandwidth, coding rate and preamble, counting ACKs and retries. The applicable Indian 433 MHz rule is understood to limit power to 10 mW ERP and duty cycle to 10%; verify the rule and its observation interval before field use and design retry timing within it.

## Sleep

Put radio into sleep before MCU deep sleep; set LEDs and peripherals inactive, verify retained GPIO states and prevent leakage/backfeed. Sleep with radio OFF cannot receive asynchronous packets. Use wake-capable native GPIO or a validated expander interrupt and/or timer. Preserve one or more suitable wake pins; verify actual C3 revision and MicroPython support. Do not sleep an active pump controller in a way that compromises STOP/interlock or timeout. Measure battery-side current, including converter, module LEDs and regulator; do not use chip-only sleep figures as board measurements. Battery life estimates must include active duty cycle and conversion efficiency.

## Implementation entry points

`firmware/board_config.py` defines the JP1 row assignments, the JP6 GPIO0 source, the IO1/IO2 GPIOs, SPI diagnostic settings and optional population flags. Verify shunts against CAD and the pin map; poll the radio whenever JP6 does not select its interrupt. The diagnostics never drive IO1/IO2. In the pump profile, enable the MCU internal pull-ups on GPIO20 (IN1) and GPIO0 (IN2) so a missing JP1 or JP6 shunt reads HIGH, the inhibiting state. Validate against the actual application driver. `board_selftest.py` is a bench diagnostic, not application firmware. `pump_model.py` and `test_pump_model.py` are a reference safety contract, not deployed logic or actual cryptography. `validate_source.py` establishes internal consistency; `validate_pinmap.py` also compares the module pinouts with values transcribed from the manufacturer documents. Neither replaces physical verification of the purchased modules.

## Development and test rules

Keep hardware access separate from pure state-machine logic. Use monotonic elapsed time with wrap-safe timing for deadlines. Test actual implementation as well as reference model, including boot, brownout, watchdog, malformed packets, retries, stale/replayed packets, conflicting commands, and optional peripherals absent. Hardware diagnostics must run with actuators disconnected. Use dummy loads and actual starter feedback in integration tests. Document upload instructions and test evidence; do not invent results.
