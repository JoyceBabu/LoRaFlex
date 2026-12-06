"""Host check of the generated layout against firmware defaults and expected wiring.
This checks file data, not PCB continuity, physical jumper state or hardware safety.
"""
import csv
from pathlib import Path
import re
import board_config as c

root=Path(__file__).resolve().parents[1]
expected = { (r['Ref'],r['Pin']):r['Net'] for r in csv.DictReader((root/'PIN_MAP.csv').open()) }
# Read the actual PCB irrespective of KiCad's pretty-print formatting.
from kicad_reader import load_sexpr, pcb_pads
actual = pcb_pads(load_sexpr(root/'LoRaFlex.kicad_pcb'))
assert actual==expected, 'PCB pad/net list differs from CSV'

def assert_net(ref,pin,net):
    assert actual[(ref,str(pin))]==net,(ref,pin,actual.get((ref,str(pin))),net)

# JP1 2x11: first column pins 1..11; second column pins 12..22.
rows=[('GPIO10','SPI_SCK'),('GPIO6','SPI_MOSI'),('GPIO7','SPI_MISO'),
      ('GPIO5','RAD_CS'),('GPIO4','RAD_RST'),('GPIO3','RAD_DIO0'),
      ('GPIO0','RAD_DIO1'),('GPIO1','EXP_CS'),('GPIO0','EXP_INTA'),
      ('GPIO21','LED_CTL'),('GPIO20','OVR_IN')]
for row,(gpio,net) in enumerate(rows,1):
    assert_net('JP1',row,gpio);assert_net('JP1',row+11,net)
    if c.PINS[net] is not None: assert 'GPIO'+str(c.PINS[net])==gpio,('Default configuration mismatch',net)
# MCU physical orientation is an assumption, requiring a real-board comparison.
for i,n in enumerate(['GPIO5','GPIO6','GPIO7','GPIO8','GPIO9','GPIO10','GPIO20','GPIO21','MCU5V','GND','MCU3V3','GPIO4','GPIO3','GPIO2','GPIO1','GPIO0'],1):assert_net('U1',i,n)
for i,n in enumerate(['GND','GND','SYS3V3','RAD_RST','RAD_DIO0','RAD_DIO1','','','GND','','','SPI_SCK','SPI_MISO','SPI_MOSI','RAD_CS','GND'],1):assert_net('J2',i,n)
for i,n in enumerate(['GPB'+str(j) for j in range(8)]+['EXP3V3','GND','EXP_CS','SPI_SCK','SPI_MOSI','SPI_MISO','GND','GND','GND','EXP_RST','EXP_INTB','EXP_INTA']+['GPA'+str(j) for j in range(8)],1):assert_net('U3',i,n)
for ref,nets in {'J8':['EXT5V','GND'],'F1':['EXT5V','FUSED5V'],'D2':['FUSED5V','PROT5V'],'JP2':['PROT5V','MCU5V'],'JP3':['MCU3V3','SYS3V3','EXT3V3'],'J15':['OVR_CONTACT','GND'],'R6':['MCU3V3','OVR_IN'],'R7':['OVR_CONTACT','OVR_IN'],'C5':['PROT5V','GND']}.items():
    for i,n in enumerate(nets,1): assert_net(ref,i,n)
active=[x for x in c.PINS.values() if x is not None]
assert len(active)==len(set(active)) and c.PUMP_RELAY_GPIO not in active
print(f'PASS: {len(actual)} PCB pads match PIN_MAP.csv; MCU, radio, expander, 11 jumper rows, power chain and override wiring match reference mapping.')
print('PASS: pump profile has no duplicate GPIO allocation. Actual shunts and physical modules NOT verified.')
