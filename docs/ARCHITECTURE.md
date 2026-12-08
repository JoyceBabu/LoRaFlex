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

## Basic pump remote (SX1278, no expander)

Three LEDs have distinct meanings and must never share a GPIO:

| LED | Meaning | Hardware | GPIO in this profile |
|---|---|---|---|
| Power LED (D1, mandatory, on board) | Board is powered. Firmware may switch it off to save power; it is not a status indicator. | R1/D1 through JP5; JP5 2–3 selects LED_CTL | GPIO0, by deliberate manual remap: LED_CTL jumper row open and a short wire from native GPIO0 to the peripheral-side LED_CTL pin of that open row. Every other GPIO0 connection stays open (both GPIO0 rows on the current board; the GPIO0 selector on the revised board). Off in deep sleep; verify the off state with the chosen firmware. |
| Pump status LED (external) | Last pump state confirmed by the pump end. Firmware shows unknown or stale status distinctly; a sent command is not a confirmed state. | External LED and resistor | GPIO20: override-sense jumper row open, override-sense parts not fitted |
| Override status LED (external) | The pump end reports local override active. | External LED and resistor | GPIO21: LED_CTL jumper row open. GPIO21 carries boot-ROM UART traffic and may flicker during boot; firmware sets it immediately after boot and the indication is meaningful only after that. |

Other pins: GPIO10/6/7 SPI, GPIO5 radio CS, GPIO4 radio reset, GPIO3 START and GPIO1 STOP (active-high momentary buttons to 3.3 V; both can wake from deep sleep), GPIO2 spare. The radio is polled; the interrupt and expander jumpers are open.

Pull resistors differ between board revisions. On the current board the GPIO3 and GPIO1 jumper rows must be open; the buttons need pull-downs, either external resistors or the chip's internal pull-downs configured by firmware and kept enabled in deep sleep, and GPIO2 has no board pull-up beyond the module's own. The revised board (see DECISIONS.md) adds fitted 47 kΩ pull-downs on GPIO3 and GPIO1 and a 10 kΩ GPIO2 pull-up. Never connect a peripheral output (such as a radio IRQ) to GPIO21, because the boot ROM drives it as UART TX. Board-wide jumper defaults (for example LED_CTL on GPIO21) apply unless a profile states otherwise.
