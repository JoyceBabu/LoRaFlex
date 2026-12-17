"""LoRaFlex Rev 0.5 design data: the single source for the generated schematic and the PCB nets.

Each part: ref, value, footprint (project library LoRaFlex.pretty), population, description and
pins {pin number: net}. A net of None is an unconnected pin (no-connect flag). Sources:
docs/proposals/BOARD_REDESIGN.md (approved 2026-12-11, section 6 as logic-level field I/O) and the
Rev 0.4 circuits it keeps. Pin numbering of the modules follows firmware/validate_pinmap.py.
"""

REV = '0.5'
TITLE = 'LoRaFlex'

R_FP = 'LoRaFlex:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'
C_FP = 'LoRaFlex:C_Disc_D5.0mm_W2.5mm_P5.00mm'
CP5_FP = 'LoRaFlex:CP_Radial_D5.0mm_P2.50mm'
TP_FP = 'LoRaFlex:TestPoint_THTPad_D2.0mm_Drill1.0mm'


def hdr(n):
    return 'LoRaFlex:PinHeader_1x%02d_P2.54mm_Vertical' % n


PARTS = []


def part(ref, value, fp, pins, desc='', pop='Base', names=None):
    PARTS.append(dict(ref=ref, value=value, fp=fp, pins={str(k): v for k, v in pins.items()},
                      desc=desc, pop=pop, names={str(k): v for k, v in (names or {}).items()}))


def seq(nets):
    return {i + 1: n for i, n in enumerate(nets)}


def R(ref, value, a, b, desc, pop='Base'):
    part(ref, value, R_FP, {1: a, 2: b}, desc, pop)


def C(ref, value, a, b, desc, pop='Base'):
    part(ref, value, C_FP, {1: a, 2: b}, desc, pop)


_tp = [0]


def TP(name, net, desc):
    _tp[0] += 1
    part('TP%d' % _tp[0], name, TP_FP, {1: net}, desc, 'Base')


# ---- Modules -------------------------------------------------------------------------------------
U1_NETS = ['GPIO5', 'GPIO6', 'GPIO7', 'GPIO8', 'GPIO9', 'GPIO10', 'GPIO20', 'GPIO21',
           'MCU5V', 'GND', 'MCU3V3', 'GPIO4', 'GPIO3', 'GPIO2', 'GPIO1', 'GPIO0']
part('U1', 'ESP32-C3 Super Mini', 'LoRaFlex:ESP32-C3_SuperMini_Socket_2x8_P2.54mm_Row15.24mm', seq(U1_NETS),
     'Two 1x8 gold-flash female headers; USB-C face flush with the left edge; antenna end over the keep-out',
     names=seq(['GPIO5', 'GPIO6', 'GPIO7', 'GPIO8', 'GPIO9', 'GPIO10', 'GPIO20', 'GPIO21',
                '5V', 'GND', '3V3', 'GPIO4', 'GPIO3', 'GPIO2', 'GPIO1', 'GPIO0']))
part('J2', '7SEMI Ra-02 carrier', 'LoRaFlex:Ra-02_Breakout_Socket_2x8_P2.54mm_Row25.4mm',
     seq(['GND', 'GND', 'SYS3V3', 'RAD_RST', 'RAD_DIO0', 'RAD_DIO1', None, None,
          'GND', None, None, 'SPI_SCK', 'SPI_MISO', 'SPI_MOSI', 'RAD_CS', 'GND']),
     'Two 1x8 gold-flash female headers; Ai-Thinker pin numbers; IPEX corner toward the top edge',
     names=seq(['GND', 'GND', '3V3', 'RST', 'DIO0', 'DIO1', 'DIO2', 'DIO3',
                'GND', 'DIO4', 'DIO5', 'SCK', 'MISO', 'MOSI', 'NSS', 'GND']))
C('C1', '100nF', 'SYS3V3', 'GND', 'Radio bypass, at the J2 3V3/GND pins')
part('C2', '100uF 10V', CP5_FP, {1: 'SYS3V3', 2: 'GND'}, 'Radio bulk, beside J2; pin 1 positive')
R('R2', '10k', 'SYS3V3', 'RAD_CS', 'RAD_CS pull-up (radio deselected when the RCS row is open)')
R('R3', '10k', 'SYS3V3', 'RAD_RST', 'RAD_RST pull-up')
part('J18', 'DIO1', hdr(2), {1: 'RAD_DIO1', 2: 'GND'}, 'Radio DIO1 for remapping by fly-wire', 'Optional')
part('J6', 'SPI', hdr(5), seq(['GND', 'SYS3V3', 'SPI_SCK', 'SPI_MOSI', 'SPI_MISO']), 'SPI breakout (no chip select)')

# ---- Signal mapping: JP1 rows (odd MCU side, even peripheral side) and bus series resistors --------
JP1_ROWS = [('GPIO10', 'SCK_J'), ('GPIO6', 'MOSI_J'), ('GPIO7', 'SPI_MISO'), ('GPIO5', 'RCS_J'),
            ('GPIO4', 'RRST_J'), ('GPIO9', 'ECS_J'), ('GPIO21', 'LED_CTL'), ('GPIO20', 'IN1')]
jp1 = {}
for i, (m, p) in enumerate(JP1_ROWS):
    jp1[2 * i + 1], jp1[2 * i + 2] = m, p
part('JP1', 'Signal mapping', 'LoRaFlex:JP1_2x8_P2.54mm_Row5.08mm', jp1,
     '8 rows of 1x2 on 5.08 mm pitch + 8 shunts; rows SCK, MOSI, MISO, RCS, RRST, ECS, LED, IN1',
     names={str(2 * i + 1): ['SCK', 'MOSI', 'MISO', 'RCS', 'RRST', 'ECS', 'LED', 'IN1'][i] + '_M' for i in range(8)} |
           {str(2 * i + 2): ['SCK', 'MOSI', 'MISO', 'RCS', 'RRST', 'ECS', 'LED', 'IN1'][i] + '_P' for i in range(8)})
R('R15', '470', 'SCK_J', 'SPI_SCK', 'SCK series, peripheral side of JP1 (partial-power limit)')
R('R16', '470', 'MOSI_J', 'SPI_MOSI', 'MOSI series')
R('R17', '470', 'RCS_J', 'RAD_CS', 'RAD_CS series')
R('R18', '470', 'RRST_J', 'RAD_RST', 'RAD_RST series')
R('R19', '470', 'ECS_J', 'EXP_CS', 'EXP_CS series', 'Optional')
part('JP6', 'GPIO0 selector', 'LoRaFlex:GPIO0_TSelector', seq(['GPIO0', 'RAD_DIO0', 'EXP_INTA', 'IN2', 'VBAT_SENSE']),
     'Cross header + 1 shunt: centre GPIO0 to exactly one of DIO0, INTA, IN2, VBAT',
     names=seq(['IO0', 'DIO0', 'INTA', 'IN2', 'VBAT']))

# ---- Native breakouts -------------------------------------------------------------------------------
part('J3', 'Native left', hdr(8), seq(U1_NETS[:8]), 'Mirrors U1 GPIO5-10/20/21 row')
part('J14', 'Native right', hdr(8), seq(['MCU5V', 'GND', 'MCU3V3', 'GPIO4', 'GPIO3', 'GPIO2', 'GPIO1', 'GPIO0']),
     'Mirrors U1 5V/G/3.3/GPIO4-0 row')
part('J10', 'Power breakout', hdr(3), seq(['MCU5V', 'SYS3V3', 'GND']), 'Within budget; never relay coils')
part('J13', 'Proto power', hdr(3), seq(['MCU5V', 'SYS3V3', 'GND']), '', 'Optional')

# ---- Optional expander --------------------------------------------------------------------------------
GPB = ['GPB%d' % i for i in range(8)]
GPA = ['GPA%d' % i for i in range(8)]
part('U3', 'MCP23S17-E/SP', 'LoRaFlex:DIP-28_W7.62mm_Socket',
     seq(GPB + ['SYS3V3', 'GND', 'EXP_CS', 'SPI_SCK', 'SPI_MOSI', 'SPI_MISO', 'GND', 'GND', 'GND',
                'EXP_RST', 'EXP_INTB', 'EXP_INTA'] + GPA),
     'Machined-pin socket; hypothetical for the pump', 'Optional',
     names=seq(GPB + ['VDD', 'VSS', 'CS', 'SCK', 'SI', 'SO', 'A0', 'A1', 'A2', 'RESET', 'INTB', 'INTA'] + GPA))
C('C3', '100nF', 'SYS3V3', 'GND', 'Expander bypass at U3 pins 9/10', 'Optional')
R('R4', '10k', 'SYS3V3', 'EXP_CS', 'EXP_CS pull-up (expander deselected)', 'Optional')
R('R5', '10k', 'SYS3V3', 'EXP_RST', 'EXP_RST pull-up', 'Optional')
part('J4', 'Port B', hdr(10), seq(['SYS3V3', 'GND'] + GPB), '', 'Optional')
part('J5', 'Port A', hdr(10), seq(['SYS3V3', 'GND'] + GPA), '', 'Optional')
part('J11', 'INTB', hdr(2), {1: 'EXP_INTB', 2: 'GND'}, '', 'Optional')

# ---- Power ----------------------------------------------------------------------------------------------
part('J8', 'J_PWR 5V in', 'LoRaFlex:JST_VH_S2P-VH_1x02_P3.96mm_Horizontal', {1: 'EXT5V', 2: 'GND'},
     'JST-VH 2 side-entry, regulated 5 V only (J8 pin order)')
part('F1', 'MF-R090', 'LoRaFlex:Fuse_Radial_P5.08mm_L7.5mm_W3.2mm', {1: 'EXT5V', 2: 'FUSED5V'},
     'Bourns MF-R090 radial PTC (0.9 A hold, 1.8 A trip), soldered; footprint to confirm from its datasheet')
part('D2', '1N5822', 'LoRaFlex:D_DO-201AD_P15.24mm_Horizontal', {1: 'PROT5V', 2: 'FUSED5V'},
     'Series Schottky: reverse polarity, keeps USB VBUS off the input; pin 1 cathode', names={'1': 'K', '2': 'A'})
part('C5', '220uF 25V', 'LoRaFlex:CP_Radial_D8.0mm_P3.50mm', {1: 'PROT5V', 2: 'GND'},
     'Input bulk after D2; pin 1 positive')
part('JP2', 'EXT PWR', hdr(2), {1: 'PROT5V', 2: 'MCU5V'}, 'Remove for USB service')
part('JP3', '3V3 select', hdr(3), seq(['MCU3V3', 'SYS3V3', 'EXT3V3']), 'Exactly one shunt: 1-2 module, 2-3 J9')
part('J9', 'Regulator', 'LoRaFlex:PinSocket_1x03_P2.54mm_Vertical', seq(['MCU5V', 'GND', 'EXT3V3']),
     'IN GND OUT for a regulator module with its own input and output capacitors; verify the module pin order', 'Optional')
TP('TP_5V', 'MCU5V', 'Board 5 V')
TP('TP_5V_GND', 'GND', '')
TP('TP_J2_3V3', 'SYS3V3', 'Radio supply at J2')
TP('TP_J2_GND', 'GND', '')
TP('TP_U3_3V3', 'SYS3V3', '')
TP('TP_U3_GND', 'GND', '')

# ---- Power LED and status lead ---------------------------------------------------------------------------
part('JP5', 'LED mode', hdr(3), seq(['SYS3V3', 'LED_FEED', 'LED_CTL']), '1-2 always on, 2-3 LED_CTL')
R('R1', '2.2k', 'LED_FEED', 'LED_A', 'Power LED')
part('D1', 'Red 3mm RA', 'LoRaFlex:LED_D3.0mm_Horizontal_O1.27mm_Z2.0mm', {1: 'GND', 2: 'LED_A'},
     'Mandatory power LED, right-angle at the left edge; diffused high-efficiency red; pin 1 cathode',
     names={'1': 'K', '2': 'A'})
R('R20', '1k', 'MCU3V3', 'STAT_A', 'Lid status LED anode feed', 'Optional')
part('J24', 'Lid status LED lead', 'LoRaFlex:SolderWire_2pad_P3.81mm', {1: 'STAT_A', 2: 'GPIO9'},
     'Two plated holes 3.81 mm apart for the soldered lid-LED lead: 1 anode, 2 cathode (GPIO9, active low)', 'Optional',
     names={'1': 'A', '2': 'K'})
R('R21', '10k', 'MCU3V3', 'GPIO9', 'GPIO9 strap pull-up: fit only if the Super Mini lacks UR6', 'Optional')
R('R22', '10k', 'MCU3V3', 'GPIO8', 'GPIO8 strap pull-up (WFB)')
R('R12', '10k', 'GPIO2', 'MCU3V3', 'GPIO2 strap pull-up (WARN off)')
R('R10', '10k', 'GPIO3', 'GND', 'START default-off pull-down')
R('R11', '10k', 'GPIO1', 'GND', 'PERMIT default-off pull-down')

# ---- Field interface (pump receiver), section 6 ----------------------------------------------------------------
R('R8', '220', 'GPIO3', 'START', 'START output series', 'Optional')
R('R9', '220', 'GPIO1', 'PERMIT', 'PERMIT output series', 'Optional')
R('R23', '220', 'GPIO2', 'WARN', 'WARN output series (active low)', 'Optional')
R('R7', '1k', 'IN1', 'IN1_C', 'IN1 contact series', 'Optional')
R('R6', '4.7k', 'MCU3V3', 'IN1', 'IN1 pull-up', 'Optional')
C('C6', '100nF', 'IN1', 'GND', 'IN1 filter', 'Optional')
R('R14', '1k', 'IN2', 'IN2_C', 'IN2 contact series', 'Optional')
R('R13', '4.7k', 'MCU3V3', 'IN2', 'IN2 pull-up', 'Optional')
C('C7', '100nF', 'IN2', 'GND', 'IN2 filter', 'Optional')
R('R24', '1k', 'GPIO8', 'WFB_C', 'WFB contact series', 'Optional')
# Outputs on the 8-pin, inputs on the 7-pin: XH shrouds are not size-keyed, and only a smaller plug can be forced
# into a larger header, so the relay-module plug can never land on the input pull-ups (DECISIONS 2026-12-12).
part('J20', 'J_FIELD_OUT', 'LoRaFlex:JST_XH_S8B-XH-A_1x08_P2.50mm_Horizontal',
     seq(['START', None, 'PERMIT', None, 'WARN', None, 'GND', None]),
     'JST-XH 8 side-entry, field outputs to the relay module; NC between signals (section 6.3)', 'Optional',
     names=seq(['START', 'NC', 'PERMIT', 'NC', 'WARN', 'NC', 'GND', 'NC']))
part('J25', 'J_FIELD_IN', 'LoRaFlex:JST_XH_S7B-XH-A_1x07_P2.50mm_Horizontal',
     seq(['IN1_C', None, 'IN2_C', None, 'WFB_C', None, 'GND']),
     'JST-XH 7 side-entry, dry-contact field inputs; NC between signals (section 6.3)', 'Optional',
     names=seq(['IN1', 'NC', 'IN2', 'NC', 'WFB', 'NC', 'GND']))
for n in ('START', 'PERMIT', 'WARN', 'WFB_C', 'IN1_C', 'IN2_C'):
    TP('TP_' + n.replace('_C', ''), n, 'Field signal')
TP('TP_FIELD_GND', 'GND', '')

# ---- Logic connectors (remotes, handheld) -------------------------------------------------------------------------
part('J21', 'J_IO', 'LoRaFlex:JST_XH_S7B-XH-A_1x07_P2.50mm_Horizontal',
     seq(['GND', 'BTN3V3', 'BTN_START', 'BTN_STOP', 'LED3V3', 'LED_PS', 'LED_OV']),
     'JST-XH 7 side-entry; not fitted on pump receivers', 'Optional',
     names=seq(['GND', '3V3_BTN', 'START', 'STOP', '3V3_LED', 'PUMP_LED', 'OVR_LED']))
R('R25', '100', 'MCU3V3', 'BTN3V3', 'Button feed', 'Optional')
R('R26', '1k', 'GPIO3', 'BTN_START', 'START button series', 'Optional')
R('R27', '1k', 'GPIO1', 'BTN_STOP', 'STOP button series', 'Optional')
R('R28', '47', 'MCU3V3', 'LED3V3', 'LED feed', 'Optional')
R('R29', '470', 'GPIO2', 'LED_PS', 'Pump-status LED (active low)', 'Optional')
R('R30', '470', 'GPIO8', 'LED_OV', 'Override LED (active low)', 'Optional')
part('J22', 'J_I2C', 'LoRaFlex:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal', seq(['GND', 'SYS3V3', 'GPIO9', 'GPIO8']),
     'JST-XH 4 side-entry; display; excludes the status LED and EXP_CS', 'Optional',
     names=seq(['GND', '3V3', 'SCL', 'SDA']))

# ---- Battery sense (handheld) ---------------------------------------------------------------------------------------
part('J23', 'J_VBAT', hdr(2), {1: 'VBAT', 2: 'GND'}, 'Switched battery side', 'Optional')
R('R31', '1M', 'VBAT', 'VBAT_SENSE', 'VBAT divider top', 'Optional')
R('R32', '1M', 'VBAT_SENSE', 'GND', 'VBAT divider bottom', 'Optional')
C('C8', '100nF', 'VBAT_SENSE', 'GND', 'VBAT divider filter', 'Optional')

# ---- Bus test pads ------------------------------------------------------------------------------------------------------
for n in ('SPI_SCK', 'SPI_MOSI', 'SPI_MISO', 'RAD_CS', 'EXP_CS'):
    TP('TP_' + n.replace('SPI_', ''), n, 'SPI probe')
TP('TP_SPI_GND', 'GND', '')

# ---- Mechanical (no nets) ---------------------------------------------------------------------------------------------------
for i in range(1, 5):
    part('H%d' % i, 'M3', 'LoRaFlex:MountingHole_3.2mm_M3_Local', {}, 'M3 mounting hole')
for i in (1, 2):
    part('H%d' % (i + 4), 'Cable tie', 'LoRaFlex:TieHole_2.0mm', {}, 'Status-lead tie hole', 'Optional')


NON_BOM = ('TestPoint', 'MountingHole', 'TieHole', 'SolderWire')   # bare pads and holes: no BOM line
for _p in PARTS:
    _p['bom'] = not any(k in _p['fp'] for k in NON_BOM)

# ---- Off-board accessories (BOM lines only: no footprint, symbol or net) -----------------------------------------------------
# (ref, value, population, notes). The ref names the board part the accessory mates with.
ACCESSORIES = [
    ('SH1', '2.54 mm shunt x12', 'Base',
     'Gold-flash 2.54 mm shunts: JP1 rows per profile (up to 8), one each on JP2, JP3, JP5 and JP6'),
    ('J8_P', 'JST VHR-2N + 2x SVH-21T-P1.1', 'Base', 'Mating plug for J8; 18-22 AWG crimp contacts'),
    ('J20_P', 'JST XHP-8 + 4x SXH-001T-P0.6', 'Optional',
     'Mating plug for J20 (outputs); contacts for pins 1, 3, 5, 7 only, 22-28 AWG'),
    ('J25_P', 'JST XHP-7 + 4x SXH-001T-P0.6', 'Optional',
     'Mating plug for J25 (inputs); contacts for pins 1, 3, 5, 7 only, 22-28 AWG'),
    ('J21_P', 'JST XHP-7 + 7x SXH-001T-P0.6', 'Optional', 'Mating plug for J21; 22-28 AWG crimp contacts'),
    ('J22_P', 'JST XHP-4 + 4x SXH-001T-P0.6', 'Optional', 'Mating plug for J22; 22-28 AWG crimp contacts'),
    ('ANT1', '433 MHz antenna, SMA male', 'Base',
     'BAT Wireless BW433JWX108-7KJ (datasheet https://datasheet.lcsc.com/datasheet/pdf/a31eb25bd562599e63ee1b58f66a36a6.pdf) or equal; a different antenna needs its gain in '
     'firmware/radio_config.py'),
    ('ANT1_C', 'IPEX1 to SMA female pigtail', 'Base',
     'Radio carrier IPEX to the antenna; true SMA, not RP-SMA; bulkhead thread for an enclosure wall; '
     'receiver 5 cm, handheld 15 cm'),
]


def nets():
    out = {}
    for p in PARTS:
        for pin, n in p['pins'].items():
            if n:
                out.setdefault(n, []).append((p['ref'], pin))
    return out


if __name__ == '__main__':
    n = nets()
    single = {k: v for k, v in n.items() if len(v) < 2}
    print(len(PARTS), 'parts,', len(n), 'nets; single-pin nets:', single)
