"""SX1278 LoRa driver: continuous RX, polled IRQ flags, no blocking RF operations. MicroPython.

433.92 MHz, SF9, BW 125 kHz, CR 4/5, explicit header, CRC, 8-symbol preamble, sync 0x12,
PA_BOOST. Transmit power is set per frame with set_power(); the caller keeps it within the
legal cap (tx_power.py). Derived from the breadboard bench driver.
"""
from machine import Pin, SoftSPI
from time import ticks_ms, ticks_diff, sleep_ms
from tx_power import pa_config, PA_BOOST_MIN_DBM

SF, BW_HZ, CR, PREAMBLE = 9, 125000, 5, 8
TX_TIMEOUT_MS = 2000


class SX1278:
    def __init__(self, sck, mosi, miso, cs, reset=None, baudrate=100000):
        self.cs = Pin(cs, Pin.OUT, value=1)
        if reset is not None:
            # Open-drain reset pulse: never drive the radio's reset line high.
            rst = Pin(reset, Pin.OPEN_DRAIN, value=0)
            sleep_ms(1)
            rst.value(1)
            sleep_ms(6)
        self.spi = SoftSPI(baudrate=baudrate, polarity=0, phase=0,
                           sck=Pin(sck), mosi=Pin(mosi), miso=Pin(miso))
        if self.read(0x42) != 0x12:
            raise RuntimeError('SX1278 SPI version mismatch')
        self.write(1, self.read(1) & 0xf8)  # Sleep before selecting LoRa.
        sleep_ms(2)
        self.write(1, 0x88)  # LoRa, LF band, sleep.
        sleep_ms(2)
        self.write(1, 0x89)  # Standby.
        # 433.92 MHz, PA_BOOST at the minimum level, normal PA DAC, SF9/BW125/CR4:5,
        # explicit header, CRC, AGC, normal IQ, 8-symbol preamble, sync word 0x12.
        for addr, value in ((6, 0x6c), (7, 0x7a), (8, 0xe1), (9, pa_config(PA_BOOST_MIN_DBM)),
                            (0x4d, 0x84), (0x0e, 0), (0x0f, 0),
                            (0x1d, 0x72), (0x1e, 0x94), (0x26, 4),
                            (0x20, 0), (0x21, PREAMBLE), (0x33, 0x27),
                            (0x3b, 0x1d), (0x39, 0x12), (0x11, 0)):
            self.write(addr, value)
        self.power = PA_BOOST_MIN_DBM
        self.transmitting = False
        self.rssi = None   # last received packet, dBm
        self.snr = None    # last received packet, dB
        self.listen()

    def read(self, addr, count=None):
        self.cs.off()
        try:
            self.spi.write(bytes((addr,)))
            data = self.spi.read(1 if count is None else count)
        finally:
            self.cs.on()
        return data[0] if count is None else data

    def write(self, addr, value):
        self.cs.off()
        try:
            self.spi.write(bytes((addr | 128,)))
            self.spi.write(bytes((value,)) if isinstance(value, int) else value)
        finally:
            self.cs.on()

    def set_power(self, dbm):
        """PA_BOOST level in whole dBm (2..17); takes effect at the next send()."""
        reg = pa_config(dbm)
        if dbm != self.power:
            self.write(9, reg)
            if self.read(9) != reg:
                raise RuntimeError('SX1278 RegPaConfig readback failed')
            self.power = dbm

    def listen(self):
        self.write(0x12, 255)
        self.write(1, 0x8d)  # Continuous RX.
        self.transmitting = False

    def send(self, data):
        if not 0 < len(data) <= 255:
            raise ValueError('frame length')
        self.write(1, 0x89)
        self.write(0x12, 255)
        self.write(0x0d, 0)
        self.write(0, data)
        self.write(0x22, len(data))
        self.write(1, 0x8b)  # TX.
        self.started = ticks_ms()
        self.transmitting = True

    def poll(self):
        """Call often. Returns a received payload (bytes) or None."""
        flags = self.read(0x12)
        if self.transmitting:
            if flags & 8:
                self.listen()
            elif ticks_diff(ticks_ms(), self.started) > TX_TIMEOUT_MS:
                raise RuntimeError('Radio TX timeout')
        elif flags & 0x40:
            self.write(1, 0x89)
            data = None
            if not flags & 0x20:
                n = self.read(0x13)
                self.write(0x0d, self.read(0x10))
                data = self.read(0, n) if n else None
                raw = self.read(0x19)
                snr = (raw - 256 if raw > 127 else raw) / 4
                # LF port: RSSI = -164 + PacketRssi, corrected by SNR when negative.
                self.snr = snr
                self.rssi = self.read(0x1a) - 164 + (snr if snr < 0 else 0)
            self.listen()
            return data
        return None
