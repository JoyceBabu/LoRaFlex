"""Transmit gate: adaptive power plus the duty-cycle budget. MicroPython and host.

Every frame goes out through send(): the level comes from the TxPower controller (STOP and
replies to STOP at the cap), and the frame is sent only if the one-hour budget allows it.
"""
from airtime import time_on_air_ms
from tx_power import legal_max_dbm, TxPower

try:
    import radio_config as _cfg
except ImportError:  # pragma: no cover
    _cfg = None


def configured_cap():
    """Legal cap for the antenna and feed recorded in radio_config.py."""
    return legal_max_dbm(_cfg.ANTENNA_GAIN_DBD, _cfg.FEED_LOSS_DB)


class Transmitter:
    def __init__(self, radio, clock_ms, budget, max_dbm=None, sf=9):
        self.radio, self.clock_ms, self.budget, self.sf = radio, clock_ms, budget, sf
        self.power = TxPower(configured_cap() if max_dbm is None else max_dbm, spreading_factor=sf)
        self.refused = 0

    def now_s(self):
        return self.clock_ms() / 1000

    def send(self, frame, safety=False):
        """Returns True if the frame was handed to the radio."""
        now = self.clock_ms()
        toa = time_on_air_ms(len(frame), sf=self.sf)
        if not self.budget.allowed(now, toa, safety):
            self.refused += 1
            return False
        level = self.power.for_message('STOP' if safety else 'ROUTINE')
        self.radio.set_power(level)
        self.radio.send(frame)
        self.budget.record(now, toa)
        return True
