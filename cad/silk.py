"""Board-level silkscreen legends for LoRaFlex Rev 0.5: jumper and connector labels, U1 orientation, warnings.

Rewrites only the board-level (gr_text) items of LoRaFlex.kicad_pcb, so it can be rerun after routing without
touching copper. Run from the repository root with any Python 3: python3 cad/silk.py
Footprint references and pin-1/polarity marks come from the footprints themselves.
"""
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design as d  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NS = uuid.UUID('0b4c7c52-6f0b-4d4e-9a39-6a3f2b9d5e11')

# (text, x, y, size); board coordinates in mm, origin top-left, y down. F.SilkS unless noted.
LABELS = [
    ('LoRaFlex Rev ' + d.REV, 84.0, 42.0, 1.5),
    ('5 V ONLY - NO MAINS OR MOTOR CURRENT', 86.0, 46.0, 0.8),
    ('J20 J25: 3.3 V LOGIC AND DRY CONTACTS', 86.0, 47.6, 0.8),
    ('C3 ANT KEEP-OUT', 22.55, 35.0, 0.8),
    ('< USB', 4.6, 35.0, 1.0),                     # U1 orientation: USB-C end at the left board edge
    ('IO0 SEL', 62.0, 30.2, 0.8), ('L DIO0 R INTA', 62.0, 31.4, 0.8), ('D IN2 U VBAT', 62.0, 32.6, 0.8),
    ('5V EN', 5.27, 54.6, 0.8),                    # JP2: remove for USB service
    ('MCU SYS EXT', 13.14, 53.7, 0.8),             # JP3: fit exactly one shunt
    ('IN G OUT', 21.94, 53.7, 0.8),                # J9 regulator module
    ('ON | CTL', 35.4, 48.9, 0.8),                # JP5 power LED mode
    ('LID LED', 10.9, 19.8, 0.8),                  # J24 soldered lead
    ('5V', 8.6, 66.1, 0.8),                        # J8 pin 1 (pin 2 GND)
]
for i, name in enumerate(['SCK', 'MOSI', 'MISO', 'RCS', 'RRST', 'ECS', 'LED']):   # JP1 rows, label below each row
    LABELS.append((name, 41.27, 26.0 + 5.08 * i + 2.54, 0.8))
LABELS.append(('IN1', 41.27, 63.9, 0.8))           # last JP1 row, just above the J21 pin legend
# connector pin legends, above the side-entry headers (pin 1 at the footprint origin, pins along +x)
for x0, pitch, names in ((59.0, 2.5, ['ST', '', 'PM', '', 'WN', '', 'G', '']),     # J20 field outputs
                         (84.0, 2.5, ['I1', '', 'I2', '', 'FB', '', 'G']),         # J25 field inputs
                         (37.5, 2.5, ['G', 'B+', 'ST', 'SP', 'L+', 'PS', 'OV']),
                         (23.5, 2.5, ['G', '3V', 'SC', 'SD'])):
    for k, n in enumerate(names):
        if n:
            LABELS.append((n, round(x0 + pitch * k, 3), 65.0, 0.8))


def strip_gr_text(s):
    out, i = [], 0
    key = '\n\t(gr_text'
    while True:
        j = s.find(key, i)
        if j < 0:
            out.append(s[i:])
            return ''.join(out)
        out.append(s[i:j])
        depth, k = 0, j + 2
        while True:
            c = s[k]
            if c == '"':
                k = s.index('"', k + 1)
                while s[k - 1] == '\\':
                    k = s.index('"', k + 1)
            elif c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
            k += 1
        i = k + 1


def gr_text(text, x, y, size, layer='F.SilkS'):
    u = uuid.uuid5(NS, '%s@%g,%g' % (text, x, y))
    return ('\n\t(gr_text "%s"\n\t\t(at %g %g 0)\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t\t(effects\n\t\t\t(font\n'
            '\t\t\t\t(size %g %g)\n\t\t\t\t(thickness %g)\n\t\t\t)\n\t\t)\n\t)' % (text, x, y, layer, u, size, size, round(size * 0.15, 3)))


def main():
    p = ROOT / 'LoRaFlex.kicad_pcb'
    s = strip_gr_text(p.read_text())
    end = s.rstrip().rfind(')')
    s = s[:end].rstrip('\n') + ''.join(gr_text(*l) for l in LABELS) + '\n)\n'
    p.write_text(s)
    print('wrote', len(LABELS), 'silkscreen legends')


if __name__ == '__main__':
    main()
