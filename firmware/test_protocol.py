"""Host tests for protocol 1.0. aes_ref supplies the AES-256 block primitive."""
import hashlib
import hmac
import struct
import unittest

import protocol as p
from aes_ref import aes as AES


KEY = bytes(range(32))


def pair():
    return p.Link(KEY, 2, False, AES), p.Link(KEY, 1, True, AES)


class Link(unittest.TestCase):
    def test_hmac_matches_standard(self):
        for key in (KEY, b'k', bytes(100)):
            for msg in (b'', b'abc', bytes(300)):
                self.assertEqual(p.mac(key, msg), hmac.new(key, msg, hashlib.sha256).digest())

    def test_aes_known_answers(self):
        pt = bytes.fromhex('00112233445566778899aabbccddeeff')
        self.assertEqual(AES(KEY, 1).encrypt(pt).hex(), '8ea2b7ca516745bfeafc49904b496089')  # FIPS-197 C.3
        # The same AES-256 self-test that bench provisioning runs on the boards.
        self.assertEqual(AES(bytes(32), 1).encrypt(bytes(16)).hex(), 'dc95c078a2408989ad48a21492842087')

    def test_ctr_construction(self):
        ident = bytes.fromhex('0123456789abcdef')
        body = bytes(range(40))
        ecb = AES(KEY, 1)
        stream = b''.join(ecb.encrypt(ident + struct.pack('>Q', i)) for i in range(3))
        expected = bytes(a ^ b for a, b in zip(body, stream))
        self.assertEqual(p.crypt(AES, KEY, ident, body), expected)
        self.assertEqual(p.crypt(AES, KEY, ident, expected), body)

    def test_round_trip_and_fields(self):
        switch, pump = pair()
        ident, f = switch.frame(p.QUERY, rssi=-97, snr_q=-22, missed=3)
        self.assertEqual(len(f), p.FRAME_LEN)
        self.assertEqual(f[:2], bytes((p.MAJOR, p.MINOR)))
        self.assertIsNone(switch.open(f))                  # direction-specific keys
        m = pump.open(f)
        self.assertEqual((m.kind, m.rssi, m.snr, m.missed, m.ident), (p.QUERY, -97, -5.5, 3, ident))
        token, r = pump.frame(p.REPORT, p.OFF, reply=ident, rssi=-101, snr_q=p.NO_SNR)
        m = switch.open(r)
        self.assertEqual((m.kind, m.state, m.reply, m.rssi, m.snr), (p.REPORT, p.OFF, ident, -101, None))

    def test_clamping(self):
        switch, pump = pair()
        m = pump.open(switch.frame(p.QUERY, rssi=-99999, snr_q=500, missed=999)[1])
        self.assertEqual((m.rssi, m.snr, m.missed), (-32768, 127 / 4, 255))

    def test_every_byte_authenticated_and_replay(self):
        switch, pump = pair()
        _, f = switch.frame(p.START, token=b'pump0001')
        for i in range(len(f)):
            bad = bytearray(f)
            bad[i] ^= 1
            r = pump.open(bytes(bad))
            if i == 0:
                self.assertIsInstance(r, p.Foreign)        # major changed: never acted on
            else:
                self.assertIsNone(r)
        self.assertEqual(pump.open(f).token, b'pump0001')
        self.assertIsNone(pump.open(f))                    # replay
        _, older = p.Link(KEY, 1, False, AES).frame(p.STOP)
        self.assertIsNone(pump.open(older))                # earlier boot counter

    def test_other_major_and_version_report(self):
        switch, pump = pair()
        _, f = switch.frame(p.QUERY)
        g = bytes((p.MAJOR + 1,)) + f[1:]
        r = pump.open(g)
        self.assertIsInstance(r, p.Foreign)
        self.assertEqual((r.major, r.is_report), (p.MAJOR + 1, False))
        bench = b'RP2' + bytes(42)                         # earlier bench firmware frame
        self.assertIsInstance(pump.open(bench), p.Foreign)
        vr = p.version_report()
        self.assertEqual(vr, bytes((p.MAJOR, p.MINOR, 0xFE, 0, 0)))
        r = switch.open(bytes((7, 3, 0xFE, 0, 0)))
        self.assertEqual((r.major, r.minor, r.is_report), (7, 3, True))

    def test_newer_minor_with_appended_field(self):
        switch, pump = pair()
        ident = struct.pack('>II', 5, 1)
        body = struct.pack(p.BODY_FMT, p.QUERY, 0, p.ZERO, p.ZERO, -90, 8, 0) + b'\x01\x02'
        data = bytes((p.MAJOR, p.MINOR + 1)) + ident + p.crypt(AES, switch.tx[0], ident, body)
        m = pump.open(data + p.mac(switch.tx[1], data)[:p.TAG_LEN])
        self.assertEqual((m.kind, m.minor, m.rssi, m.snr), (p.QUERY, p.MINOR + 1, -90, 2.0))

    def test_short(self):
        _, pump = pair()
        for f in (b'', b'\x01', bytes((p.MAJOR, 0)) + bytes(30)):
            self.assertIsNone(pump.open(f))


if __name__ == '__main__':
    unittest.main(verbosity=2)
