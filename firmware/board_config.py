"""LoRaFlex V0.3 default jumper map. No machine imports; usable on host."""
BOARD_REV = '0.3'
# GPIOs on MCU side of JP1; None means row left OPEN.
# Pump profile: use polling radio, not DIO0; optional DIO1 and INTA open.
PINS = {
    'SPI_SCK': 10, 'SPI_MOSI': 6, 'SPI_MISO': 7,
    'RAD_CS': 5, 'RAD_RST': 4, 'RAD_DIO0': None,
    'RAD_DIO1': None, 'EXP_CS': 1, 'EXP_INTA': None,
    'LED_CTL': 21, 'OVR_IN': 20,
}
# External loads are not attached during diagnostics. GPIO3 is available
# for a fail-OFF active-high relay driver when JP1 row 6 is OPEN.
PUMP_RELAY_GPIO = 3
SPI_ID = 1
SPI_HZ = 100_000
EXPANDER_PRESENT = False  # Enable only if U3 populated, JP4 closed, row 8 fitted.
OVERRIDE_PRESENT = False  # Enable only with J15, R6, R7 and JP1 row 11 fitted.
LED_CONTROL_PRESENT = False  # JP1 row 10 fitted AND JP5 center-to-LED_CTL.

# If using a remap: remove the default row shunt and connect a short wire
# from selected GPIO to that row's peripheral side. Change PINS accordingly.
# GPIO0 shared between rows 7 and 9; never connect both simultaneously.
