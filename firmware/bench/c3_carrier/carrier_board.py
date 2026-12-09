"""Socketed C3-Pair R1 hardware profile."""
import os
from machine import Pin, unique_id
from protocol import mac


class Carrier:
    spi_pins = (4, 6, 10, 5)
    run, warn, selector = 3, 0, 1

    def __init__(self, pump_id, switch_id):
        if "ESP32-C3" not in os.uname().machine:
            raise ValueError("C3-Pair R1 requires an ESP32-C3")
        Pin(self.run, Pin.OUT, value=0)
        Pin(self.warn, Pin.OUT, value=0)
        uid = unique_id()
        if (len(pump_id) != 6 or len(switch_id) != 6 or pump_id == switch_id
                or uid not in (pump_id, switch_id)):
            raise ValueError("Invalid C3 pair assignment")
        self.is_pump = uid == pump_id
        self.assignment = b"RP-c3-pair-r1" + pump_id + switch_id

    def link_key(self, pair_key):
        return mac(pair_key, self.assignment)

    def panel(self, spi):
        return Panel()


class Panel:
    def __init__(self):
        self.on = Pin(1, Pin.IN, Pin.PULL_UP).value
        self.off = Pin(21, Pin.IN, Pin.PULL_UP).value
        self.green = Pin(8, Pin.OPEN_DRAIN, value=1)
        self.red = Pin(2, Pin.OPEN_DRAIN, value=1)

    def indicators(self, green, red):
        self.green.value(not green)
        self.red.value(not red)
