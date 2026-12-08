# Architecture

## Boundaries

C3 controls SX1278 and optional MCP23S17 via shared SPI and independent CS. Native pins remain accessible for hardware interfaces, ADC, PWM and interrupts; expanded GPIOs handle slow digital inputs/outputs. Jumper bank disconnects default MCU assignments and allows manual remapping; a separate selector gives GPIO0 to one interrupt or input source. Two native IO pins (IO1/IO2) and two conditioned dry-contact inputs (IN1/IN2) have their own connectors. External modules handle relays, motor starter, displays, audio, camera and battery charging.

Power: external regulated 5 V -> fuse -> Schottky -> manual source link -> MCU 5 V rail; C3 regulator or optional separate regulator -> manual 3.3 V selector -> peripheral rail (SYS3V3), which also powers the expander whenever it is fitted. USB and external source must not be used together with source link closed unless independently proven isolated. All logic is 3.3 V. See hardware notes for current design.

## Population profiles

| Profile | Typical population | Notes |
|---|---|---|
| Basic radio | C3, Ra-02 breakout, mandatory power/protection/decoupling parts | C3 regulator only if adequate |
| Pump remote | Basic + external buttons/LEDs, optional expander | Wake on button possible; status freshness policy needed |
| Pump receiver | Basic + IN1 override sense, IN2 contactor feedback (JP6 on IN2, radio polled), expander for the warning buzzer, its current feedback and status, IO1 START / IO2 PERMIT to external default-OFF drivers and interlock | Continuous listen, fail-OFF |
| Sensor node | Basic + sensor, optional battery and expander | Timed wake, measured current budget |
| Communicator | Basic + display/keypad, optional audio | Interface conflicts must be checked |

Profiles are intended configurations, not certified combinations. Document exact shunts, pin assignment, power source, optional parts and firmware flags for each. DNP means not fitted; any dependency (e.g. expander bypass capacitor) becomes required when that module is installed.

## Basic pump remote (SX1278, no expander)

Three LEDs have distinct meanings and must never share a GPIO:

| LED | Meaning | Hardware | GPIO in this profile |
|---|---|---|---|
| Power LED (D1, mandatory, on board) | Board is powered. Firmware may switch it off to save power; it is not a status indicator. | R1/D1 through JP5; JP5 2–3 selects LED_CTL | GPIO0, by deliberate manual remap: LED_CTL row open and a short wire from native GPIO0 (J14 pin 8) to the peripheral-side LED_CTL pin (JP1 pin 14). The GPIO0 selector JP6 stays open. Off in deep sleep; verify the off state with the chosen firmware. |
| Pump status LED (external) | Last pump state confirmed by the pump end. Firmware shows unknown or stale status distinctly; a sent command is not a confirmed state. | External LED and resistor | GPIO20: IN1 row open, IN1 parts (J15, R6, R7, C6) not fitted |
| Override status LED (external) | The pump end reports local override active. | External LED and resistor | GPIO21: LED_CTL jumper row open. GPIO21 carries boot-ROM UART traffic and may flicker during boot; firmware sets it immediately after boot and the indication is meaningful only after that. |

Other pins: GPIO10/6/7 SPI, GPIO5 radio CS, GPIO4 radio reset, IO1 (GPIO3) START and IO2 (GPIO1) STOP as active-high momentary buttons from J16 MCU3V3 to IO1/IO2 (both can wake from deep sleep), GPIO2 spare. The radio is polled; JP6 and the EXP_CS row are open.

The button inputs use the fitted 47 kOhm pull-downs (R10, R11) and 1 kOhm series resistors (R8, R9); R12 keeps the GPIO2 strap high. Verify wake on both buttons with the chosen firmware, and measure battery-side sleep current. Never connect a peripheral output (such as a radio IRQ) to GPIO21, because the boot ROM drives it as UART TX. Board-wide jumper defaults (for example LED_CTL on GPIO21) apply unless a profile states otherwise.
