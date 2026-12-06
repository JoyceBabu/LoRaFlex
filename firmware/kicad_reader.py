"""Minimal S-expression reader for our KiCad project. Not a KiCad parser/DRC."""
import json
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


def pcb_pads(board):
    nets = {n[1]: n[2] for n in items(board, 'net') if len(n) == 3}
    return {(prop(fp, 'Reference'), str(p[1])): logical_net(net_name(p, nets))
            for fp in items(board, 'footprint')
            for p in items(fp, 'pad') if p[2] == 'thru_hole'}
