"""Check that a board's copper zone fills are present and current.

Usage: python3 firmware/zone_fill_check.py CHECKED.kicad_pcb REFILLED.kicad_pcb

CHECKED is the board under validation (a snapshot of the working tree).
REFILLED is a copy of the same board after a fresh KiCad zone refill.

Rule areas (keepouts) carry no copper and are excluded. Copper zones are
compared per zone and per layer, as a set of polygons with exact serialized
coordinates, normalised only for starting vertex and traversal direction.

Exit status: 0 when the copper zone set and every per-layer fill match the
fresh refill; 1 otherwise. A copper zone that produces no copper in both
boards is reported as a warning, because an empty fill can be intentional.
"""
import sys
from decimal import Decimal
from kicad_reader import load_sexpr, items, item, value


def coord(text):
    """Exact serialized coordinate; equal values with different spellings compare equal."""
    return Decimal(text).normalize()


def canonical(points):
    """Normalise a closed polygon for starting vertex and traversal direction.

    Every occurrence of the minimum vertex is tried as the start, in both
    directions, so rings with a repeated minimum vertex normalise identically.
    """
    if not points:
        return ()
    low = min(points)
    forms = []
    for seq in (list(points), list(points)[::-1]):
        for i, p in enumerate(seq):
            if p == low:
                forms.append(tuple(seq[i:] + seq[:i]))
    return min(forms)


def zone_layers(zone):
    layer = value(zone, 'layer')
    if layer is not None:
        return [layer]
    layers = item(zone, 'layers')
    return list(layers[1:]) if layers else []


def copper_fills(path):
    """Return {(zone uuid, layer): sorted polygons} for every copper zone."""
    fills = {}
    for zone in items(load_sexpr(path), 'zone'):
        if item(zone, 'keepout') is not None:
            continue  # rule area: no copper by design
        uid = value(zone, 'uuid')
        layers = [l for l in zone_layers(zone) if l.endswith('.Cu')]
        for layer in layers:
            fills.setdefault((uid, layer), [])
        for poly in items(zone, 'filled_polygon'):
            layer = value(poly, 'layer') or (layers[0] if len(layers) == 1 else None)
            pts = item(poly, 'pts')
            xy = [(coord(p[1]), coord(p[2])) for p in pts[1:] if p[0] == 'xy']
            fills.setdefault((uid, layer), []).append(canonical(xy))
    return {k: sorted(v) for k, v in fills.items()}


def main(checked, refilled):
    a, b = copper_fills(checked), copper_fills(refilled)
    fail, warn = [], []
    if not a:
        fail.append('no copper zones found; the expected ground pours are missing')
    if set(a) != set(b):
        fail.append(f'copper zone/layer set differs from the refilled copy: '
                    f'only in checked {sorted(set(a) - set(b))}, '
                    f'only in refilled {sorted(set(b) - set(a))}')
    for key in sorted(set(a) & set(b)):
        uid, layer = key
        if not a[key] and not b[key]:
            warn.append(f'zone {uid} on {layer} produces no copper (also empty after refill)')
        elif not a[key]:
            fail.append(f'zone {uid} on {layer} is not filled')
        elif a[key] != b[key]:
            fail.append(f'zone {uid} on {layer} fill differs from a fresh refill')
    for line in warn:
        print('WARN:', line)
    for line in fail:
        print('FAIL:', line)
    if not fail:
        print(f'PASS: {len(a)} copper zone layer(s); every fill matches a fresh refill.')
    return 1 if fail else 0


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
