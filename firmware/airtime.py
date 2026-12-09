"""LoRa time on air and a per-transmitter duty-cycle budget. MicroPython and host.

Regulation (India, G.S.R. 347(E)): duty cycle at most 10 %, taken over a one-hour
observation interval. The budget is conservative: it sums whole one-minute buckets, so it
may count up to 61 minutes of transmissions against one hour.
"""

LIMIT = 0.10            # legal maximum duty cycle
NORMAL_LIMIT = 0.08     # routine traffic stops here; the rest is kept for STOP and its reply
WINDOW_MS = 3600000
BUCKET_MS = 60000


def time_on_air_ms(payload_len, sf=9, bw_hz=125000, cr=5, preamble=8, explicit=True, crc=True):
    """Semtech SX1276/7/8 datasheet formula. cr is the coding-rate denominator (5..8)."""
    t_sym = (1 << sf) * 1000.0 / bw_hz
    de = 1 if t_sym > 16 else 0                    # low data-rate optimisation
    num = 8 * payload_len - 4 * sf + 28 + (16 if crc else 0) - (0 if explicit else 20)
    den = 4 * (sf - 2 * de)
    n = 8 + max(-(-num // den) * cr, 0)
    return (preamble + 4.25 + n) * t_sym


class Monotonic:
    """Unwrapped milliseconds from a wrapping tick source; call more often than half the wrap."""
    def __init__(self, ticks, diff):
        self.ticks, self.diff = ticks, diff
        self.last = ticks()
        self.now = 0

    def ms(self):
        t = self.ticks()
        self.now += self.diff(t, self.last)
        self.last = t
        return self.now


class DutyCycle:
    def __init__(self, limit=LIMIT, normal=NORMAL_LIMIT, window_ms=WINDOW_MS, bucket_ms=BUCKET_MS):
        self.limit_ms = limit * window_ms
        self.normal_ms = normal * window_ms
        self.bucket_ms = bucket_ms
        self.n = window_ms // bucket_ms + 1        # window plus the current bucket
        self.used = [0.0] * self.n
        self.index = None                          # absolute bucket number of the newest slot

    def _advance(self, now_ms):
        b = now_ms // self.bucket_ms
        if self.index is None:
            self.index = b
        while self.index < b:
            self.index += 1
            self.used[self.index % self.n] = 0.0
            if b - self.index > self.n:            # long idle: everything has expired
                self.used = [0.0] * self.n
                self.index = b

    def total(self, now_ms):
        self._advance(now_ms)
        return sum(self.used)

    def allowed(self, now_ms, duration_ms, safety=False):
        """May a transmission of duration_ms start now? Safety traffic may use the reserve."""
        cap = self.limit_ms if safety else self.normal_ms
        return self.total(now_ms) + duration_ms <= cap

    def record(self, now_ms, duration_ms):
        self._advance(now_ms)
        self.used[self.index % self.n] += duration_ms
