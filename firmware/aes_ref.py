"""Pure-Python AES encryption (FIPS-197), host tests only. Slow; never used on the device,
where MicroPython's cryptolib.aes provides the block primitive. Interface matches
cryptolib.aes(key, 1).encrypt() for ECB mode."""


def _xtime(a):
    a <<= 1
    return (a ^ 0x11b) if a & 0x100 else a


def _sbox():
    # Multiplicative inverse in GF(2^8) followed by the affine transform.
    inv = [0] * 256
    for a in range(1, 256):
        for b in range(1, 256):
            p, x, y = 0, a, b
            while y:
                if y & 1:
                    p ^= x
                x = _xtime(x)
                y >>= 1
            if p == 1:
                inv[a] = b
                break
    box = []
    for a in range(256):
        b = inv[a]
        s = b
        for i in range(1, 5):
            s ^= ((b << i) | (b >> (8 - i))) & 0xff
        box.append(s ^ 0x63)
    return box


SBOX = _sbox()


def _expand(key):
    nk = len(key) // 4
    nr = nk + 6
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    rcon = 1
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= rcon
            rcon = _xtime(rcon)
        elif nk > 6 and i % nk == 4:
            t = [SBOX[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(nr + 1)]


def _block(rk, s):
    s = [a ^ b for a, b in zip(s, rk[0])]
    for r in range(1, len(rk)):
        s = [SBOX[b] for b in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]          # ShiftRows
        if r != len(rk) - 1:
            m = []
            for c in range(4):
                a = s[4 * c:4 * c + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                m += [a[i] ^ t ^ _xtime(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = m
        s = [a ^ b for a, b in zip(s, rk[r])]
    return s


class aes:
    def __init__(self, key, mode):
        if mode != 1 or len(key) not in (16, 24, 32):
            raise ValueError('ECB with a 128/192/256-bit key only')
        self.rk = _expand(bytes(key))

    def encrypt(self, data):
        if len(data) % 16:
            raise ValueError('ECB needs whole blocks')
        out = bytearray()
        for i in range(0, len(data), 16):
            out += bytes(_block(self.rk, list(data[i:i + 16])))
        return bytes(out)
