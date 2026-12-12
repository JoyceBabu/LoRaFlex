"""Generate BOM.csv from cad/design.py (Reference, Description, Population, Notes). Usage: python3 cad/gen_bom.py

Bare pads and holes (test points, mounting and tie holes, the lid-lead pads) are not BOM lines. Off-board
accessories (shunts, mating plugs, antenna and pigtail) come from design.ACCESSORIES and follow the board parts. Population is
Base (every board) or Optional (per profile, see docs/ARCHITECTURE.md). Footprint names come from the design.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design as d  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def natural(ref):
    m = re.match(r'([A-Z_]+)(\d+)', ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


rows = []
for p in sorted(d.PARTS, key=lambda p: natural(p['ref'])):
    if not p['bom']:
        continue
    fp = p['fp'].split(':', 1)[1]
    notes = '; '.join(x for x in (p['desc'], 'footprint ' + fp) if x)
    rows.append([p['ref'], p['value'], p['pop'], notes])
for ref, value, pop, notes in d.ACCESSORIES:   # off-board items, after the board parts
    rows.append([ref, value, pop, 'Accessory, not on the PCB; ' + notes])
with (ROOT / 'BOM.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['Reference', 'Description', 'Population', 'Notes'])
    w.writerows(rows)
print('Wrote %d BOM lines to BOM.csv' % len(rows))
