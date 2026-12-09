"""Host tests for the bench pump state machine with protocol 1.0 (ported from the bench tests)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from aes_ref import aes as AES                                     # noqa: E402
from protocol import Link, START, STOP, QUERY, REPORT, LOCAL, OFF, WARNING, RUN  # noqa: E402
from pump_control import Pump, RUN_LIMIT_MS, WARNING_MS           # noqa: E402


class Safety(unittest.TestCase):
    def setUp(self):
        self.history = []
        self.p = Pump(lambda r, b: self.history.append((r, b)), int.__add__, int.__sub__)
        self.p.tick(0, True)
        self.start = b'pump0001'
        self.p.grant(self.start, 0)

    def command(self, kind, ms):
        self.p.command(kind, self.start, b'pump', ms)

    def test_boots_local_and_off(self):
        p = Pump(lambda r, b: None, int.__add__, int.__sub__)
        self.assertEqual(p.state, LOCAL)

    def test_warning_then_29_minute_limit(self):
        self.command(START, 20)
        self.assertEqual(self.history[-1], (False, True))
        self.p.tick(20 + WARNING_MS - 1, True)
        self.assertEqual(self.p.state, WARNING)
        self.p.tick(20 + WARNING_MS, True)
        self.assertEqual(self.history[-1], (True, False))
        self.command(START, 900000)                                # duplicate START cannot extend
        self.p.tick(20 + WARNING_MS + RUN_LIMIT_MS - 1, True)
        self.assertEqual(self.p.state, RUN)
        self.p.tick(20 + WARNING_MS + RUN_LIMIT_MS, True)
        self.assertEqual(self.p.state, OFF)
        self.assertEqual(self.history[-1], (False, False))
        self.assertLess(WARNING_MS + RUN_LIMIT_MS, 30 * 60 * 1000)

    def test_override_and_stop(self):
        for interrupted_at in (200, 5100):
            self.p.grant(self.start, 0)
            self.command(START, 0)
            self.p.tick(interrupted_at, True)
            self.p.tick(interrupted_at, False)
            self.assertEqual(self.p.state, LOCAL)
            self.command(START, interrupted_at)
            self.p.tick(interrupted_at + 1, True)
            self.command(START, interrupted_at + 2)
            self.assertEqual(self.p.state, OFF)
        self.p.grant(self.start, 0)
        self.command(START, 0)
        self.command(STOP, 1)
        self.p.tick(6000, True)
        self.assertEqual(self.p.state, OFF)

    def test_expired_start(self):
        self.command(START, 15000)
        self.assertEqual(self.p.state, OFF)

    def test_start_from_previous_pump_boot_rejected(self):
        key = bytes(range(32))
        switch = Link(key, 2, False, AES)
        pump = Link(key, 1, True, AES)
        req, query = switch.frame(QUERY)
        self.assertEqual(pump.open(query).kind, QUERY)
        token, report = pump.frame(REPORT, OFF, req)
        self.assertEqual(switch.open(report).reply, req)
        _, start = switch.frame(START, token=token)
        rebooted = Link(key, 2, True, AES)
        new_token, _ = rebooted.frame(REPORT)
        self.p.grant(new_token, 0)
        m = rebooted.open(start)
        self.p.command(m.kind, m.token, new_token[:4], 1)
        self.assertEqual(self.p.state, OFF)


if __name__ == '__main__':
    unittest.main(verbosity=2)
