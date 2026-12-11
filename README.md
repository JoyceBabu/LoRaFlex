# LoRaFlex

LoRaFlex is a modular, bidirectional LoRa communication and automation platform based on the ESP32-C3 Super Mini and the SX1278 radio. A single PCB can serve different roles through firmware configuration, removable jumpers, optional components and external peripherals.

The initial application is a wireless water pump controller, targeting approximately 400 metres through vegetation without direct line of sight. Other intended applications include remote equipment control, sensor monitoring, alarms and portable text communication. Range and peripheral compatibility must be verified for each application.

## Features

- ESP32-C3 Super Mini with removable header/socket connections.
- RA-02B 433 MHz LoRa radio interface using a shared SPI bus. In India, operate within G.S.R. 347(E): 433.05-434.79 MHz, at most 10 mW e.r.p. and 10 % duty cycle ([requirements](docs/REQUIREMENTS.md)).
- Optional MCP23S17 16-bit GPIO expander.
- Passive jumper bank for signal isolation and GPIO remapping, plus a one-shunt GPIO0 source selector.
- Two dedicated native IO pins and two conditioned dry-contact inputs on keyed connectors.
- Native GPIO breakout, test points and prototyping area.
- Regulated 5 V or USB power, with external-input fuse and reverse-polarity protection.
- Selectable onboard or external 3.3 V regulation and configurable power LED.
- Support for external buttons, LEDs, sensors, displays, buzzers and relay drivers, subject to available pins and power capacity.
- Provision for battery-powered configurations using external protected power hardware and firmware sleep modes.

The board is designed for low-cost, manual assembly and repair, with through-hole components and replaceable modules wherever practical. Application-specific circuitry stays external where possible.

## Repository structure

| Path | Purpose |
| --- | --- |
| `LoRaFlex.kicad_pro` | KiCad project |
| `LoRaFlex.kicad_sch` | Circuit schematic |
| `LoRaFlex.kicad_pcb` | PCB layout |
| `LoRaFlex.kicad_dru` | Custom design rules |
| `cad/` | Design source (`design.py`) and generators for the schematic, PCB placement, BOM and silkscreen legends |
| `LoRaFlex.kicad_sym`, `LoRaFlex.pretty/` | Project-local symbol and footprint libraries |
| `sym-lib-table`, `fp-lib-table` | Local library configuration |
| `BOM.csv` | Bill of materials and component population information |
| `PIN_MAP.csv` | Board pad and net mapping |
| `firmware/` | Board configuration, MicroPython diagnostics, source validation and reference pump model tests |
| `validate_kicad.sh` | Native KiCad and host validation helper |
| `AGENTS.md`, `CLAUDE.md` | Instructions for coding and engineering agents |
| `docs/` | Requirements, architecture, design guidance and release procedures |

## Getting started

### Inspect the hardware

1. Install KiCad and open `LoRaFlex.kicad_pro` from the repository root. Keep the local libraries and library tables with the project.
2. Review the schematic and board layout, and consult `BOM.csv`, `PIN_MAP.csv` and the [hardware guide](docs/HARDWARE.md).
3. Verify the pinout, dimensions and orientation of the actual modules and components before ordering or assembly. The radio socket (J2) fits a 7SEMI-style Ra-02 breakout with rows 25.4 mm apart; check your carrier against it.
4. Choose the population profile, jumper settings and power source appropriate for the application.

### Validate the design

With Python 3 and the KiCad CLI installed, run from the repository root:

```sh
./validate_kicad.sh
```

Individual host checks can also be run with:

```sh
python3 firmware/validate_pinmap.py
python3 firmware/validate_source.py
python3 firmware/test_pump_model.py
```

Ensure copper zones are filled and saved before completing native validation. Inspect the ERC and DRC reports, including schematic parity and ignored/custom rules. Passing these checks establishes only the properties covered by the checks; it does not establish electrical correctness, physical compatibility or application safety. See the [validation guide](docs/VALIDATION.md) for independent review, bench testing and release criteria.

### Bench diagnostics

After verifying the assembled board, power rails, jumper settings and module orientation, install MicroPython on the ESP32-C3 and configure `firmware/board_config.py` to match the populated hardware. With all actuators disconnected and the correct antenna attached, use `mpremote`:

```sh
mpremote fs cp firmware/board_config.py :board_config.py
mpremote run firmware/board_selftest.py
```

The included diagnostics exercise selected board functions. The reference pump model and its host tests are not a complete deployable pump-control application. Refer to the [firmware guide](docs/FIRMWARE.md) before integrating application firmware.

## Manufacturing and safety

Manufacture only after the applicable release gates in [VALIDATION.md](docs/VALIDATION.md) and [MANUFACTURING.md](docs/MANUFACTURING.md) have been satisfied against the intended checkout. Generate fresh Gerber and drill files from the validated, filled board and inspect them before ordering. Verify actual component footprints and power requirements independently of the CAD consistency checks.

**This is a low-voltage PCB.** Use a regulated 5 V supply or USB with the correct source selection. Do not connect raw lithium cells, 12/24 V supplies, mains voltage or motor current directly to the PCB. Do not parallel regulator outputs or connect external and USB supplies together without verified isolation.

Pump installations require an independent external hardware interlock, suitable motor starter and relay driver, fail-safe behaviour and qualified electrical review. Test with safe dummy loads before connecting actual equipment. See [PUMP_SAFETY.md](docs/PUMP_SAFETY.md) for the application-specific safety requirements.

## Documentation

| Document | Purpose |
| --- | --- |
| [Requirements](docs/REQUIREMENTS.md) | Product requirements, constraints and non-goals |
| [Architecture](docs/ARCHITECTURE.md) | System boundaries and population profiles |
| [Hardware](docs/HARDWARE.md) | Electrical design, power, connections and layout guidance |
| [Firmware](docs/FIRMWARE.md) | Configuration, communications, security and application behaviour |
| [Pump safety](docs/PUMP_SAFETY.md) | Independent interlock and pump-control safety requirements |
| [Validation](docs/VALIDATION.md) | Engineering review, tests and release gates |
| [Manufacturing](docs/MANUFACTURING.md) | Fabrication and manual assembly guidance |
| [Design decisions](docs/DECISIONS.md) | Design rationale and unresolved questions |

## Development

Read [AGENTS.md](AGENTS.md) before making changes. Keep the schematic, PCB, local libraries, BOM, pin mapping and firmware configuration consistent. Verify changes using the applicable validation procedures and record release-specific evidence separately. Use Git commits and tags for project history; retain hardware revision identifiers on the physical PCB and in the schematic revision field.
