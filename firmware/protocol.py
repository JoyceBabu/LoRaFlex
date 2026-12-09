"""LoRaFlex radio frame format: reference codec, host-testable and MicroPython-compatible.

Not deployed firmware. Defines the frame layout, the protocol version rules and the ACK
fields; replay windows, counter persistence, key provisioning and retries belong to the
transport and are not implemented here.

Frame (all integers big-endian):
    0  major      u8   protocol major version; frozen position in every version
    1  minor      u8   protocol minor version; frozen position in every version
    2  type       u8   message type (VERSION_REPORT = 0xFE is frozen in every version)
    3  src        u8   sender unit id
    4  dst        u8   recipient unit id
    5  counter    u32  sender's message counter (freshness; never reused with one key)
    9  length     u8   payload length n
   10  payload    n bytes
 10+n  tag        16 bytes, HMAC-SHA256 (RFC 2104) over bytes 0 .. 9+n, truncated

The version bytes are inside the authenticated region, so they cannot be altered in transit.

Version rules:
- Units communicate only when the MAJOR versions match. A receiver never acts on a frame
  with another major version, because it cannot be sure it parses or authenticates it
  correctly; it may answer with an unauthenticated VERSION_REPORT (rate limited, for
  diagnosis only).
- A MINOR version may only add optional trailing payload fields. Receivers accept any minor
  version with their major version and ignore payload bytes beyond the fields they know,
  so both directions keep working while units are upgraded one at a time.
- Any change that an older unit could misread (a field moved, removed or reinterpreted,
  a new message type that must not be ignored, a different MAC) increments MAJOR.
- VERSION_REPORT is exactly 5 bytes: major, minor, 0xFE, src, dst. Its layout never
  changes, so every version can recognise it. It is unauthenticated: show it to the user
  ("peer firmware incompatible: vX.Y"), never let it change pump or link state.

ACK payload (version 1.0): acked counter u32, result u8, RSSI of the acknowledged packet
i16 (dBm), SNR of the acknowledged packet i8 (0.25 dB units, as RegPktSnrValue).
"""
import struct
try:
    import hashlib
except ImportError:  # MicroPython
    import uhashlib as hashlib

MAJOR = 1
MINOR = 0

HEADER_LEN = 10
TAG_LEN = 16
MAX_PAYLOAD = 255

# Message types (application kinds). VERSION_REPORT is frozen across all versions.
START = 0x01
STOP = 0x02
STATUS_QUERY = 0x03
ACK = 0x10
STATUS = 0x11
VERSION_REPORT = 0xFE

# ACK result codes
OK = 0
REFUSED = 1      # authenticated and fresh, but not allowed now (e.g. LOCAL mode)
BAD_REQUEST = 2  # authenticated but malformed or unknown for this major version

ACK_FMT = '>IBhb'
ACK_LEN = struct.calcsize(ACK_FMT)


class FrameError(Exception):
    """Frame rejected. reason: 'short', 'length', 'version', 'mac', 'address'."""
    def __init__(self, reason, detail=None):
        Exception.__init__(self, reason)
        self.reason = reason
        self.detail = detail


def _hmac_sha256(key, msg):
    block = 64
    if len(key) > block:
        key = hashlib.sha256(key).digest()
    key = key + bytes(block - len(key))
    inner = hashlib.sha256(bytes(b ^ 0x36 for b in key))
    inner.update(msg)
    outer = hashlib.sha256(bytes(b ^ 0x5C for b in key))
    outer.update(inner.digest())
    return outer.digest()


def _tags_equal(a, b):
    if len(a) != len(b):
        return False
    d = 0
    for x, y in zip(a, b):
        d |= x ^ y
    return d == 0


def encode(key, msg_type, src, dst, counter, payload=b''):
    if msg_type == VERSION_REPORT:
        raise ValueError('use version_report()')
    if len(payload) > MAX_PAYLOAD:
        raise ValueError('payload too long')
    head = struct.pack('>BBBBBIB', MAJOR, MINOR, msg_type, src, dst, counter, len(payload))
    body = head + bytes(payload)
    return body + _hmac_sha256(key, body)[:TAG_LEN]


def peek_version(frame):
    """(major, minor) of any frame of any version, or None if too short."""
    if len(frame) < 2:
        return None
    return frame[0], frame[1]


def version_report(src, dst):
    return bytes((MAJOR, MINOR, VERSION_REPORT, src, dst))


def decode(key, frame, me):
    """Authenticate a frame addressed to unit `me`.
    Returns (msg_type, src, counter, payload, minor). Raises FrameError otherwise.
    Version is checked before the tag: a frame of another major version is never acted on.
    A VERSION_REPORT raises FrameError('version', (major, minor, src)) whatever its version."""
    if len(frame) == 5 and frame[2] == VERSION_REPORT:
        raise FrameError('version', (frame[0], frame[1], frame[3]))
    if len(frame) < 2:
        raise FrameError('short')
    if frame[0] != MAJOR:
        raise FrameError('version', (frame[0], frame[1], frame[3] if len(frame) > 3 else None))
    if len(frame) < HEADER_LEN + TAG_LEN:
        raise FrameError('short')
    major, minor, msg_type, src, dst, counter, n = struct.unpack('>BBBBBIB', frame[:HEADER_LEN])
    if len(frame) != HEADER_LEN + n + TAG_LEN:
        raise FrameError('length')
    body = frame[:HEADER_LEN + n]
    if not _tags_equal(_hmac_sha256(key, body)[:TAG_LEN], frame[HEADER_LEN + n:]):
        raise FrameError('mac')
    if dst != me:
        raise FrameError('address')
    return msg_type, src, counter, bytes(frame[HEADER_LEN:HEADER_LEN + n]), minor


def ack_payload(acked_counter, result, rssi_dbm, snr_quarter_db):
    """ACK payload for the packet just received; RSSI and SNR are clamped to their fields."""
    rssi = max(-32768, min(32767, int(rssi_dbm)))
    snr = max(-128, min(127, int(snr_quarter_db)))
    return struct.pack(ACK_FMT, acked_counter, result, rssi, snr)


def parse_ack(payload):
    """(acked_counter, result, rssi_dbm, snr_db). Trailing bytes from a newer minor version
    are ignored; a payload shorter than the 1.0 fields is malformed."""
    if len(payload) < ACK_LEN:
        raise FrameError('length')
    counter, result, rssi, snr = struct.unpack(ACK_FMT, payload[:ACK_LEN])
    return counter, result, rssi, snr / 4
