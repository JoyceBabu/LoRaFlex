# Validation and release gates

## Evidence levels

1. Source consistency: CAD pad/net agreement, DNP, library identifiers and firmware pin map. Does not establish correct physical parts.
2. Native KiCad: ERC, DRC including schematic parity, filled zones and zero unintended unconnected pads. Review ignored rules and custom rules; no meaningful warning may be hidden.
3. Independent engineering review: manufacturer datasheets, physical pinout, power budget, safety defaults, RF/antenna, jumper combinations and manufacturing tolerances.
4. Physical verification: measured actual module/connector dimensions, 1:1 print, pin labels/orientation, mechanical and enclosure fit.
5. Hardware test: assembled board continuity/power, SPI, wireless, sleep, application tests and external interlock. Actual pump installation is a separate release gate.

Record validation evidence against the exact checkout in a separate release-specific report. Include tool versions, test scope, results, ignored rules and outstanding checks. A previous pass does not establish correctness after later edits; reproduce the applicable checks before release.

## Commands (from repository root)

```sh
python3 firmware/validate_pinmap.py
python3 firmware/validate_source.py
python3 firmware/test_pump_model.py
./validate_kicad.sh
```

Inspect script and reports; Use the installed KiCad CLI refill/save capability if supported; otherwise refill in PCB Editor and save. Ensure validation uses intended checkout. Native tool failure is a blocker, not a pass. Do not confuse refilling or saving with electrical design changes; review Git diff. Re-run after any CAD, library or pin map change.

## Before fabrication

- Resolve actual C3 footprint and radio adapter geometry/pin order, component lead fits, antenna keepout, power budget, electrical review and relevant manufacturing limits.
- Verify all required/optional population combinations and fail-safe defaults. Assess current passive custom symbols and ignored checks independently.
- Run full native/host suite on saved filled board, review all reports. Record commit, tool versions and actual results.
- Generate fresh Gerbers/drill from validated CAD and visually inspect in GerbView; check outline, copper, masks, legend and PTH/NPTH. Do not reuse old archives. Release only after remaining pre-fabrication gates pass.

## Bench procedure

Inspect bare board; continuity and shorts with no modules, verify shunts and power source. Current-limited regulated 5 V, measure each rail and polarity; test USB/external separately. Insert MCU then radio then optional expander, powered off between steps. Disconnect all loads/actuators; antenna attached. Measure rail ripple and TX peak current. Configure flags and run:

```sh
mpremote fs cp firmware/board_config.py :board_config.py
mpremote run firmware/board_selftest.py
```

Expect repeated SX1278 RegVersion 0x12 (120 samples over ~60 s), register readback, optional expander, LED and override checks. Log actual bench results separately from host syntax and reference-model checks. Test two-node ping/ACK, repeated packets, range and supply variation. Measure sleep current at battery input and test wake sources. Verify each IO with safe loads, then application logic and independent hardware interlock per PUMP_SAFETY.md. No actual pump until qualified review and tests pass.
