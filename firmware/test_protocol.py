import hmac, hashlib, struct, unittest
import protocol as p

KEY = bytes(range(32))
OTHER = bytes(32)


class Frames(unittest.TestCase):
    def test_hmac_matches_standard(self):
        for key in (KEY, b'k', bytes(100)):
            for msg in (b'', b'abc', bytes(300)):
                self.assertEqual(p._hmac_sha256(key, msg), hmac.new(key, msg, hashlib.sha256).digest())

    def test_round_trip(self):
        f = p.encode(KEY, p.START, 1, 2, 7, b'\x05')
        self.assertEqual(f[:2], bytes((p.MAJOR, p.MINOR)))
        self.assertEqual(len(f), p.HEADER_LEN + 1 + p.TAG_LEN)
        self.assertEqual(p.decode(KEY, f, 2), (p.START, 1, 7, b'\x05', p.MINOR))

    def reject(self, frame, reason, me=2):
        with self.assertRaises(p.FrameError) as c:
            p.decode(KEY, frame, me)
        self.assertEqual(c.exception.reason, reason)
        return c.exception

    def test_every_byte_is_authenticated(self):
        f = bytearray(p.encode(KEY, p.STOP, 1, 2, 9, b'xy'))
        for i in range(1, len(f)):          # byte 0 (major) is checked first, see below
            g = bytearray(f); g[i] ^= 1
            if i == 9:
                self.reject(bytes(g), 'length')
            else:
                self.reject(bytes(g), 'mac')

    def test_wrong_key_and_address(self):
        self.reject(p.encode(OTHER, p.STOP, 1, 2, 1), 'mac')
        self.reject(p.encode(KEY, p.STOP, 1, 3, 1), 'address')

    def test_short_and_length(self):
        self.reject(b'', 'short')
        self.reject(bytes((p.MAJOR,)), 'short')
        self.reject(p.encode(KEY, p.STOP, 1, 2, 1, b'ab')[:-1], 'length')

    def test_other_major_never_accepted(self):
        f = bytearray(p.encode(KEY, p.START, 1, 2, 1))
        for major in (0, p.MAJOR + 1, 255):
            f[0] = major
            e = self.reject(bytes(f), 'version')
            self.assertEqual(e.detail, (major, p.MINOR, 1))

    def test_newer_minor_accepted_and_extra_ack_fields_ignored(self):
        payload = p.ack_payload(7, p.OK, -101, -30) + b'\x99\x98'   # newer minor adds a field
        body = struct.pack('>BBBBBIB', p.MAJOR, p.MINOR + 1, p.ACK, 2, 1, 4, len(payload)) + payload
        f = body + p._hmac_sha256(KEY, body)[:p.TAG_LEN]
        t, src, ctr, pl, minor = p.decode(KEY, f, 1)
        self.assertEqual((t, src, ctr, minor), (p.ACK, 2, 4, p.MINOR + 1))
        self.assertEqual(p.parse_ack(pl), (7, p.OK, -101, -7.5))

    def test_version_report_frozen_and_unauthenticated(self):
        r = p.version_report(2, 1)
        self.assertEqual(r, bytes((p.MAJOR, p.MINOR, 0xFE, 2, 1)))
        for major in (p.MAJOR, p.MAJOR + 1):
            e = self.reject(bytes((major, 3, 0xFE, 2, 1)), 'version', me=1)
            self.assertEqual(e.detail, (major, 3, 2))
        with self.assertRaises(ValueError):
            p.encode(KEY, p.VERSION_REPORT, 1, 2, 1)

    def test_ack_fields(self):
        pl = p.ack_payload(0xFFFFFFFF, p.REFUSED, -200, 9)
        self.assertEqual(len(pl), p.ACK_LEN)
        self.assertEqual(p.parse_ack(pl), (0xFFFFFFFF, p.REFUSED, -200, 2.25))
        self.assertEqual(p.parse_ack(p.ack_payload(1, p.OK, -5, -999))[3], -32.0)   # clamped
        with self.assertRaises(p.FrameError):
            p.parse_ack(pl[:-1])

    def test_payload_limit(self):
        with self.assertRaises(ValueError):
            p.encode(KEY, p.STATUS, 1, 2, 1, bytes(256))


if __name__ == '__main__':
    unittest.main(verbosity=2)
