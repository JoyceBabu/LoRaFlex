"""Regenerate PIN_MAP.csv (Ref, Pin, Net, Label, X_mm, Y_mm) from the PCB and schematic.

The pin map is derived data: run this after any CAD change, then review the diff.
Label is the schematic pin name; X/Y are absolute pad centres including footprint rotation.
"""
import csv
import re
from pathlib import Path
from kicad_reader import load_sexpr, items, item, value, prop, pad_geometry, logical_net

ROOT = Path(__file__).resolve().parents[1]
board = load_sexpr(ROOT / 'LoRaFlex.kicad_pcb')
sch = load_sexpr(ROOT / 'LoRaFlex.kicad_sch')
libs = {s[1]: s for s in items(item(sch, 'lib_symbols'), 'symbol')}
names = {}
for inst in items(sch, 'symbol'):
    ref = prop(inst, 'Reference')
    if ref.startswith('#'):
        continue
    for unit in items(libs[value(inst, 'lib_id')], 'symbol'):
        for p in items(unit, 'pin'):
            names[(ref, value(p, 'number'))] = value(p, 'name')

rows = []
for g in pad_geometry(board):
    if g['kind'] != 'thru_hole' or (g['ref'], g['num']) not in names:
        continue
    rows.append([g['ref'], g['num'], logical_net(g['net']), names[(g['ref'], g['num'])],
                 f"{g['x']:.3f}".rstrip('0').rstrip('.'), f"{g['y']:.3f}".rstrip('0').rstrip('.')])
def natural(ref):
    m = re.match(r'([A-Z]+)(\d+)', ref)
    return (m.group(1), int(m.group(2)))
rows.sort(key=lambda r: (natural(r[0]), int(r[1])))
with (ROOT / 'PIN_MAP.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['Ref', 'Pin', 'Net', 'Label', 'X_mm', 'Y_mm'])
    w.writerows(rows)
print(f'Wrote {len(rows)} pads to PIN_MAP.csv')
