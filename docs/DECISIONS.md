# Decision log and unresolved items

This records user decisions and reference implementation choices. Do not mistake historical implementation for approval of its electrical correctness. Add dated entries for material changes, recording rationale, alternatives, consequences and validation evidence.

| Decision | Status / rationale |
|---|---|
| LoRaFlex project name, stable filenames | Accepted; Git versioning; hardware revision printed and in schematic field |
| Identical boards for all roles | Accepted; reuse reduces recurring cost |
| C3 Super Mini only | Accepted; no multiple MCU footprint or active crossbar |
| RA-02B radio, socket/adapter | Radio selected; direct socket remains unresolved; current J2 cable/adapter |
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

## Open before fabrication

- Actual C3 and radio breakout geometry and pin labels; decide whether adapter is acceptable or direct socket needed.
- Independent electrical review: real pinouts, symbol electrical types, supply capacity/voltage drop, partial-power SPI, startup/reset, protection, actual component ratings and optional-population dependencies.
- Verify keepouts, ground/return geometry, mechanical clearance, ignored DRC rules, actual standard fabrication capability and drill count.
- Run native checks on the current checkout and inspect fresh Gerbers. Do not label hardware release-ready solely from prior validation.

## Open before deployment

- Actual application firmware integration, crypto/freshness persistence, link-loss and status freshness policies; tests against real implementation.
- Exact battery module, measured sleep and TX current, wake sources.
- External starter/interlock design, physical motor feedback, qualified pump safety verification.
- Field range and regulatory compliance for 433 MHz configuration.
