# Architecture

## Boundaries

C3 controls SX1278 and optional MCP23S17 via shared SPI and independent CS. Native pins remain accessible for hardware interfaces, ADC, PWM and interrupts; expanded GPIOs handle slow digital inputs/outputs. The jumper bank (JP1) disconnects default MCU assignments and allows manual remapping; a separate selector (JP6) gives GPIO0 to one interrupt or input source. Native IO without jumper paths serves the two applications: on the pump receiver, START, PERMIT and WARN outputs and IN1, IN2 and WFB dry-contact inputs on J20 (J_FIELD_OUT) and J25 (J_FIELD_IN); on remotes and the handheld, START and STOP buttons and two status LEDs on J21 (J_IO). External modules handle relays, the motor starter, displays, audio, camera and battery charging.

Power: external regulated 5 V (J8) -> PTC fuse -> series Schottky -> manual source link (JP2) -> MCU 5 V rail; C3 regulator or an optional regulator module on J9 -> manual 3.3 V selector (JP3) -> peripheral rail (SYS3V3), which also powers the expander whenever it is fitted. USB and external source must not be used together with the source link closed unless independently proven isolated. All logic is 3.3 V. See `docs/HARDWARE.md` for the current design.

## Population profiles

| Profile | JP1 | JP6 | JP3 | JP5 | JP2 | Optional parts |
|---|---|---|---|---|---|---|
| Pump receiver | all except ECS | IN2 | 1-2 | 1-2 | fitted; removed for service | F1, D2, J8, J20 and J25 and their resistors and filters (R6-R9, R13, R14, R23, R24, C6, C7), optional lid status LED and lead (R20, J24); R21 only if the Super Mini lacks UR6. Not: U3, J21, J22, J9 |
| Pump receiver + expander (hypothetical) | all | IN2 | 1-2 | 1-2 | same | + U3, C3, R4, R5, R19, J4, J5, J11; no lid status LED |
| Remote (USB) | all except ECS, IN1 | open or DIO0 | 1-2 | 2-3 | not fitted | J21 with R25-R30 |
| Battery switch (handheld) | all except ECS, IN1 | VBAT | 1-2 | 2-3 | fitted (power switch off before USB) | F1, D2, J8, J23, R31, R32, C8, J21 with R25-R30, optional J22; module UR7 removed |
| Wi-Fi-concurrent or heavy expansion | as role | as role | 2-3 | as role | as role | + regulator module on J9 |
| Sensor node | as remote; RRST open if GPIO4 is ADC | open, VBAT or DIO0 | 1-2 | 2-3 | as source needs | sensor on native headers |
| Communicator | all except ECS, IN1 | DIO0 | 1-2 or 2-3 | as needed | as source needs | J22 or SPI display |

Profiles are intended configurations, not certified combinations. Document exact shunts, pin assignment, power source, optional parts and firmware flags for each. Optional means not fitted unless the profile needs it; any dependency (e.g. the expander bypass capacitor) becomes required when that module is installed. The pump controller (receiver plus handheld) is the primary use case; the other profiles must not add parts to it.

## Indicators

Each indicator has its own meaning and GPIO:

| Indicator | Meaning | Hardware |
|---|---|---|
| Power LED D1 (mandatory, on board) | Board is powered. Firmware may switch it off to save power (JP5 2-3, LED_CTL on GPIO21); it is not a status indicator. | R1/D1 through JP5, right-angle at the left edge behind the enclosure window |
| Handheld pump-status LED | Last pump state confirmed by the pump end; unknown or stale status shown distinctly; a sent command is not a confirmed state. | J21 pin 6, GPIO2 active low |
| Handheld override LED | The pump end reports local override active. | J21 pin 7, GPIO8 active low |
| Receiver lid status LED (optional) | Receiver status for someone at the pump; meaning set by the receiver firmware. | J24 lead, GPIO9 active low; exclusive with the expander |

GPIO21 carries boot-ROM UART traffic and may flicker the power LED during boot when JP5 selects LED_CTL; firmware sets it immediately after boot. GPIO2, GPIO8 and GPIO9 are strapping pins: their LEDs and pull-ups keep them high at reset, so an indicator never selects a boot mode. On the handheld, both buttons (GPIO3 START, GPIO1 STOP) can wake from deep sleep; verify wake and battery-side sleep current with the chosen firmware.
