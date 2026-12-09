# Proposal: clean-sheet board redesign (next hardware revision)

Status: **proposal for review, not approved.** Nothing here changes the CAD, BOM, pin map, firmware or living documentation. Items tagged [D] or [R] need explicit user approval before implementation; on approval, record them in `DECISIONS.md` and update the affected documents.

Tags:
- **[F]** fits current requirements and accepted decisions.
- **[D]** changes an accepted decision.
- **[R]** changes an established requirement.

Authors and review history:
- First draft: Claude (design study).
- Reviewed by Codex (document and datasheet review; nothing tested).
- This revision answers that review. Section 13 records each finding and what was done.
- Open questions for the user are in section 12.

## 1. Evidence base

Documents read: `AGENTS.md`, `docs/REQUIREMENTS.md`, `ARCHITECTURE.md`, `HARDWARE.md`, `PUMP_SAFETY.md`, `DECISIONS.md` (including the 2026-12-06, 2026-12-08 and 2026-12-09 sections and LF-03), `FIRMWARE.md`, `MANUFACTURING.md`, `VALIDATION.md`, `PIN_MAP.csv`, `BOM.csv`.

**Verified against manufacturer documents in `datasheet/`:**

| Fact | Source |
|---|---|
| Super Mini 5V header pin is USB VBUS. It feeds BAT60J → VSYS → ME6211 → 3.3 V | Super Mini datasheet, schematic (page 2) |
| GPIO9 has a 10 kΩ pull-up and the BOOT button. The blue LED runs from 3.3 V through 5.1 kΩ into GPIO8. The module power LED runs from VSYS through 5.1 kΩ (hard-wired). EN, D+ and D− are not on the headers | Super Mini schematic |
| 5V pin input range 3.3–6 V. External supply and USB must not be used together | Super Mini datasheet, page 3 (vendor statement) |
| Size 22.52 × 18 mm, rows 15.24 mm | Super Mini datasheet, page 3 |
| Strapping pins GPIO2, GPIO8, GPIO9. GPIO9 low at reset selects download. Download needs GPIO8 = 1; SPI boot accepts any GPIO8. A GPIO2 pull-up is recommended against glitches | ESP32-C3-MINI-1 datasheet, section 4 |
| VIL max 0.25 × VDD, VIH min 0.75 × VDD. Internal pull-up/down 45 kΩ typ. VDD 3.0–3.6 V. Supply capability ≥ 0.5 A | ESP32-C3-MINI-1 datasheet, section 6 |
| Wi-Fi TX peak 350 mA, RX 82 mA. BLE TX 340/190/170 mA at 20/9/0 dBm. Modem-sleep 28 mA. Deep sleep 5 µA | ESP32-C3-MINI-1 datasheet, section 6.4 |
| Ra-02: 2.7–3.6 V, −20 to +70 °C, 105 mA max working current, RX 12.15 mA, standby 1.6 mA. The supply must be able to deliver > 250 mA | Ai-Thinker Ra-01/Ra-02 manual |
| 7SEMI carrier 27.7 × 20.4 mm. Its 13-entry pin table is a signal list, not pad positions | 7SEMI manual |

**Cited by the Codex review from external datasheets** (not in `datasheet/`; add copies before CAD):
- Bourns MF-R050: 0.50 A hold at 23 °C, 0.32 A at 60 °C, maximum trip time 4 s at 2.5 A.
- Mornsun K78 and RECOM R-78E 5 V converters need at least 8 V at their input pins.
- Sharp PC817X: CTR is specified at a particular LED current and collector voltage.

**Unverified (no document in the repository):**
- ESP32-C3 series datasheet: the IO MUX reset table, the deep-sleep wake pins (GPIO0–5), and the behaviour of pad hold across resets.
- SX1278 chip currents, MCP23S17.
- ME6211 and BAT60J ratings.
- Exact optocoupler grade data.
- JST side-entry heights.
- Availability in India of every part.
- Indian 865–868 MHz rules.

## 2. Summary of changes from Rev 0.4

| # | Change | Tag |
|---|---|---|
| 1 | All cable connectors on the bottom edge, side-entry. LoRa antenna at the top edge. Super Mini rotated 90° with its USB-C flush with the left edge, so every unit can have a USB opening (required for the switch unit). The C3 antenna end points inward over a keep-out | [F]; [D] slice-3 module placement and J8 at the left edge |
| 2 | Regulated 5 V only on the board (J_PWR or USB), as now. Any 12/24 V → 5 V conversion lives outside the board, in the interface box | [F] (requirement unchanged) |
| 3 | Input chain: F1 sized from measured load at enclosure temperature → series Schottky D2 (reverse polarity, and keeps USB VBUS off the input) → bulk capacitor → JP2 → 5V pin. No crowbar on the board. Overvoltage is prevented by harness and connector discipline, and the residual risk is recorded | [F]; settles the open input-protection decision as option 1 (needs user approval) |
| 4 | 3.3 V: the C3 regulator is the default. The optional peripheral regulator (J9) and its mutually exclusive selector (JP3) are retained, with the partial-power paths addressed (section 4.3) | [F] |
| 5 | Pump field I/O: optocoupler architecture proposed. Values, optocoupler grade and connector pin order are frozen only after the actual starter/interface circuit is defined. Whether the optocouplers earn their cost depends on that circuit and on supply isolation | [D] 2026-12-06 IO1/IO2 logic outputs, dry contacts to board ground, J15/J16/J17 (conditional) |
| 6 | Warning output on native GPIO2 (active-low), feedback on native GPIO8, expander off the safety path. Reset behaviour is to be demonstrated by scoping the field-side outputs, not assumed | [D] LF-03 and 2026-12-08 (conditional) |
| 7 | EXP_CS moves GPIO2 → GPIO9, with a 10 kΩ pull-up on the MCU side | [D] "EXP_CS on GPIO2" |
| 8 | START/PERMIT pull-downs 47 kΩ → 10 kΩ | [F] |
| 9 | JP1 rows on 5.08 mm pitch | [F] |
| 10 | Connectors: J_PWR (JST-VH 2, side-entry, 5 V only), J_FIELD (JST-XH, side-entry, spare pins between signals; count set by the fault analysis), J_IO (JST-XH 7, remotes), optional J_I2C (JST-XH 4) | [D] connector set |
| 11 | Remote LEDs on GPIO2 and GPIO8 (active-low) via J_IO, with separate button and LED supply pins | [D] basic remote LED profile |
| 12 | Fourth JP6 position: VBAT sense, divider on the switched battery side | [F] |
| 13 | Optional status LED on GPIO9 for the sealed pump receiver | [F] |
| 14 | Series resistors on MCU-driven bus lines, peripheral side (partial-power mitigation) | [F] |
| 15 | Test pads, damp-location measures. JP5 and LED_CTL on GPIO21 unchanged | [F] |
| 16 | Outline about 110 × 80 mm (reference only; the handheld size is set by a full-size print) | [F] |

**Withdrawn from the first draft after review:**
- Removing JP3/J9 (single rail as a requirement change).
- The on-board 7–28 V wide-input converter with its LK1 link.
- The TL431/SCR crowbar.
- The reverse-polarity shunt diode D3.

**Kept unchanged:**
- Identical boards for all roles.
- Super Mini and 7SEMI Ra-02 carrier on gold female headers.
- JP6 T-selector, J18, J3/J14, J6, J10/J13, optional prototype grid.
- JP2 EXT PWR.
- START on GPIO3, PERMIT on GPIO1, IN1 on GPIO20 via JP1, IN2 via JP6.
- All pump-safety rules, the radio regulation and the protocol.

## 3. Board edges and enclosure faces

### 3.1 PCB edge plan

```
            TOP EDGE: LoRa IPEX → antenna lead exits upward
 ┌──────────────────────────────────────────────────────────┐
 │M3            [ J2 Ra-02 carrier, IPEX corner up ]      M3│
 │              C1 C2  TP 3V3/GND                           │
 │USB┤[U1 C3 Super Mini]→ antenna keep-out   JP1 (5.08 mm)  │
 │JP2 TP5V   J3/J14 native breakouts          JP6  JP5      │
 │  J9 JP3   U3 expander (opt)  J4 J5   J_I2C TP SPI/PUMP   │
 │ POWER: F1 D2 C_bulk              ┆  FIELD: optocouplers  │
 │M3 J_PWR            J_IO          ┆          J_FIELD    M3│
 └──────────────────────────────────────────────────────────┘
          BOTTOM EDGE: every cable leaves downward (side-entry)
```

**USB (required for the switch unit).**
- U1's USB-C receptacle face is flush with the left edge (0 to +0.5 mm beyond it). Rev 0.4 has it about 5.7 mm inboard.
- With U1 on female headers, the receptacle centre sits about 11 mm above the board, so the plug overmold clears the PCB.
- Size the wall opening around the actual plug body and wall thickness (fit-check print).
- The pump box may stay sealed; the board supports an opening either way.

**C3 antenna end:** points inward, over a keep-out with no tracks, vias or pour on either layer.

**LoRa:** carrier at top centre, IPEX at the top edge, continuous ground under the carrier, C1/C2 at its supply pins.

**Bottom edge:**
- J_PWR (left), J_IO (centre, remotes), J_FIELD (right).
- All side-entry. Heights *unverified*: confirm in the fit-check print with mated plugs, the pigtail and gland nuts.

**Field/logic separation:** at least 2.5 mm between field-side and logic copper, with a silkscreen line. This is functional separation only, and it exists only if the board supply is isolated from the field supply (section 6.1).

### 3.2 Enclosure faces

| Face | Pump receiver (damp location, sealed) | Starter / interface box (electrician) | Portable switch |
|---|---|---|---|
| Top | SMA bulkhead with O-ring and IPEX pigtail, vertical whip; or an internal antenna in a plastic box | — | SMA whip or helical, above the hand grip |
| Bottom | Glands for the 5 V and field cables; breather vent | Field and 5 V cables to LoRaFlex; starter wiring | Charging USB-C (charger module); charge-LED light pipe |
| Front | Power LED and optional status LED through a light pipe or window | Maintained LOCAL/REMOTE DPDT toggle, local controls, warning sounder and beacon | START, STOP, LEDs; optional display |
| Side | No opening; service USB used with the lid open | — | Service USB-C (Super Mini) with a cover; power switch |
| Back | Mounting ears or tray | DIN rail | Screwed battery compartment |

**Interface box contents:**
- Default-OFF drivers and interposing relays (the "relay outputs").
- Independent 30-minute runtime backstop.
- 12/24 V DC field supply.
- The pump receiver's 5 V supply: preferably an isolated DC-DC converter, on a connector family distinct from every 12/24 V connector.
- Sounder driver and its current-feedback optocoupler.

No relay coil, motor or mains current enters the LoRaFlex PCB or box.

**LOCAL/REMOTE toggle:**
- Its interlock pole may switch 230 VAC starter control, so it belongs on the interface/starter enclosure.
- Only the sense pole reaches LoRaFlex (IN1).
- The hard-wired LOCAL inhibit stays independent of LoRaFlex.

## 4. Power

### 4.1 Power tree (regulated 5 V only)

```
J_PWR (VH-2, 5 V only) ─ F1 ─ D2 1N5822 (series: reverse polarity, blocks USB VBUS) ─ C_bulk ─ JP2 EXT PWR ─┐
USB-C on module (VBUS) ──────────────────────────────────────────────────────────────────────── SYS5V = 5V pin
SYS5V ─ module: BAT60J → VSYS → ME6211 → MCU3V3 ──┐
SYS5V ─ J9 optional regulator (IN, GND, OUT) → EXT3V3 ┤ JP3 selects exactly one → SYS3V3 (radio, expander, peripherals)
SYS5V ─ J10/J13 5 V breakouts (external modules within budget; never relay coils)
```

**Input chain:**
- D2 in series replaces the Rev 0.4 diode function. A reversed input is blocked (place the polarised bulk capacitor after D2).
- USB VBUS cannot reach the input harness through D2.
- D2 does **not** stop board power reaching a connected computer (section 4.4).

**Overvoltage (decision option 1):** no clamp on the board.
- 12/24 V is never presented on a VH-2 plug anywhere in the system.
- The 5 V harness is dedicated and labelled.
- The 5 V source is a regulated, preferably isolated, converter or adapter.
- Residual risk: deliberate or wrong wiring of 12/24 V into the 5 V harness destroys the modules. Record it in `DECISIONS.md` if accepted.

**Not adopted:**
- On-board wide input: same plug for incompatible voltages, and the converters need ≥ 8 V at their pins.
- Crowbar: no demonstrated fault envelope; foldback supplies can defeat SCR latching.
- If an on-board wide input is ever wanted, it needs a mechanically incompatible inlet and a specified supported range at that inlet.

### 4.2 Load budget

3.3 V loads, worst case from the Ai-Thinker maximum, design guidance not measurements:

| Profile | Continuous | Peak, Wi-Fi off | Wi-Fi maintenance peak (LoRa idle) |
|---|---|---|---|
| Pump receiver | ≈ 55 mA | ≈ 175 mA (TX 105 + output LEDs) | ~360 mA |
| Remote (USB) | ~50 mA | ~150 mA | ~360 mA |
| Battery switch | sleep: see 4.6 | ~150 mA | not on battery |
| Sensor node | 50 mA + sensor | ~150 + sensor (≤ 50) mA | ~360 mA |
| Communicator | + display ~25 mA | ~200 mA; audio fed from 5 V via J10 | ~385 mA |

These figures are guidance. Subtracting them from the ME6211's nominal 500 mA gives no guaranteed headroom; section 4.3 defines what is measured.

### 4.3 3.3 V supply: default, option and partial-power mitigations

**Default (all basic profiles):** JP3 1–2. The C3 module regulator powers the peripherals. Wi-Fi/BLE runs only in a maintenance mode:
- radio in standby or sleep;
- START, PERMIT and WARN forced off;
- reduced Wi-Fi transmit power.

**Option, retained:** J9 regulator with JP3 2–3 powers the peripherals.
- The module regulator then carries only the C3, giving its full capacity to Wi-Fi.
- Use it for profiles that need Wi-Fi concurrent with LoRa, or heavy expansion loads, or if measurements show inadequate margin on the default.
- J9 is fed from SYS5V, the same source as the module, so both rails come up from one supply.

**Partial-power paths addressed:**
1. **JP3:** always exactly one shunt, captive. Silkscreen "fit one".
2. **Bus series resistors:** provisionally 470 Ω on each MCU-driven line (SCK, MOSI, RCS, RRST, ECS), on the peripheral side of JP1. They add about 7 ns at 15 pF; set SPI ≤ 4 MHz until measured.
   - They **limit** injection but do not resolve partial powering. About 6 mA per driven line, several lines at once, can still raise an unpowered rail.
   - MISO can drive in the opposite direction, from a powered peripheral into an unpowered MCU, during unequal rail ramps.
   - The first radio-ID read already drives the bus.
   - Before fixing the value: check the allowable injection current for each selected device (SX1278, MCP23S17, C3) and the aggregate for all lines, then size the resistors or change the design.
3. **Pull-up rails:**
   - Peripheral-side pull-ups (RCS, RRST, ECS, EXP_RST) go to SYS3V3.
   - MCU-side strap pull-ups (GPIO2, GPIO8, GPIO9) go to MCU3V3.
   - The one remaining rail-to-rail path is MCU3V3–10 kΩ–GPIO9–ECS shunt–R4 10 kΩ–SYS3V3. It is 20 kΩ, at most about 0.17 mA into a dead rail, and is documented.
4. **Firmware:** probe the radio's RegVersion register (expect 0x12) before bus traffic, and refuse to enable peripherals on failure (existing rule).
5. **Bench:**
   - Power-up, power-down and brownout in both JP3 positions, with JP3 missing, and in both rail ramp orders.
   - Scope the bus lines and both rails, and measure the voltage on the rail that should be off.
   - Qualify the first SPI transaction (radio-ID read) under these conditions.

**Measurements that decide adequacy** (one capture is not enough):
- J2 3V3 at minimum input voltage, in a hot enclosure, at the worst supported expansion load.
- LoRa TX at the legal cap and at +17 dBm.
- Wi-Fi maintenance on USB power.
- At least three modules from the purchased batch, with the regulator identified on each.

### 4.4 USB backfeed

On the documented Super Mini, the 5V pin and the receptacle VBUS are one conductor, and D+, D− and EN are not on the headers.

**Why this stays manual:**
- A separate board service port cannot reach the C3's native USB.
- Separate access to host VBUS would require a USB-UART bridge on GPIO20/21 without automatic boot control, or a module modification.
- Neither is proposed.

**Rules:**
- **Pump receiver:** service with the lid open. Physically remove JP2 (or unplug J_PWR) before connecting USB.
- **Battery switch:** the power switch sits between the battery/charger output and the boost **input**. A non-synchronous boost disabled through its enable pin still passes battery voltage to its output, so the switch must be on the input. D2 stops USB VBUS from back-driving the boost output. Verify that OFF removes boost output with the charging cable attached.
- **Never characterise backfeed with a computer.** Use a USB-C breakout feeding a resistive load and an ammeter, with the **board supply** current-limited. Measure reverse current with JP2 fitted before any computer is connected.
- Use a second supply as the sink only if its reverse-current or sinking capability is specified. An ordinary bench supply's current limit does not make it a safe sink.

### 4.5 F1 and fault coordination

**What F1 protects:** overload and shorts downstream of J_PWR. There is no crowbar or shunt fault to clear.

**Selection rule:**
- hold current at the measured maximum enclosure temperature ≥ 1.25 × the measured **sustained** load;
- bursts (LoRa TX, Wi-Fi maintenance peaks) checked against the time-current curve, not against hot hold;
- trip time at the source's short-circuit current ≤ the time the harness and D2 survive;
- verify with the actual supply (including foldback or hiccup behaviour), harness and enclosure temperature.

**Candidates:**
- **Bourns MF-R050:** 0.32 A hold at 60 °C (Bourns derating table). Keep it if the measured sustained load is ≤ 0.25 A and bursts sit inside its curve. The first draft wrongly rejected it by comparing a short Wi-Fi peak with continuous hot hold.
- **Bourns MF-R075:** 0.47 A hold at 60 °C (Bourns derating table).
- **1 A time-lag fuse (TR5):** lower resistance, less temperature derating, but must be replaced after a fault.

**Footprint:** pick the exact fuse or holder before layout. The courtyard is drawn from that part. A 5 × 20 mm cartridge holder is longer than 12 mm and needs its own footprint.

### 4.6 Sleep budget (battery switch, 5 V side, excluding the external chain)

| Item | Current |
|---|---|
| C3 deep sleep | 5 µA chip (vendor board figure 43 µA) |
| ME6211 quiescent | ~40 µA *(unverified)* |
| Radio sleep | ~1 µA *(unverified)* |
| Board power LED | 0 (GPIO21 floats, LED off) |
| VBAT divider | on the switched side, ~2 µA while on |
| Module power LED | ~0.5 mA. Remove UR7 (module modification); D1 stays the mandatory power LED |

These are estimates only. Measure at the pack with the complete assembly asleep.

## 5. GPIO allocation

**Rule:** a 10 kΩ external resistor defines each **high-impedance** pin's level, overriding the 45 kΩ internal ones (10 kΩ against an internal pull-up gives 0.6 V; against an internal pull-down, 2.7 V).

It does **not** define behaviour while firmware actively drives a pin, nor while pad hold is active. Firmware must never enable pull-ups or pad hold on GPIO1, GPIO2 or GPIO3. Reset behaviour of the outputs is demonstrated by scoping (section 11).

| GPIO | Pump receiver, no expander | Pump + expander | Remote / battery switch | Sensor / communicator | Bias → idle level | Constraints |
|---|---|---|---|---|---|---|
| 0 | IN2 via JP6 (low = dropout confirmed) | same; expander polled | JP6: VBAT, open, or DIO0 | ADC, VBAT or DIO0 | 10 kΩ peripheral-side pull-up + firmware internal pull-up → high (inhibit) | Wake, ADC1 *(unverified)* |
| 1 | PERMIT output | same | STOP button | button | 10 kΩ pull-down → low | Wake |
| 2 | WARN output, active-low | same | Pump-status LED, active-low | output | 10 kΩ pull-up → high (off) | Strap; pull-up recommended |
| 3 | START output | same | START button | button | 10 kΩ pull-down → low | Wake |
| 4 | RRST via JP1 | same | same | same / ADC | R3 → SYS3V3 high | MTMS |
| 5 | RCS via JP1 | same | same | same | R2 → SYS3V3 high | ADC2 |
| 6 / 7 / 10 | MOSI / MISO / SCK | same | same | same | CS high → bus idle | |
| 8 | WFB input (low = sounder current) | same | Override LED or I²C SDA | I²C SDA | 10 kΩ pull-up + module LED → high | Strap: high needed for download. WFB is off with J_FIELD unplugged (flashing procedure). Check recovery time at strap sampling on the assembly |
| 9 | Optional status LED, active-low | EXP_CS via JP1 | free or I²C SCL | I²C SCL | 10 kΩ MCU-side pull-up + module 10 kΩ → high | BOOT strap: only signals inactive-high at reset; never a field input |
| 20 | IN1 via JP1 (low = REMOTE permitted) | same | free | UART RX / display CS | 10 kΩ peripheral-side pull-up + internal pull-up → high (inhibit) | U0RXD |
| 21 | LED_CTL via JP1 → JP5 | same | same | same | LED off | U0TXD, toggled by the boot ROM; outputs only |

**SX1262 adapter:** BUSY via JP6, DIO1 via J18 or polling. It fits non-pump roles; no reservation is made in the pump receiver (consistent with the accepted decision).

## 6. Field interface (pump receiver)

### 6.1 Gate: define the interface circuit first

The optocoupler values, grade and connector pin order are **not frozen** until the interface box circuit is drawn:
- field supply voltage and tolerance;
- each driver's input type, bias network and guaranteed ON/OFF thresholds;
- the override sense pole, the contactor NC mirror contact and the sounder feedback circuit.

**Do the optocouplers earn their cost?**
- They provide galvanic isolation **only if the board's 5 V supply is isolated from the field supply.** An isolated DC-DC converter or a separate isolated adapter qualifies.
- A shared non-isolated supply joins field and logic grounds even with separate cables.
- Without isolation, they still provide level translation, defined thresholds and 5–10 mA wetting. A simpler non-isolated interface may then be adequate, and that comparison is made after the interface is defined.
- Recommendation: prototype one output channel and one input channel on perfboard against the real interface-box parts before the PCB.

### 6.2 Design method (replaces the first draft's fixed values)

**Optocoupler:**
- Use a ranked part with a specified minimum CTR, for example Sharp PC817X rank B/C or Lite-On LTV-817B/C *(rank tables to be verified)*.
- Design against minimum CTR at the test conditions, derated by 50 % for ageing and temperature, or against the datasheet saturation specification, whichever is lower.
- An unranked PC817 (CTR from 50 %) is not acceptable for frozen values.

**Outputs:**
- Requirement: guaranteed sink current at worst-case GPIO output-high voltage, LED forward voltage, resistor tolerance and derated CTR ≥ 2 × the external driver's guaranteed ON current.
- OFF requirement: optocoupler dark current plus any leakage < the driver's guaranteed OFF current.
- Corrected first-draft arithmetic: 6.5 mA × 50 % = 3.25 mA, not the claimed 4 mA.
- Expect LED drive near 10 mA (about 130 Ω from the GPIO) and a ranked part.
- The collector series resistor and its dissipation under a supply short are recalculated with the chosen driver; the first draft used 1.5 kΩ 0.6 W.

**Inputs:**
- Requirement: LED current at minimum field voltage and maximum contact/wire resistance ≥ the current that gives 2 × the logic-side load at derated CTR.
- The logic-side load includes:
  - the pull-up;
  - the MCU internal pull-up when enabled;
  - on GPIO8, the module's blue LED path (3.3 V through 5.1 kΩ and the LED).
- OFF requirement: a defined threshold (shunt resistor across the LED) so that 100 kΩ damp leakage cannot light it.
- A 22 kΩ logic-side pull-up lowers the needed collector current compared with 10 kΩ. Keep the 10 nF filter.
- The series resistor depends on the field voltage. At 12 V the first draft's 2.2 kΩ ran below the 5 mA test current; expect about 1.5 kΩ at 12 V and about 3.3 kΩ 1 W at 24 V.
- Check resistor power at maximum field voltage.

**WFB:** the external sounder-module optocoupler must source the WFB input current. Check its CTR at the minimum sounder current against the WFB input requirement.

**End-to-end check:** ON and OFF thresholds from GPIO to driver, and from contact to GPIO, over the enclosure temperature range.

**Polarity preserved:** contact closed reads low. An open wire, missing field supply or missing shunt reads high (inhibit or dropout unconfirmed). Independent dropout qualification by the external backstop and the hard-wired LOCAL inhibit are unchanged.

### 6.3 J_FIELD pin order: fault analysis before freezing

**Single-bridge consequences** (inputs are sourced from FIELD+ through a contact; outputs sink to F0V):

| Adjacent pair | Contact open | Contact closed | Verdict |
|---|---|---|---|
| Output – F0V | output asserted | output asserted | **forbidden** |
| Output – output | one command asserts both | same | **forbidden** |
| Output – input | driver input bias can feed the input LED → false "closed" (Codex finding) | FIELD+ into driver input (off) | **forbidden** |
| Input – input | other contact can feed it → false "closed" | same | **forbidden** |
| Input – F0V | reads open | contact shorts FIELD+ to F0V | consequence depends on the field supply and its protection (unknown until the interface is drawn); avoid |
| Any – NC | no effect | no effect | allowed |
| Loss of F0V (wire or pin open) | outputs cannot sink (off); inputs have no return (read open, inhibit) | same | expected safe; verify against the drawn interface, including supply recovery |

**Candidate:** one connector, JST-XH 13-pin side-entry (S13B-XH-A, availability *unverified*). Empty cavities in the plug give the NC positions.

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Signal | START | NC | PERMIT | NC | WARN | NC | IN1 | NC | IN2 | NC | WFB | NC | F0V |

- F0V sits after an unused pin. No signal is adjacent to it, and there is no separate return harness.
- A separate 2-pin F0V connector was rejected: as a 2-pin JST-VH it would mate with J_PWR (second Codex review).
- Bridges across non-adjacent pins (strands, moisture tracking) are reduced but not excluded. Conformal coating stays off the connector, so specify crimp quality and inspection.
- Freeze only after redoing this table against the drawn interface circuit, with contacts both open and closed, and with loss of F0V and field-supply recovery evaluated.

### 6.4 Shielding

- No shield pin on the board.
- Bond a shielded cable's drain at the interface box only.

## 7. Logic connectors (remotes, switch, communicator)

### 7.1 J_IO (JST-XH 7-pin, short in-enclosure harness)

| Pin | Signal | Detail |
|---|---|---|
| 1 | GND | |
| 2 | 3V3_BTN | Through 100 Ω; buttons only |
| 3 | GPIO3 (START) | 1 kΩ series |
| 4 | GPIO1 (STOP) | 1 kΩ series |
| 5 | 3V3_LED | Through 47 Ω; LEDs only |
| 6 | GPIO2 (pump-status LED) | 470 Ω series |
| 7 | GPIO8 (override LED) | 470 Ω series |

**Separate feeds:** the first draft shared one 100 Ω feed. Two LEDs at 2.5 mA dropped 0.5 V, leaving about 2.55 V at a pressed button's GPIO against VIH 2.475 V. With separate feeds a pressed button reads about 2.97 V.

**STOP priority:**
- STOP pressed alone or with START → STOP.
- STOP during a START hold cancels the START.
- Test with both LEDs lit, both buttons pressed, and on wake from sleep.

**Pump receiver rule:** J_IO and its resistors are not fitted on pump receivers, so there is no path from a stray harness to START or PERMIT.

### 7.2 J_I2C (optional JST-XH 4-pin)

- Pinout: GND, 3V3, SCL (GPIO9), SDA (GPIO8).
- Use: optional display on the switch unit or communicator.
- Excludes the GPIO8 override LED and EXP_CS.

## 8. Portable rechargeable switch

### 8.1 Power chain (external to the PCB)

```
protected pack ─ charger (USB-C, bottom face) ─ power switch ─┬─ VBAT divider (switched side) → VBAT header → JP6 → GPIO0
                                                              └─ 5 V boost (input switched) → J_PWR → F1 → D2 → JP2 → 5V pin
```

**Charger choice follows one requirement: must STOP work while the unit is on its charging cable?**
- **Yes (recommended):** BQ24074-class power-path charger plus a separately qualified low-idle-current 5 V boost.
- **No (unit is switched off while charging):** a TP4056-type charger with protection is acceptable.

**Rules:**
- Two USB ports (charging, service). A single shared port would let the charger be fed from its own boost through the shared VBUS net.
- Avoid power-bank chips with automatic light-load shut-off.
- No cell on the 5V pin; no converter into the 3.3 V pin.
- Remove UR7.
- No charging in sun or heat unless the charger has a thermistor input.
- Tabbed cell in a screwed compartment, away from the antenna.

**VBAT sense:** 1 MΩ/1 MΩ with 100 nF on the **switched** side, so nothing is injected into GPIO0 while the controller is off. Through JP6's fourth position to GPIO0. ADC range at maximum attenuation is *unverified*.
- With a BQ24074-class charger the switched divider follows the charger's `OUT`. That can regulate at about 4.4 V while the cell is still charging, so the reading is **not** battery voltage while plugged in.
- Recommended for the LED-only handheld:
  - report battery level only when unplugged;
  - treat a reading above about 4.25 V as "external power present" and show it as **USB power**, not "charging": the cell may already be full *(threshold to verify on the chosen module)*;
  - showing "charging" or "charged" needs the charger's status output on a free GPIO; not proposed for the LED-only handheld;
  - STOP stays available while charging.
- The alternative, sensing the protected pack through a separately switched measurement path, is not proposed.
- With a TP4056-type charger the switched side is the battery itself, so the reading is valid, but it is still raised during charging.

### 8.2 Controls and behaviour

- **START:** recessed or guarded, acts after a 1 s hold.
- **STOP:** large, red, findable by feel, acts on press, has priority. Both buttons wake from deep sleep.
- **LEDs:** pump status (confirmed / pending / stale) and override. A 0.96" OLED on J_I2C is optional; it replaces the override LED.
- **Sequence:**
  1. On a button press, wake and transmit.
  2. Wait for the ACK and confirmed status (including retries).
  3. Show the result briefly.
  4. Sleep.
  - Later views show stale status.

### 8.3 Runtime

The first-draft table (about 1 year with a 50 µA boost, about 4 months with a 500 µA boost, 2000 mAh) is an estimate only. Measure at the pack:
- the complete assembly asleep;
- a real START and STOP cycle, including retries, adaptive power escalation and the wait for confirmed status.

Choose the pack after these measurements.

### 8.4 Mechanics and range

- Print the handheld at full size (about 125 × 95 × 35 mm plus antenna) with the real pack, plugs and buttons before accepting the outline.
- Check that it is held naturally, that STOP is reachable by feel, and that the hand neither covers the antenna nor presses START.
- Range and STOP-delivery test held in the hand at the site. An antenna change means recalculating the cap in `radio_config.py`.

## 9. Jumpers and population profiles

**Jumpers:**
- **JP1:** 2 × 8 on 5.08 mm row pitch. Rows: SCK, MOSI, MISO, RCS, RRST, ECS, LED, IN1.
- **JP6:** four positions around GPIO0: DIO0/BUSY, INTA, IN2, VBAT.
- **JP3:** 1–2 MCU / 2–3 EXT, exactly one shunt.
- **JP5:** 1–2 always on / 2–3 LED_CTL.
- **JP2:** EXT PWR.

| Role | JP1 | JP6 | JP3 | JP5 | JP2 | Optional parts |
|---|---|---|---|---|---|---|
| Pump receiver | all except ECS | IN2 | 1–2 | 1–2 | fitted; removed for service USB | F1, D2, J_PWR, field interface (after section 6 gate), J_FIELD, optional GPIO9 LED. Not: U3, J_IO, J_I2C, J9 |
| Pump receiver + expander | all | IN2 | 1–2 | 1–2 | same | + U3, C3, R4, R5, J4/J5 |
| Remote (USB) | all except ECS, IN1 | open or DIO0 | 1–2 | 2–3 | not fitted | J_IO with resistors |
| Battery switch | all except ECS, IN1 | VBAT | 1–2 | 2–3 | fitted (power switch off before USB) | F1, D2, J_PWR, VBAT header and divider, J_IO, optional J_I2C; module UR7 removed |
| Wi-Fi-concurrent or heavy expansion | as role | as role | 2–3 | as role | as role | + J9 regulator, C4 |
| Sensor node | as remote; RRST open if GPIO4 is ADC | open, VBAT or DIO0 | 1–2 | 2–3 | as source needs | sensor on native headers |
| Communicator | all except ECS, IN1 | DIO0 | 1–2 or 2–3 | as needed | as source needs | J_I2C or SPI display (CS on GPIO20) |

**First build:**
- 10 bare boards.
- 2 USB/battery switch units.
- Pump receivers only after the field-interface prototype passes.
- No expander, J9, prototype grid parts.

## 10. Parts (through-hole; confirm stock in India; add datasheets to `datasheet/`)

| Function | Part | Notes |
|---|---|---|
| MCU / radio | ESP32-C3 Super Mini; 7SEMI Ra-02 SX1278 carrier | Gold-flash 1×8 female headers |
| F1 | MF-R075 class PTC, or 1 A time-lag TR5 / 5 × 20 mm fuse | Choose per section 4.5 |
| D2 | 1N5822 | Series |
| Optional 3.3 V regulator (J9) | Regulator module or TO-220 with IN/GND/OUT verified | Rev 0.4 rule: never insert LD1117/AMS1117/MCP1700 by assumed pinout |
| Optocouplers | Ranked PC817X / LTV-817 (grade per section 6.2) | Gold machined-pin sockets |
| Expander (optional) | MCP23S17-E/SP | 28-pin machined socket |
| Connectors | S2P-VH (5 V), S13B-XH-A (field, candidate, per 6.3), S7B-XH-A (IO), S4B-XH-A (I²C) | Side-entry; no other 2-pin VH anywhere on the board |
| Interface box (external) | Isolated 5 V DC-DC (for example a 2 W 24→5 V module, *unverified*), default-OFF drivers, backstop | Electrician's design |
| Battery switch (external) | Tabbed 18650 + protection, BQ24074-class or TP4056 charger, measured low-idle-current boost, switch | Per section 8.1 |

## 11. Risks, bench tests and compatibility

### 11.1 Risks

1. Field-interface thresholds and pin order depend on an interface circuit not yet drawn.
2. A shared non-isolated supply removes the isolation benefit.
3. Wrong-voltage connection to the 5 V harness (residual risk of option 1).
4. Module regulator margin under worst-case load (decided by measurement, J9 fallback).
5. GPIO8/GPIO9 strap recovery under every reset type and with WFB low.
6. Boost behaviour and idle current, and charger behaviour while operating.
7. Side-entry connector and plug heights.

### 11.2 Bench tests (none run)

**Field interface prototype:**
- One output and one input channel against the real driver and contacts.
- ON/OFF thresholds at minimum and maximum field voltage and at temperature extremes.
- Leakage threshold.
- Every adjacent-pin bridge in the final pin order, with contacts open and closed.

**Reset behaviour (scope the field-side START, PERMIT and WARN):**
- Power-on, brownout, watchdog, software reset, BOOT, flashing.
- Reset during an active warning.
- Reset during an expander transaction.
- GPIO8/GPIO9 at strap sampling, including WFB held low.

**Warning:**
- Verified OFF state, fresh five-second pulsed warning, feedback on every phase, immediate STOP on receipt (`PUMP_SAFETY.md`).

**Power:**
- Measurements in section 4.3.
- Partial-power tests in both JP3 positions.
- F1 hold and trip with the actual supply, harness and enclosure temperature.
- Reversed input.
- Backfeed with the current-limited fixture only.

**Battery switch:**
- Sleep current at the pack.
- Real command cycles.
- STOP while charging (if required).
- Boost OFF with the charging cable attached.
- VBAT accuracy.
- STOP priority with both LEDs lit and both buttons pressed.
- Hand-held range at the site.

**Mechanical:**
- Fit-check prints of both enclosures with real plugs, pigtail, gland nuts, pack and buttons.

### 11.3 Compatibility

**Firmware:**
- `board_config` changes: WARN on GPIO2 (active-low), WFB on GPIO8, EXP_CS on GPIO9, VBAT ADC on GPIO0, optional GPIO9 LED.
- JP3 is retained.
- Unchanged: START, PERMIT, IN1, IN2, LED_CTL and their polarity.
- Pump firmware moves the warning to native pins. No pull-ups and no pad hold on GPIO1, GPIO2 or GPIO3.
- Remote: LEDs on GPIO2/GPIO8, START hold, STOP priority.
- `validate_pinmap.py` and `validate_source.py` need updating.
- Protocol unaffected.

**Harness:**
- The J15/J16/J17 harness becomes obsolete.
- Contacts switch FIELD+.
- The interface box provides a 5 V supply on a distinct connector.
- J_PWR keeps the J8 pin order and stays 5 V.

## 12. Open questions for the user (recommendation first)

1. **Q1 — interface circuit (a site fact, needed first):** it sets the field interface and whether optocouplers are justified. Evidence to collect:
   - the starter wiring diagram;
   - contactor and auxiliary-block part numbers;
   - the coil voltage marking, including AC or DC;
   - the field supply and driver model, if they already exist.
   - If the interface box is not yet designed, record its supply and drivers as **design choices**, distinct from site facts. Do not select the optocouplers around an assumed 24 V installation.
2. **Q2 — 5 V input protection:** accept option 1 (no on-board clamp; 5 V only on dedicated VH-2 harnesses; 12/24 V never on VH-2; residual risk recorded)? **Yes.**
3. **Q3 — pump receiver 5 V source:** isolated DC-DC in the interface box, or a separate isolated adapter? **Isolated DC-DC**, if the optocouplers are kept.
4. **Q4 — 3.3 V supply:** keep J9/JP3 as an option with the partial-power mitigations (section 4.3)? **Yes** (the first draft's removal is withdrawn).
5. **Q5 — warning:** native, active-low WARN with the expander off the safety path, conditional on the reset scope tests? **Yes.** [D]
6. **Q6 — pump box:** stays sealed, service with the lid open and JP2 removed? **Yes.** The board still supports a USB opening (required for the switch).
7. **Q7 — LOCAL/REMOTE toggle and sounder location:** **interface box**.
8. **Q8 — switch unit while charging:** must STOP work on the charging cable? **Yes**, so a power-path charger.
9. **Q9 — small additions:** JP6 VBAT position, J_I2C, GPIO9 status LED? **Yes**, optional population.
10. **Q10 — START on the handheld:** recessed or guarded with a 1 s hold, STOP priority? **Yes.**
11. **Q11 — receiver cable entry:** glands for the first build? **Yes.**

## 13. Response to the Codex review

| # | Finding | Disposition |
|---|---|---|
| 1 | Adjacent field-pin bridges can falsely confirm a condition (START–IN2 with the contact open); IN1 beside F0V shorts the field supply | **Accepted.** First-draft pin order withdrawn. Fault table and a candidate with NC separators and a separate F0V connector are in 6.3; freeze after the interface is drawn |
| 2 | Same plug can apply 24 V to a 5 V assembly; the 5 V converters need ≥ 8 V | **Accepted.** On-board wide input and LK1 withdrawn. The board stays 5 V; conversion lives in the interface box on a distinct connector. The first draft's 7 V minimum was wrong |
| 3 | The backfeed test can expose a computer; an automatic scheme needs separate host VBUS access; OFF must disconnect the boost | **Accepted, with one disagreement.** Fixture-only test, physical JP2 removal, switch on the boost input (4.4). A separate service interface is not practical: the Super Mini does not expose D+, D− or EN on its headers |
| 4 | No demonstrated fault envelope; MF-R050 derates to 0.32 A at 60 °C; foldback defeats the SCR | **Accepted.** Crowbar and shunt diode withdrawn; F1 selection rule and qualification in 4.5 |
| 5 | Optocoupler margins not established (3.25 mA vs the claimed 4 mA; 12 V below the test current; WFB sourcing; GPIO8 LED load; shared supply joins grounds) | **Accepted.** Method, ranked part, end-to-end check and isolation condition in 6.1–6.2. Values unfrozen |
| 6 | "Any reset silences WARN" premature; WFB low plus BOOT blocks download; strap recovery | **Accepted.** The claim is now a test (11.2). The flashing procedure (J_FIELD unplugged) keeps WFB high, but recovery is still verified on the assembly |
| 7 | One capture is insufficient to delete the optional regulator; removal is a versatility requirement change | **Accepted.** J9/JP3 retained with partial-power mitigations and a broader measurement set (4.3) |
| — | Charger choice depends on STOP while charging; divider on the switched side; shared LED/button feed; print the handheld full size | **Accepted** (8.1, 7.1, 8.4) |
| — | Rev 0.5 recommendation: adopt the mechanical layout, keep the 5 V board and optional regulator, prototype charger and field interface separately | **Agreed.** The interface definition (Q1) is the next step |

### 13.1 Second Codex review

Outcome: proceed with the enclosure fit-check and the 5 V board layout study, and keep the pump field interface open until Q1 is answered.

| Priority | Finding | Disposition |
|---|---|---|
| High | A 2-pin JST-VH F0V connector would mate with J_PWR; the fault table assumed a field-supply short always trips and inhibits | **Accepted.** One 13-pin field connector with F0V after an unused pin; supply-short consequence and loss of F0V to be evaluated against the drawn interface (6.3) |
| High | 470 Ω limits injection but leaves partial powering unresolved (several lines, MISO in the opposite direction, first SPI read) | **Accepted.** Value provisional; per-device and aggregate injection check; missing-JP3 and ramp-order tests with the off-rail voltage measured and the first transaction qualified (4.3) |
| Medium | Fuse footprint cannot take a 5 × 20 mm holder; MF-R050 wrongly rejected on a peak; MF-R075 hot hold is 0.47 A at 60 °C | **Accepted.** Exact fuse chosen before layout; sustained load against hot hold, bursts against the curve (4.5) |
| Medium | VBAT reads the BQ24074 `OUT` (about 4.4 V) while plugged in | **Accepted.** Battery level reported only when unplugged (8.1) |
| Medium | An ordinary bench supply is not a safe sink in the backfeed fixture | **Accepted.** Resistive USB breakout with the board supply current-limited; a sink supply only if its sinking capability is specified (4.4) |
| — | Service USB: use the Super Mini receptacle; a second service interface adds little | **Agreed** |
| Follow-up | Above 4.25 V means external power, not necessarily charging; the cell may be full | **Accepted.** Indicated as "USB power"; "charging" only from the charger's status signal (8.1) |

Codex confirmed that all five findings are addressed at the proposal stage. Agreed next steps: enclosure fit-check prints and the 5 V layout study. The pump field connector and optocoupler values stay provisional until Q1 is answered from site evidence.
