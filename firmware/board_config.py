"""LoRaFlex Rev 0.5 jumper and pin map for the bench diagnostics. No machine imports; usable on host."""
# GPIOs on the MCU side of the JP1 rows; None means the row is left OPEN.
# JP1 pads: odd = MCU side, even = peripheral side; rows top to bottom. The bus rows (SCK, MOSI, RCS, RRST,
# ECS) continue through 470 Ohm series resistors on the peripheral side.
PINS = {
    'SPI_SCK': 10, 'SPI_MOSI': 6, 'SPI_MISO': 7,
    'RAD_CS': 5, 'RAD_RST': 4, 'EXP_CS': 9,
    'LED_CTL': 21, 'IN1': 20,
}
# JP6 connects GPIO0 to exactly one source: 'RAD_DIO0' (radio IRQ/BUSY), 'EXP_INTA', 'IN2' or 'VBAT_SENSE';
# None leaves the selector open (radio polled). Pump profile: 'IN2'. Battery switch: 'VBAT_SENSE'.
GPIO0_SOURCE = None
# Native IO, no jumper path: 10 kOhm default-off pull-downs. Pump receiver: START pulse and PERMIT on
# J20 (J_FIELD_OUT) through 220 Ohm; remote/handheld: START and STOP buttons on J21 (J_IO) through 1 kOhm.
# The diagnostics never drive these pins.
IO1_GPIO = 3   # START (output on the pump receiver, button on the handheld)
IO2_GPIO = 1   # PERMIT (output on the pump receiver), STOP button on the handheld
WARN_GPIO = 2  # WARN output, active low (10 kOhm strap pull-up); pump-status LED on the handheld
WFB_GPIO = 8   # warning feedback input, low = sounder current (10 kOhm strap pull-up); override LED on the handheld
SPI_ID = 1
SPI_HZ = 100_000
EXPANDER_PRESENT = False  # Enable only if U3 is fitted (powered from SYS3V3) and the ECS row is fitted.
IN1_PRESENT = False  # Override sense: J25 (pin 1), R6, R7 (C6 optional) and the IN1 row fitted.
LED_CONTROL_PRESENT = False  # LED_CTL row fitted AND JP5 centre-to-LED_CTL.
# Receiver lid status LED on GPIO9, active low (J24 lead, R20). GPIO9 is also EXP_CS and the J22 SCL line:
# never enable the status LED together with the expander.
STATUS_LED_PRESENT = False
STATUS_LED_GPIO = 9

assert not (STATUS_LED_PRESENT and EXPANDER_PRESENT), 'GPIO9: status LED and expander chip select are exclusive'

# To remap a function: remove its JP1 shunt and connect a short wire from a free GPIO on J3/J14
# to the peripheral-side pin of that row, then change PINS accordingly.
