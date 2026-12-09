import unittest
import tx_power as tp
from tx_power import TxPower, legal_max_dbm, pa_config


class LegalCap(unittest.TestCase):
    def test_cap_from_erp(self):
        self.assertEqual(legal_max_dbm(0.0, 0.0), 10)
        self.assertEqual(legal_max_dbm(2.15, 0.0), 7)      # 4.3 dBi antenna
        self.assertEqual(legal_max_dbm(-3.0, 1.5), 14)     # lossy feed, poor antenna
        self.assertEqual(legal_max_dbm(-20.0, 0.0), tp.PA_BOOST_MAX_DBM)

    def test_cap_rounds_down(self):
        self.assertEqual(legal_max_dbm(0.5, 0.0), 9)

    def test_antenna_too_strong(self):
        with self.assertRaises(ValueError):
            legal_max_dbm(9.0, 0.0)

    def test_pa_config(self):
        self.assertEqual(pa_config(2), 0x80)
        self.assertEqual(pa_config(10), 0x88)
        self.assertEqual(pa_config(17), 0x8F)
        for bad in (1, 18, 20, 7.5):
            with self.assertRaises(ValueError):
                pa_config(bad)

    def test_invalid_config(self):
        for d, m in ((11, 10), (1, 10), (2, 18)):
            with self.assertRaises(ValueError):
                TxPower(m, default_dbm=d)


class Adaptation(unittest.TestCase):
    def setUp(self):
        self.p = TxPower(max_dbm=10)

    def test_starts_at_default(self):
        self.assertEqual(self.p.level, 2)
        self.assertEqual(self.p.for_message('START'), 2)

    def fail_run(self, times):
        return [self.p.no_ack(t) for t in times]

    def test_first_retry_same_level(self):
        self.assertEqual(self.p.no_ack(0), 2)

    def test_reaches_cap_in_ramp_time_whatever_the_retry_spacing(self):
        for spacing in (0.5, 2, 7.5, 15):
            self.setUp()
            times = [i * spacing for i in range(int(60 / spacing) + 1)]
            levels = self.fail_run(times)
            self.assertEqual(levels, sorted(levels))                 # monotonic
            self.assertEqual(max(levels), 10)                        # never above the cap
            first_cap = times[levels.index(10)]
            self.assertLessEqual(first_cap, tp.RAMP_S + 1e-9)
            self.assertGreater(first_cap, tp.RAMP_S - spacing)       # not earlier than the ramp allows

    def test_ramp_is_linear_in_db(self):
        self.assertEqual(self.fail_run([0, 7.5, 15, 22.5, 30]), [2, 4, 6, 8, 10])

    def test_ack_ends_failure_run(self):
        self.fail_run([0, 15])                                       # 6 dBm
        self.p.acked(16)
        self.assertEqual(self.fail_run([20, 21]), [6, 6])            # new run starts from 6
        self.assertEqual(self.p.no_ack(20 + tp.RAMP_S), 10)

    def test_stop_always_at_cap(self):
        self.assertEqual(self.p.for_message('STOP'), 10)
        self.fail_run([0, 15])
        self.assertEqual(self.p.for_message('STOP'), 10)
        self.assertEqual(self.p.for_message('STATUS'), 6)

    def test_success_at_default_stays(self):
        for t in range(0, 10000, 100):
            self.assertEqual(self.p.acked(t), 2)

    def rise(self, level):
        """Fail until the level is reached; returns the time it was reached."""
        t = tp.RAMP_S * (level - 2) / 8
        self.fail_run([0, t])
        self.assertEqual(self.p.level, level)
        return t

    def test_probe_down_after_hold(self):
        t = self.rise(8)
        self.assertEqual(self.p.acked(t + 1), 8)
        self.assertEqual(self.p.acked(t + tp.HOLD_S - 1), 8)
        self.assertEqual(self.p.acked(t + tp.HOLD_S), 7)      # probe
        self.assertEqual(self.p.acked(t + tp.HOLD_S + 5), 7)  # probe held
        self.assertEqual(self.p.hold_s, tp.HOLD_S)

    def test_failed_probe_restores_and_backs_off(self):
        t = self.rise(5)
        self.p.acked(t + tp.HOLD_S)                           # probe at 4
        self.assertEqual(self.p.level, 4)
        t += tp.HOLD_S + 1
        self.assertEqual(self.p.no_ack(t), 5)                 # restored, not escalated past it
        self.assertEqual(self.p.hold_s, 2 * tp.HOLD_S)
        self.assertEqual(self.p.acked(t + tp.HOLD_S), 5)      # old hold no longer enough
        self.assertEqual(self.p.acked(t + 2 * tp.HOLD_S), 4)

    def test_backoff_bounded(self):
        t = self.rise(5)
        for _ in range(20):
            t += self.p.hold_s
            self.p.acked(t)
            t += 1
            self.p.no_ack(t)
        self.assertEqual(self.p.hold_s, tp.HOLD_MAX_S)
        self.assertEqual(self.p.level, 5)

    def test_returns_to_default_and_not_below(self):
        t = self.rise(5)
        for _ in range(10):
            t += tp.HOLD_S
            self.p.acked(t)
        self.assertEqual(self.p.level, 2)

    def test_snr_steps_down_quickly_with_margin(self):
        t = self.rise(10)
        strong = tp.SNR_FLOOR_DB[9] + tp.SNR_KEEP_DB + tp.STEP_DOWN_DB
        self.assertEqual(self.p.acked(t + 10, strong), 10)    # settling
        self.assertEqual(self.p.acked(t + tp.SETTLE_S, strong), 9)
        self.assertEqual(self.p.acked(t + 2 * tp.SETTLE_S, strong), 8)

    def test_snr_without_margin_holds(self):
        t = self.rise(10)
        weak = tp.SNR_FLOOR_DB[9] + tp.SNR_KEEP_DB
        self.assertEqual(self.p.acked(t + 10 * tp.HOLD_S, weak), 10)  # SNR reports override probing

    def test_snr_from_ack_frame(self):
        import protocol
        from aes_ref import aes
        key = bytes(range(32))
        pump, switch = protocol.Link(key, 1, True, aes), protocol.Link(key, 1, False, aes)
        t = self.rise(10)
        _, report = pump.frame(protocol.REPORT, rssi=-90, snr_q=4 * 5)   # pump heard us at +5 dB
        self.assertEqual(self.p.acked(t + tp.SETTLE_S, switch.open(report).snr), 9)

    def test_reset(self):
        self.rise(6)
        self.p.reset()
        self.assertEqual(self.p.level, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
