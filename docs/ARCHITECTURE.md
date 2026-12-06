# Architecture

## Boundaries

C3 controls SX1278 and optional MCP23S17 via shared SPI and independent CS. Native pins remain accessible for hardware interfaces, ADC, PWM and interrupts; expanded GPIOs handle slow digital inputs/outputs. Jumper bank disconnects default MCU assignments and allows manual remapping. External modules handle relays, motor starter, displays, audio, camera and battery charging.

Power: external regulated 5 V -> fuse -> Schottky -> manual source link -> MCU 5 V rail; C3 regulator or optional separate regulator -> manual 3.3 V selector -> peripheral rail; optional expander supply link. USB and external source must not be used together with source link closed unless independently proven isolated. All logic is 3.3 V. See hardware notes for current design.

## Population profiles

| Profile | Typical population | Notes |
|---|---|---|
| Basic radio | C3, radio adapter, mandatory power/protection/decoupling parts | C3 regulator only if adequate |
| Pump remote | Basic + external buttons/LEDs, optional expander | Wake on button possible; status freshness policy needed |
| Pump receiver | Basic + override sense, external driver/interlock, warning buzzer | Continuous listen, fail-OFF |
| Sensor node | Basic + sensor, optional battery and expander | Timed wake, measured current budget |
| Communicator | Basic + display/keypad, optional audio | Interface conflicts must be checked |

Profiles are intended configurations, not certified combinations. Document exact shunts, pin assignment, power source, optional parts and firmware flags for each. DNP means not fitted; any dependency (e.g. expander bypass capacitor) becomes required when that module is installed.
