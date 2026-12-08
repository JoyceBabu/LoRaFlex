"""Minimal S-expression reader for our KiCad project. Not a KiCad parser/DRC."""
import json
import math
import re
from pathlib import Path


def load_sexpr(path):
    text = Path(path).read_text(encoding='utf-8')
    tokens = re.finditer(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)
    stack = []
    root = None
    for match in tokens:
        tok = match.group()
        if tok == '(':
            node = []
            if stack:
                stack[-1].append(node)
            else:
                assert root is None, 'Multiple roots'
                root = node
            stack.append(node)
        elif tok == ')':
            assert stack, 'Unmatched closing parenthesis'
            stack.pop()
        else:
            assert stack, 'Token outside root'
            if tok.startswith('"'):
                try:
                    tok = json.loads(tok)
                except json.JSONDecodeError:
                    tok = tok[1:-1]
            stack[-1].append(tok)
    assert not stack and root, 'Unclosed or empty expression'
    return root


def items(node, name):
    return [x for x in node if isinstance(x, list) and x and x[0] == name]


def item(node, name, default=None):
    return next(iter(items(node, name)), default)


def value(node, name, default=None):
    x = item(node, name)
    return x[1] if x is not None and len(x) > 1 else default


def prop(node, name, default=None):
    return next((x[2] for x in items(node, 'property') if x[1] == name), default)


def net_name(board_item, nets):
    n = item(board_item, 'net')
    if n is None or len(n) == 1:
        return ''
    if len(n) >= 3:
        return n[2]
    return nets.get(n[1], n[1])


def logical_net(n):
    # Our independent, unused pads have KiCad-generated unique net names.
    return '' if n.startswith('unconnected-(') else n.lstrip('/')


def rotate(dx, dy, deg):
    """KiCad rotation of a local offset (degrees, counter-clockwise on screen, y down)."""
    a = math.radians(deg)
    return dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)


def pad_geometry(board):
    """Absolute through-hole pad geometry: dicts with ref, num, x, y, w, h, angle, shape, net."""
    nets = {n[1]: n[2] for n in items(board, 'net') if len(n) == 3}
    out = []
    for fp in items(board, 'footprint'):
        at = item(fp, 'at'); fx, fy = float(at[1]), float(at[2])
        rot = float(at[3]) if len(at) > 3 else 0.0
        for p in items(fp, 'pad'):
            if p[2] not in ('thru_hole', 'np_thru_hole'):
                continue
            pa = item(p, 'at'); dx, dy = rotate(float(pa[1]), float(pa[2]), rot)
            w, h = float(item(p, 'size')[1]), float(item(p, 'size')[2])
            if p[2] == 'np_thru_hole':
                w = h = float(item(p, 'drill')[1])
            out.append(dict(ref=prop(fp, 'Reference'), num=str(p[1]), x=fx + dx, y=fy + dy, w=w, h=h,
                            angle=float(pa[3]) if len(pa) > 3 else 0.0, shape=p[3],
                            net=net_name(p, nets), kind=p[2]))
    return out


def pad_distance(pad, x, y):
    """Distance from a point to the pad copper outline (0 inside)."""
    lx, ly = rotate(x - pad['x'], y - pad['y'], -pad['angle'])
    hx, hy = pad['w'] / 2, pad['h'] / 2
    if pad['shape'] == 'circle':
        return max(0.0, math.hypot(lx, ly) - hx)
    if pad['shape'] == 'oval':
        r = min(hx, hy)
        return max(0.0, math.hypot(max(abs(lx) - (hx - r), 0), max(abs(ly) - (hy - r), 0)) - r)
    return math.hypot(max(abs(lx) - hx, 0), max(abs(ly) - hy, 0))


def point_segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; length2 = dx * dx + dy * dy
    t = 0 if length2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def pcb_pads(board):
    nets = {n[1]: n[2] for n in items(board, 'net') if len(n) == 3}
    return {(prop(fp, 'Reference'), str(p[1])): logical_net(net_name(p, nets))
            for fp in items(board, 'footprint')
            for p in items(fp, 'pad') if p[2] == 'thru_hole'}
