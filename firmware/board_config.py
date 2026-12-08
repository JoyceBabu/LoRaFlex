"""LoRaFlex jumper and pin map for the bench diagnostics. No machine imports; usable on host."""
# GPIOs on the MCU side of the JP1 rows; None means the row is left OPEN.
# JP1 pads: odd = MCU side, even = peripheral side; rows top to bottom.
PINS = {
    'SPI_SCK': 10, 'SPI_MOSI': 6, 'SPI_MISO': 7,
    'RAD_CS': 5, 'RAD_RST': 4, 'EXP_CS': 2,
    'LED_CTL': 21, 'IN1': 20,
}
# JP6 connects GPIO0 to exactly one source: 'RAD_DIO0' (radio IRQ/BUSY), 'EXP_INTA' or 'IN2';
# None leaves the selector open (radio polled). Pump profile: 'IN2' with the radio polled.
GPIO0_SOURCE = None
# Dedicated native IO on J16 (no jumper path to any peripheral output); 47 kOhm pull-downs fitted.
# Pump profile: IO1 = START pulse, IO2 = PERMIT. The diagnostics never drive these pins.
IO1_GPIO = 3
IO2_GPIO = 1
SPI_ID = 1
SPI_HZ = 100_000
EXPANDER_PRESENT = False  # Enable only if U3 is fitted (powered from SYS3V3) and the EXP_CS row is fitted.
IN1_PRESENT = False  # Override sense: J15, R6, R7 (C6 optional) and the IN1 row fitted.
LED_CONTROL_PRESENT = False  # LED_CTL row fitted AND JP5 centre-to-LED_CTL.

# To remap a function: remove its JP1 shunt and connect a short wire from a free GPIO on J3/J14
# to the peripheral-side pin of that row, then change PINS accordingly.
