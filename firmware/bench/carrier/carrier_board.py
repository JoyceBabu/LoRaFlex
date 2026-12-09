"""Universal R1 carrier. Switch panel uses MCP23S08, SPI address zero."""
import os
from machine import Pin, unique_id
from protocol import mac


class Carrier:
    def __init__(self, pump_id, switch_id):
        board = os.uname().machine
        if "ESP32-C3" in board:
            self.spi_pins = (4, 6, 10, 5)
            self.run, self.warn, self.selector, panel_cs = 3, 0, 1, 21
        elif "ESP32-C6" in board:
            self.spi_pins = (19, 18, 20, 1)
            self.run, self.warn, self.selector, panel_cs = 23, 2, 17, 21
        else:
            raise ValueError("Unsupported MCU")
        Pin(self.run, Pin.OUT, value=0)
        Pin(self.warn, Pin.OUT, value=0)
        self.cs = Pin(panel_cs, Pin.OUT, value=1)
        if (len(pump_id) != 6 or len(switch_id) != 6 or pump_id == switch_id
                or unique_id() not in (pump_id, switch_id)):
            raise ValueError("Invalid carrier assignment")
        self.is_pump = unique_id() == pump_id
        self.assignment = b"RP-carrier-r1" + pump_id + switch_id

    def link_key(self, pair_key):
        # A different assignment gets a different key even if boot counters overlap.
        return mac(pair_key, self.assignment)

    def panel(self, spi):
        return Panel(spi, self.cs)


class Panel:
    def __init__(self, spi, cs):
        self.spi, self.cs = spi, cs
        self.write(0x0a, 0)  # OLAT before enabling green/red outputs
        self.write(0x06, 0x03)  # GP0/GP1 input pull-ups
        self.write(0x00, 0xf3)  # GP2/GP3 outputs
        if self.read(0x00) != 0xf3 or self.read(0x06) != 3:
            raise RuntimeError("Switch panel SPI readback failed")
        self.previous = 0

    def write(self, reg, val):
        self.cs.off()
        try:
            self.spi.write(bytes((0x40, reg, val)))
        finally:
            self.cs.on()

    def read(self, reg):
        self.cs.off()
        try:
            self.spi.write(bytes((0x41, reg)))
            return self.spi.read(1)[0]
        finally:
            self.cs.on()

    def on(self):
        return self.read(9) & 1

    def off(self):
        return (self.read(9) >> 1) & 1

    def indicators(self, green, red):
        val = (int(green) << 2) | (int(red) << 3)
        if val != self.previous:
            self.write(0x0a, val)
            self.previous = val
