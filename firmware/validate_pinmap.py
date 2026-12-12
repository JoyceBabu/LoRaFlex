"""Host check of the PCB against PIN_MAP.csv, the reference module pinouts and the firmware defaults.
This checks file data, not PCB continuity, physical jumper state or hardware safety.
Module pinouts below are transcribed from manufacturer documents, independently of the CAD:
  U1  ESP32-C3 Super Mini vendor datasheet (component side, USB up): left GPIO5..21, right 5V..GPIO0.
  J2  Ai-Thinker Ra-01/Ra-02 user manual, Ra-02 pin numbers, on the breakout socket (rows 25.4 mm apart).
  U3  Microchip MCP23S17 SPDIP-28 pinout (DS20001952).
"""
import csv
from pathlib import Path
import board_config as c
from kicad_reader import load_sexpr, pcb_pads

root = Path(__file__).resolve().parents[1]
expected = {(r['Ref'], r['Pin']): r['Net'] for r in csv.DictReader((root / 'PIN_MAP.csv').open())}
actual = pcb_pads(load_sexpr(root / 'LoRaFlex.kicad_pcb'))
assert actual == expected, 'PCB pad/net list differs from PIN_MAP.csv; run firmware/export_pinmap.py and review'


def assert_nets(ref, nets):
    for pin, net in nets.items():
        assert actual[(ref, str(pin))] == net, (ref, pin, actual.get((ref, str(pin))), net)


def seq(ref, nets):
    assert_nets(ref, dict(enumerate(nets, 1)))


# Module pinouts (manufacturer documents).
seq('U1', ['GPIO5', 'GPIO6', 'GPIO7', 'GPIO8', 'GPIO9', 'GPIO10', 'GPIO20', 'GPIO21',
           'MCU5V', 'GND', 'MCU3V3', 'GPIO4', 'GPIO3', 'GPIO2', 'GPIO1', 'GPIO0'])
seq('J2', ['GND', 'GND', 'SYS3V3', 'RAD_RST', 'RAD_DIO0', 'RAD_DIO1', '', '', 'GND', '', '',
           'SPI_SCK', 'SPI_MISO', 'SPI_MOSI', 'RAD_CS', 'GND'])
seq('U3', [f'GPB{i}' for i in range(8)] + ['SYS3V3', 'GND', 'EXP_CS', 'SPI_SCK', 'SPI_MOSI', 'SPI_MISO',
           'GND', 'GND', 'GND', 'EXP_RST', 'EXP_INTB', 'EXP_INTA'] + [f'GPA{i}' for i in range(8)])

# JP1: odd pads MCU side, even pads peripheral side, rows top to bottom. Bus rows continue through
# 470 Ohm series resistors to the shared nets (partial-power limit, proposal 4.3).
ROWS = [('GPIO10', 'SCK_J', 'SPI_SCK', 'R15'), ('GPIO6', 'MOSI_J', 'SPI_MOSI', 'R16'), ('GPIO7', 'SPI_MISO', 'SPI_MISO', None),
        ('GPIO5', 'RCS_J', 'RAD_CS', 'R17'), ('GPIO4', 'RRST_J', 'RAD_RST', 'R18'), ('GPIO9', 'ECS_J', 'EXP_CS', 'R19'),
        ('GPIO21', 'LED_CTL', 'LED_CTL', None), ('GPIO20', 'IN1', 'IN1', None)]
for row, (gpio, pnet, net, res) in enumerate(ROWS, 1):
    assert_nets('JP1', {2 * row - 1: gpio, 2 * row: pnet})
    if res:
        seq(res, [pnet, net])
    if c.PINS[net] is not None:
        assert f'GPIO{c.PINS[net]}' == gpio, ('Default configuration mismatch', net)
# GPIO0 selector: centre to exactly one source.
assert_nets('JP6', {1: 'GPIO0', 2: 'RAD_DIO0', 3: 'EXP_INTA', 4: 'IN2', 5: 'VBAT_SENSE'})
assert c.GPIO0_SOURCE in (None, 'RAD_DIO0', 'EXP_INTA', 'IN2', 'VBAT_SENSE')
# Native IO (no jumper path): default-off pull-downs and the GPIO2/GPIO8 strap pull-ups.
seq('R10', ['GPIO3', 'GND']); seq('R11', ['GPIO1', 'GND'])
seq('R12', ['GPIO2', 'MCU3V3']); seq('R22', ['MCU3V3', 'GPIO8'])
assert (c.IO1_GPIO, c.IO2_GPIO, c.WARN_GPIO, c.WFB_GPIO) == (3, 1, 2, 8)
assert not any(k[0] == 'JP1' and v in ('GPIO3', 'GPIO1', 'GPIO2', 'GPIO8') for k, v in actual.items()), \
    'native IO GPIO on the jumper bank'
# Field interface, NC between every signal (proposal 6.3): logic outputs on the 8-pin J20 (J_FIELD_OUT) and
# dry-contact inputs on the 7-pin J25 (J_FIELD_IN); outputs on the larger header (DECISIONS 2026-12-12).
seq('J20', ['START', '', 'PERMIT', '', 'WARN', '', 'GND', ''])
seq('J25', ['IN1_C', '', 'IN2_C', '', 'WFB_C', '', 'GND'])
seq('R8', ['GPIO3', 'START']); seq('R9', ['GPIO1', 'PERMIT']); seq('R23', ['GPIO2', 'WARN'])
seq('R6', ['MCU3V3', 'IN1']); seq('R7', ['IN1', 'IN1_C']); seq('C6', ['IN1', 'GND'])
seq('R13', ['MCU3V3', 'IN2']); seq('R14', ['IN2', 'IN2_C']); seq('C7', ['IN2', 'GND'])
seq('R24', ['GPIO8', 'WFB_C'])
# Remote / handheld J21 (J_IO) and display J22 (J_I2C).
seq('J21', ['GND', 'BTN3V3', 'BTN_START', 'BTN_STOP', 'LED3V3', 'LED_PS', 'LED_OV'])
seq('R25', ['MCU3V3', 'BTN3V3']); seq('R26', ['GPIO3', 'BTN_START']); seq('R27', ['GPIO1', 'BTN_STOP'])
seq('R28', ['MCU3V3', 'LED3V3']); seq('R29', ['GPIO2', 'LED_PS']); seq('R30', ['GPIO8', 'LED_OV'])
seq('J22', ['GND', 'SYS3V3', 'GPIO9', 'GPIO8'])
# Lid status LED lead (anode fed from MCU3V3, cathode GPIO9) and the optional GPIO9 strap pull-up.
seq('J24', ['STAT_A', 'GPIO9']); seq('R20', ['MCU3V3', 'STAT_A']); seq('R21', ['MCU3V3', 'GPIO9'])
assert c.STATUS_LED_GPIO == 9 and not (c.STATUS_LED_PRESENT and c.EXPANDER_PRESENT)
# Expander pull-ups and battery sense divider on the switched side.
seq('R4', ['SYS3V3', 'EXP_CS']); seq('R5', ['SYS3V3', 'EXP_RST'])
seq('J23', ['VBAT', 'GND']); seq('R31', ['VBAT', 'VBAT_SENSE']); seq('R32', ['VBAT_SENSE', 'GND'])
# Power input chain and source selection.
for ref, nets in {'J8': ['EXT5V', 'GND'], 'F1': ['EXT5V', 'FUSED5V'], 'D2': ['PROT5V', 'FUSED5V'],
                  'JP2': ['PROT5V', 'MCU5V'], 'JP3': ['MCU3V3', 'SYS3V3', 'EXT3V3'], 'C5': ['PROT5V', 'GND'],
                  'J9': ['MCU5V', 'GND', 'EXT3V3']}.items():
    seq(ref, nets)
# KiCad diode and LED footprints: pad 1 is the cathode (band / flat / square pad), pad 2 the anode.
assert_nets('D1', {1: 'GND', 2: 'LED_A'}); assert_nets('R1', {1: 'LED_FEED', 2: 'LED_A'})
assert not any(n in ('EXP3V3', 'OVR_IN', 'IO1', 'IO2', 'IN1_CONTACT', 'IN2_CONTACT') for n in actual.values()), \
    'obsolete net present'

active = [x for x in c.PINS.values() if x is not None] + ([0] if c.GPIO0_SOURCE else [])
native = [c.IO1_GPIO, c.IO2_GPIO, c.WARN_GPIO, c.WFB_GPIO]
assert len(active) == len(set(active)) and not set(native) & set(active)
print(f'PASS: {len(actual)} PCB pads match PIN_MAP.csv; module pinouts, 8 jumper rows with bus series resistors, '
      'GPIO0 selector, native IO, J_FIELD_OUT/IN, J_IO, J_I2C, status lead and power chain match the Rev 0.5 mapping.')
print('PASS: default profile has no duplicate GPIO allocation. Actual shunts and physical modules NOT verified.')
