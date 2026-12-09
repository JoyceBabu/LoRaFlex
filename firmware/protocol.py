"""LoRaFlex radio link, protocol 1.0: versioned encrypt-then-MAC frames for one paired unit pair.

MicroPython and host. Derived from the breadboard bench link; the frame now starts with the
protocol version and the body carries link-quality fields for transmit-power control.

Frame (big-endian):
    0  major      u8   protocol major version; frozen position in every version
    1  minor      u8   protocol minor version; frozen position in every version
    2  ident      8 bytes: sender boot counter u32 + sequence u32 (freshness, CTR nonce)
   10  body       AES-256-CTR ciphertext, BODY_LEN bytes in 1.0 (more in a later minor)
  end  tag        16 bytes, HMAC-SHA256 (RFC 2104) over all preceding bytes, truncated

Body (1.0, 22 bytes): kind u8, state u8, reply ident 8, token 8, rssi i16 (dBm),
snr i8 (0.25 dB), missed u8. rssi/snr describe the last frame this unit received from the
peer (snr NO_SNR if none); missed counts this unit's consecutive requests that went
unanswered. A REPORT carries the rssi/snr of the request it answers.

Keys: per-direction encryption and MAC keys derived from the 32-byte pairing key by labelled
HMAC. The label includes the major version, so a different major version never shares keys.
The receiver checks the tag before decrypting and accepts only increasing idents.

Version rules: units act only on frames with their own major version. A minor version may
only append body fields; receivers ignore bytes beyond the fields they know. A frame of
another major version is never acted on; the receiver may answer, rate limited, with the
frozen 5-byte unauthenticated VERSION_REPORT (major, minor, 0xFE, 0, 0), which is only
displayed. Increment MAJOR for any change an older unit could misread.
"""
import struct
try:
    import hashlib
except ImportError:  # pragma: no cover - MicroPython
    import uhashlib as hashlib

MAJOR = 1
MINOR = 0
VERSION_REPORT = 0xFE

QUERY, START, STOP, REPORT = 1, 2, 3, 4
OFF, WARNING, RUN, LOCAL = 0, 1, 2, 3
ZERO = bytes(8)
NO_SNR = -128

BODY_FMT = '>BB8s8shbB'
BODY_LEN = struct.calcsize(BODY_FMT)
HEAD_LEN = 10
TAG_LEN = 16
FRAME_LEN = HEAD_LEN + BODY_LEN + TAG_LEN
LABEL = b'LoRaFlex-' + str(MAJOR).encode()
_BLOCK = 64


def mac(key, data):
    """HMAC-SHA256 (RFC 2104)."""
    if len(key) > _BLOCK:
        key = hashlib.sha256(key).digest()
    key = key + bytes(_BLOCK - len(key))
    inner = hashlib.sha256(bytes(x ^ 0x36 for x in key) + data).digest()
    return hashlib.sha256(bytes(x ^ 0x5c for x in key) + inner).digest()


def crypt(aes, key, ident, data):
    """AES-256-CTR with counter block = ident (8 bytes) + block index (8 bytes).
    `aes(key, 1)` is the ECB block primitive (MicroPython cryptolib.aes)."""
    if len(ident) != 8:
        raise ValueError('ident')
    n = (len(data) + 15) // 16
    blocks = b''.join(ident + struct.pack('>Q', i) for i in range(n))
    stream = aes(key, 1).encrypt(blocks)
    return bytes(a ^ b for a, b in zip(data, stream))


def version_report():
    return bytes((MAJOR, MINOR, VERSION_REPORT, 0, 0))


class Message:
    def __init__(self, ident, minor, kind, state, reply, token, rssi, snr_q, missed):
        self.ident, self.minor, self.kind, self.state = ident, minor, kind, state
        self.reply, self.token, self.rssi, self.missed = reply, token, rssi, missed
        self.snr = None if snr_q == NO_SNR else snr_q / 4


class Foreign:
    """A frame or version report from another protocol version. Never act on it."""
    def __init__(self, major, minor, is_report):
        self.major, self.minor, self.is_report = major, minor, is_report


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else int(v)


class Link:
    def __init__(self, key, boot, pump, aes):
        if len(key) != 32 or not 0 < boot < 0x7fffffff:
            raise ValueError('Invalid pairing key or boot counter')
        self.aes = aes

        def keys(role):
            return mac(key, LABEL + role + b'enc'), mac(key, LABEL + role + b'mac')
        self.tx, self.rx = (keys(b'P'), keys(b'S')) if pump else (keys(b'S'), keys(b'P'))
        self.boot = boot
        self.seq = 0
        self.last_rx = ZERO

    def frame(self, kind, state=OFF, reply=ZERO, token=ZERO, rssi=0, snr_q=NO_SNR, missed=0):
        """Returns (ident, frame bytes)."""
        self.seq += 1
        if self.seq > 0xffffffff:
            raise RuntimeError('Sequence exhausted; reboot to reserve a new boot counter')
        ident = struct.pack('>II', self.boot, self.seq)
        body = struct.pack(BODY_FMT, kind, state, reply, token, _clamp(rssi, -32768, 32767),
                           _clamp(snr_q, -128, 127), _clamp(missed, 0, 255))
        data = bytes((MAJOR, MINOR)) + ident + crypt(self.aes, self.tx[0], ident, body)
        return ident, data + mac(self.tx[1], data)[:TAG_LEN]

    def open(self, packet):
        """Message, Foreign, or None (corrupt, forged, replayed or not for this pair)."""
        if len(packet) == 5 and packet[2] == VERSION_REPORT:
            return Foreign(packet[0], packet[1], True)
        if len(packet) < 2:
            return None
        if packet[0] != MAJOR:
            return Foreign(packet[0], packet[1], False)
        if len(packet) < FRAME_LEN:
            return None
        data, tag = packet[:-TAG_LEN], packet[-TAG_LEN:]
        diff = 0
        for a, b in zip(mac(self.rx[1], data), tag):
            diff |= a ^ b
        ident = bytes(data[2:HEAD_LEN])
        if diff or ident <= self.last_rx:
            return None
        body = crypt(self.aes, self.rx[0], ident, bytes(data[HEAD_LEN:]))
        self.last_rx = ident
        kind, state, reply, token, rssi, snr_q, missed = struct.unpack(BODY_FMT, body[:BODY_LEN])
        return Message(ident, packet[1], kind, state, reply, token, rssi, snr_q, missed)
