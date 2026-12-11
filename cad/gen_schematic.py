"""Generate LoRaFlex.kicad_sch and LoRaFlex.kicad_sym from cad/design.py.

Same style as Rev 0.4: one box symbol per part, every pin tied to its net by a local label at the pin end,
no wires, no-connect flags on unused pins. Usage (repository root): python3 cad/gen_schematic.py
UUIDs are derived from the reference and pin, so regenerating an unchanged design gives an unchanged file.
"""
import math
import uuid
from pathlib import Path

import design as d

ROOT = Path(__file__).resolve().parents[1]
NS = uuid.UUID('6f1d2c5e-0b7a-4c1e-9a55-4c6f52614c58')
SCH_UUID = str(uuid.uuid5(NS, 'LoRaFlex.kicad_sch'))
G = 2.54
HALF_W = 15.875      # body half width, as Rev 0.4
PIN_X = 20.32
PIN_LEN = 4.445


def uid(*k):
    return str(uuid.uuid5(NS, '/'.join(k)))


def q(s):
    return '"%s"' % str(s).replace('\\', '\\\\').replace('"', '\\"')


def eff(size=1.27, hide=False, justify=None):
    j = ' (justify %s)' % justify if justify else ''
    return '(effects (font (size %g %g))%s)%s' % (size, size, j, ' (hide yes)' if hide else '')


def layout(p):
    """Pin positions in symbol coordinates (y up): left column first, then right column top to bottom."""
    pins = sorted(p['pins'], key=lambda s: int(s) if s.isdigit() else 0)
    n = len(pins)
    left = math.ceil(n / 2)
    rows = max(left, n - left, 1)
    top = (rows - 1) * G / 2
    pos = {}
    for i, pin in enumerate(pins):
        if i < left:
            pos[pin] = (-PIN_X, top - i * G, 0)
        else:
            pos[pin] = (PIN_X, top - (i - left) * G, 180)
    return pos, rows


def lib_symbol(p, prefix):
    name = 'Part_' + p['ref']
    pos, rows = layout(p)
    h = rows * G / 2 + G / 2
    pins = []
    for pin, (x, y, a) in pos.items():
        nm = p['names'].get(pin, pin)
        pins.append('(pin passive line (at %g %g %d) (length %g) (name %s %s) (number %s %s))'
                    % (x, y, a, PIN_LEN, q(nm), eff(1), q(pin), eff(0.8)))
    ref_prefix = ''.join(c for c in p['ref'] if c.isalpha() or c == '_').rstrip('_') or 'U'
    props = [
        '(property "Reference" %s (at 0 %g 0) %s)' % (q(ref_prefix), h + 2.54, eff()),
        '(property "Value" %s (at 0 %g 0) %s)' % (q(p['value']), h + 0.0, eff()),
        '(property "Footprint" %s (at 0 0 0) %s)' % (q(p['fp']), eff(hide=True)),
        '(property "Datasheet" "" (at 0 0 0) %s)' % eff(hide=True),
        '(property "Description" %s (at 0 0 0) %s)' % (q(p['desc']), eff(hide=True)),
    ]
    body = ('(symbol %s (rectangle (start %g %g) (end %g %g) (stroke (width 0.254) (type default)) '
            '(fill (type background))))' % (q(name + '_0_1'), -HALF_W, h, HALF_W, -h))
    return ('(symbol %s (pin_names (offset 0.5)) (exclude_from_sim no) (in_bom %s) (on_board yes) %s %s (symbol %s %s) (embedded_fonts no))'
            % (q(prefix + name), 'yes' if p['bom'] else 'no', ' '.join(props), body, q(name + '_1_1'), ' '.join(pins)))


def place_all():
    """Stack symbols in columns on an A1 sheet, in design order."""
    x0, y0, col_w, max_y = 50.8, 30.48, 165.1, 560.0
    x, y, out = x0, y0, []
    for p in d.PARTS:
        _, rows = layout(p)
        hgt = rows * G + 12.7
        if y + hgt > max_y:
            x, y = x + col_w, y0
        out.append((p, x, y + rows * G / 2))
        y += hgt
    return out


def snap(v):
    return round(round(v / 1.27) * 1.27, 4)


def main():
    lib = [lib_symbol(p, 'LoRaFlex:') for p in d.PARTS]
    items = []
    for p, sx, sy in place_all():
        sx, sy = snap(sx), snap(sy)
        pos, rows = layout(p)
        h = rows * G / 2 + G / 2
        ref = p['ref']
        pins = ' '.join('(pin %s (uuid %s))' % (q(k), q(uid(ref, 'pin', k))) for k in pos)
        items.append(
            '(symbol (lib_id %s) (at %g %g 0) (unit 1) (body_style 1) (exclude_from_sim no) (in_bom %s) (on_board yes) '
            '(dnp no) (uuid %s) (property "Reference" %s (at %g %g 0) %s) (property "Value" %s (at %g %g 0) %s) '
            '(property "Footprint" %s (at %g %g 0) %s) (property "Datasheet" "" (at %g %g 0) %s) '
            '(property "Description" %s (at %g %g 0) %s) (property "Population" %s (at %g %g 0) %s) %s '
            '(instances (project "LoRaFlex" (path %s (reference %s) (unit 1)))))'
            % (q('LoRaFlex:Part_' + ref), sx, sy, 'yes' if p['bom'] else 'no', q(uid(ref)),
               q(ref), sx, sy - h - 2.54, eff(), q(p['value']), sx, sy - h, eff(1),
               q(p['fp']), sx, sy, eff(1, True), sx, sy, eff(hide=True),
               q(p['desc']), sx, sy, eff(hide=True), q(p['pop']), sx, sy, eff(hide=True),
               pins, q('/' + SCH_UUID), q(ref)))
        for pin, (px, py, a) in pos.items():
            ax, ay = snap(sx + px), snap(sy - py)
            net = p['pins'][pin]
            if net is None:
                items.append('(no_connect (at %g %g) (uuid %s))' % (ax, ay, q(uid(ref, 'nc', pin))))
            elif a == 0:   # left pin: text to the left
                items.append('(label %s (at %g %g 180) %s (uuid %s))' % (q(net), ax, ay, eff(1, justify='right bottom'), q(uid(ref, 'lb', pin))))
            else:
                items.append('(label %s (at %g %g 0) %s (uuid %s))' % (q(net), ax, ay, eff(1, justify='left bottom'), q(uid(ref, 'lb', pin))))
    sch = ('(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid %s) (paper "A1") '
           '(title_block (title %s) (rev %s) (comment 1 "Generated by cad/gen_schematic.py from cad/design.py; edit the design file, not this one")) '
           '(lib_symbols %s) %s (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n'
           % (q(SCH_UUID), q(d.TITLE), q(d.REV), ' '.join(lib), ' '.join(items)))
    (ROOT / 'LoRaFlex.kicad_sch').write_text(sch)
    symlib = ('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0") %s)\n'
              % ' '.join(lib_symbol(p, '') for p in d.PARTS))
    (ROOT / 'LoRaFlex.kicad_sym').write_text(symlib)
    print('wrote', len(d.PARTS), 'symbols')


if __name__ == '__main__':
    main()
