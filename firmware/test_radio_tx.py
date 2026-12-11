"""Host tests: airtime, duty-cycle budget, transmit gate and the adaptive loop over a lossy path."""
import unittest

import airtime as at
import protocol as p
import tx_power as tp
from radio_tx import Transmitter, configured_cap


class Airtime(unittest.TestCase):
    def test_time_on_air(self):
        self.assertAlmostEqual(at.time_on_air_ms(p.FRAME_LEN), 308.224, places=3)   # SF9/BW125
        self.assertAlmostEqual(at.time_on_air_ms(5), 4.096 * (12.25 + 18), places=3)
        # SF12/BW125 enables low data-rate optimisation.
        self.assertAlmostEqual(at.time_on_air_ms(10, sf=12), 32.768 * (12.25 + 18), places=3)

    def test_monotonic_unwraps(self):
        period = 1 << 30
        ticks = [period - 10]
        diff = lambda a, b: ((a - b + period // 2) % period) - period // 2
        m = at.Monotonic(lambda: ticks[0], diff)
        ticks[0] = 20
        self.assertEqual(m.ms(), 30)


class Budget(unittest.TestCase):
    def test_normal_and_safety_limits(self):
        d = at.DutyCycle()
        used = 0
        while d.allowed(0, 300):
            d.record(0, 300)
            used += 300
        self.assertLessEqual(used, 0.08 * 3600000)
        self.assertTrue(d.allowed(0, 300, safety=True))
        while d.allowed(0, 300, safety=True):
            d.record(0, 300)
            used += 300
        self.assertLessEqual(used, 0.10 * 3600000)
        self.assertGreater(used, 0.10 * 3600000 - 300)

    def test_expires_after_an_hour(self):
        d = at.DutyCycle()
        d.record(0, 280000)
        self.assertFalse(d.allowed(30 * 60000, 10000))
        self.assertFalse(d.allowed(3600000 - 1, 10000))           # conservative: whole buckets
        self.assertTrue(d.allowed(3600000 + 60000, 10000))
        self.assertEqual(d.total(10 * 3600000), 0)

    def test_polling_fits(self):
        # One frame every 6 s at SF9 is about 5 % per transmitter.
        d = at.DutyCycle()
        toa = at.time_on_air_ms(p.FRAME_LEN)
        for t in range(0, 3 * 3600000, 6000):
            self.assertTrue(d.allowed(t, toa))
            d.record(t, toa)


class FakeRadio:
    def __init__(self):
        self.power, self.sent = None, []

    def set_power(self, dbm):
        tp.pa_config(dbm)
        self.power = dbm

    def send(self, frame):
        self.sent.append((self.power, frame))


class Gate(unittest.TestCase):
    def setUp(self):
        self.t = [0]
        self.r = FakeRadio()
        self.tx = Transmitter(self.r, lambda: self.t[0], at.DutyCycle(), max_dbm=10)

    def test_cap_from_config(self):
        self.assertEqual(configured_cap(), 15)          # radio_config: -5.18 dBd, no feed loss

    def test_routine_at_level_stop_at_cap(self):
        f = bytes(p.FRAME_LEN)
        self.assertTrue(self.tx.send(f))
        self.assertTrue(self.tx.send(f, safety=True))
        self.assertEqual([lvl for lvl, _ in self.r.sent], [2, 10])

    def test_budget_refusal(self):
        f = bytes(p.FRAME_LEN)
        n = 0
        while self.tx.send(f):
            n += 1
        self.assertEqual(self.tx.refused, 1)
        self.assertTrue(self.tx.send(f, safety=True))
        self.assertLessEqual(n * at.time_on_air_ms(len(f)), 0.08 * 3600000)


class AdaptiveLoop(unittest.TestCase):
    """Switch polls every 2 s while unanswered (6 s when answered) over a path that needs
    `need` dBm; the pump reports the SNR it measured, 1 dB of SNR per dB above `need`."""

    def run_link(self, need, seconds, start=None):
        tx = tp.TxPower(max_dbm=10)
        t, log = 0.0, []
        while t < seconds:
            if tx.level >= need:
                snr = tp.SNR_FLOOR_DB[9] + 2 + (tx.level - need)
                tx.acked(t, snr)
                t += 6
            else:
                tx.no_ack(t)
                t += 2
            log.append((t, tx.level))
        return tx, log

    def test_reaches_needed_level_within_ramp(self):
        tx, log = self.run_link(need=9, seconds=40)
        first = next(t for t, lvl in log if lvl >= 9)
        self.assertLessEqual(first, tp.RAMP_S + 2)

    def test_settles_without_oscillating_far(self):
        tx, log = self.run_link(need=6, seconds=4 * 3600)
        late = [lvl for t, lvl in log if t > 3600]
        self.assertTrue(all(6 <= lvl <= 10 for lvl in late))

    def test_unreachable_peer_stays_at_cap(self):
        tx, log = self.run_link(need=99, seconds=120)
        self.assertEqual(log[-1][1], 10)


if __name__ == '__main__':
    unittest.main(verbosity=2)
