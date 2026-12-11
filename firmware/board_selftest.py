"""Run ONLY on a bench, with all relay drivers and external loads disconnected.
Power-cycle before test. Connect antenna; this test never transmits RF.
MicroPython on ESP32-C3. Configure board_config.py before running.
"""
from machine import Pin, SPI
import time
import board_config as c


def check(cond, msg):
    if not cond:
        raise RuntimeError(msg)
    print('PASS:', msg)


def pinmap_check():
    enabled = [v for v in c.PINS.values() if v is not None] + ([0] if c.GPIO0_SOURCE else [])
    check(len(enabled) == len(set(enabled)), 'No duplicate configured SPI/control GPIO')
    check(c.IO1_GPIO not in enabled and c.IO2_GPIO not in enabled, 'IO1/IO2 not assigned to a jumper function')


def radio_test(spi, cs, rst):
    def read(reg):
        cs.value(0)
        try:
            spi.write(bytes([reg & 0x7f]))
            return spi.read(1, 0)[0]
        finally:
            cs.value(1)
    def write(reg, val):
        cs.value(0)
        try:
            spi.write(bytes([reg | 0x80, val]))
        finally:
            cs.value(1)
    # Semtech reset: pull NRESET low for more than 100 us, then release it to high
    # impedance (open drain; the board pull-up returns it high) and wait 5 ms or more.
    rst.value(0)
    time.sleep_ms(1)
    rst.value(1)
    time.sleep_ms(10)
    values = []
    # A longer test catches intermittent connections rather than a single good read.
    for _ in range(120):
        values.append(read(0x42))
        time.sleep_ms(500)
    print('SX1278 RegVersion samples:', len(values), 'matching 0x12:', values.count(0x12))
    check(all(v == 0x12 for v in values), 'SX1278 60-second version register test')
    # Enter sleep before changing LongRangeMode. Do not enter TX.
    write(0x01, read(0x01) & 0xF8)
    time.sleep_ms(10)
    write(0x01, 0x80)  # LoRa, sleep, HF bit handled below for LF operation.
    write(0x01, 0x88)  # LoRa sleep, LowFrequencyModeOn for 433MHz.
    check((read(0x01) & 0x8f) == 0x88, 'Radio LoRa sleep mode readback')
    old = read(0x39)
    trial = old ^ 0x55
    try:
        write(0x39, trial)
        check(read(0x39) == trial, 'Radio register write/readback')
    finally:
        write(0x39, old)
        write(0x01, 0x88)
    check(read(0x39) == old, 'Radio register restored; left in sleep')


def expander_test(spi, cs):
    def read(reg):
        cs.value(0)
        try:
            spi.write(bytes([0x41, reg]))
            return spi.read(1, 0)[0]
        finally:
            cs.value(1)
    def write(reg, val):
        cs.value(0)
        try:
            spi.write(bytes([0x40, reg, val]))
        finally:
            cs.value(1)
    # Cold boot only: BANK=0, HAEN=0, all pins inputs. No external loads.
    check(read(0x00) == 0xff and read(0x01) == 0xff, 'MCP23S17 reset IODIR A/B inputs')
    check(read(0x0a) == 0x00 and read(0x0b) == 0x00, 'MCP23S17 reset IOCON')
    old_a, old_b = read(0x0c), read(0x0d)
    try:
        for a,b in ((0x55, 0xaa), (0xaa, 0x55), (0xff, 0x00)):
            write(0x0c, a)
            write(0x0d, b)
            check(read(0x0c) == a and read(0x0d) == b, 'Expander pull-up register readback')
    finally:
        write(0x0c, old_a)
        write(0x0d, old_b)
    check(read(0x00) == 0xff and read(0x01) == 0xff, 'Expander still configured as inputs')


def switch_test():
    p = Pin(c.PINS['IN1'], Pin.IN, Pin.PULL_UP)
    print('Toggle REMOTE/LOCAL several times, then unplug the IN1 contact from J20 (pin 7). Test lasts 30 sec.')
    print('LOW = REMOTE permitted; HIGH = LOCAL/inhibit (including disconnected).')
    start = time.ticks_ms()
    seen = set()
    last = None
    while time.ticks_diff(time.ticks_ms(), start) < 30_000:
        value = p.value()
        if value != last:
            print('REMOTE contact closed' if value == 0 else 'LOCAL / inhibit')
            seen.add(value)
            last = value
        time.sleep_ms(25)
    check(seen == {0, 1}, 'Override input observed both levels (verify physical positions manually)')


def main():
    pinmap_check()
    p = c.PINS
    # Set every installed device CS inactive before SPI starts.
    rcs = Pin(p['RAD_CS'], Pin.OUT, value=1)
    ecs = Pin(p['EXP_CS'], Pin.OUT, value=1) if c.EXPANDER_PRESENT else None
    # Open drain: value(1) releases NRESET instead of driving it high.
    rst = Pin(p['RAD_RST'], Pin.OPEN_DRAIN, value=1)
    spi = SPI(c.SPI_ID, baudrate=c.SPI_HZ, polarity=0, phase=0,
              sck=Pin(p['SPI_SCK']), mosi=Pin(p['SPI_MOSI']), miso=Pin(p['SPI_MISO']))
    try:
        radio_test(spi, rcs, rst)
        if ecs is not None:
            expander_test(spi, ecs)
        else:
            print('SKIP: optional expander disabled in config')
        if c.IN1_PRESENT:
            switch_test()
        else:
            print('SKIP: optional override disabled in config')
        if c.LED_CONTROL_PRESENT:
            led = Pin(p['LED_CTL'], Pin.OUT, value=0)
            try:
                for _ in range(3):
                    led.value(1); time.sleep_ms(500)
                    led.value(0); time.sleep_ms(500)
                print('CHECK VISUALLY: power LED blinked 3 times')
            finally:
                led.value(0)
        print('DIAGNOSTIC COMPLETE; this does not certify electrical safety or RF range.')
    finally:
        rcs.value(1)
        if ecs is not None: ecs.value(1)
        spi.deinit()


if __name__ == '__main__':
    main()
