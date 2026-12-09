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

# JP1: odd pads MCU side, even pads peripheral side, rows top to bottom.
ROWS = [('GPIO10', 'SPI_SCK'), ('GPIO6', 'SPI_MOSI'), ('GPIO7', 'SPI_MISO'), ('GPIO5', 'RAD_CS'),
        ('GPIO4', 'RAD_RST'), ('GPIO2', 'EXP_CS'), ('GPIO21', 'LED_CTL'), ('GPIO20', 'IN1')]
for row, (gpio, net) in enumerate(ROWS, 1):
    assert_nets('JP1', {2 * row - 1: gpio, 2 * row: net})
    if c.PINS[net] is not None:
        assert f'GPIO{c.PINS[net]}' == gpio, ('Default configuration mismatch', net)
# GPIO0 selector: centre to exactly one source.
assert_nets('JP6', {1: 'GPIO0', 2: 'RAD_DIO0', 3: 'EXP_INTA', 4: 'IN2'})
assert c.GPIO0_SOURCE in (None, 'RAD_DIO0', 'EXP_INTA', 'IN2')
# Dedicated native IO: no jumper path; series resistor, pull-down on the MCU side.
assert_nets('J16', {1: 'GND', 2: 'IO1', 3: 'IO2', 4: 'MCU3V3'})
assert_nets('R8', {1: 'GPIO3', 2: 'IO1'}); assert_nets('R10', {1: 'GPIO3', 2: 'GND'})
assert_nets('R9', {1: 'GPIO1', 2: 'IO2'}); assert_nets('R11', {1: 'GPIO1', 2: 'GND'})
assert (c.IO1_GPIO, c.IO2_GPIO) == (3, 1)
assert not any(k[0] == 'JP1' and v in ('GPIO3', 'GPIO1') for k, v in actual.items()), 'IO GPIO on the jumper bank'
# GPIO2 strap pull-up and expander power.
assert_nets('R12', {1: 'GPIO2', 2: 'MCU3V3'})
assert_nets('R4', {1: 'SYS3V3', 2: 'EXP_CS'}); assert_nets('R5', {1: 'SYS3V3', 2: 'EXP_RST'})
# Conditioned dry-contact inputs.
assert_nets('J15', {1: 'IN1_CONTACT', 2: 'GND'}); assert_nets('R6', {1: 'MCU3V3', 2: 'IN1'})
assert_nets('R7', {1: 'IN1', 2: 'IN1_CONTACT'}); assert_nets('C6', {1: 'IN1', 2: 'GND'})
assert_nets('J17', {1: 'IN2_CONTACT', 2: 'GND', 3: 'GND'}); assert_nets('R13', {1: 'MCU3V3', 2: 'IN2'})
assert_nets('R14', {1: 'IN2', 2: 'IN2_CONTACT'}); assert_nets('C7', {1: 'IN2', 2: 'GND'})
# Power input chain and source selection.
for ref, nets in {'J8': ['EXT5V', 'GND'], 'F1': ['EXT5V', 'FUSED5V'], 'D2': ['PROT5V', 'FUSED5V'],
                  'JP2': ['PROT5V', 'MCU5V'], 'JP3': ['MCU3V3', 'SYS3V3', 'EXT3V3'], 'C5': ['PROT5V', 'GND']}.items():
    seq(ref, nets)
# KiCad diode and LED footprints: pad 1 is the cathode (band / flat / square pad), pad 2 the anode.
assert_nets('D1', {1: 'GND', 2: 'LED_A'}); assert_nets('R1', {1: 'LED_FEED', 2: 'LED_A'})
assert not any(n in ('EXP3V3', 'OVR_IN') for n in actual.values()), 'obsolete net present'

active = [x for x in c.PINS.values() if x is not None] + ([0] if c.GPIO0_SOURCE else [])
assert len(active) == len(set(active)) and c.IO1_GPIO not in active and c.IO2_GPIO not in active
print(f'PASS: {len(actual)} PCB pads match PIN_MAP.csv; module pinouts, 8 jumper rows, GPIO0 selector, '
      'IO port, inputs and power chain match the reference mapping.')
print('PASS: default profile has no duplicate GPIO allocation. Actual shunts and physical modules NOT verified.')
