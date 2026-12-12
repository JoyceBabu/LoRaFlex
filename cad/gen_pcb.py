"""Build the Rev 0.5 LoRaFlex.kicad_pcb: placement, nets, outline, pours and keep-outs (no tracks).

Run with KiCad's Python (it needs pcbnew), from the repository root:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 cad/gen_pcb.py
It writes a fresh board; the design settings come from LoRaFlex.kicad_pro and LoRaFlex.kicad_dru. Big parts sit where the fit-checked stand-in put them (fitcheck/proposed-board, board coordinates:
origin at the top-left corner, y down, 110 x 80 mm); passives are grouped beside the parts they serve.
Routing is a separate step (Freerouting), so running this again discards any tracks.
"""
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
import design as d  # noqa: E402
from gen_schematic import uid  # noqa: E402  (symbol UUIDs, for the footprint-symbol link)

W, H = 110.0, 80.0
LIB = str(ROOT / 'LoRaFlex.pretty')
POWER_NETS = ['GND', 'MCU5V', 'EXT5V', 'FUSED5V', 'PROT5V', 'SYS3V3', 'MCU3V3', 'EXT3V3']

# ref: (x, y, rotation). Vertical passives use 270 (pad 1 on top, pad 2 below).
PLACE = {
    # stand-in positions (fit-checked)
    'U1': (3.575, 42.62, 90), 'J2': (42.3, 2.54, 0), 'J8': (13.02, 66.1, 0), 'J22': (23.5, 70.3, 0),
    'J21': (37.5, 70.3, 0), 'D2': (12.0, 57.0, 0), 'C5': (32.0, 57.8, 0),
    'C2': (36.0, 6.3, 90), 'JP2': (4.0, 50.5, 90), 'JP3': (10.6, 51.5, 90), 'J9': (19.4, 51.5, 90),
    'JP5': (28.2, 51.5, 90), 'J14': (3.575, 23.5, 90), 'J3': (3.575, 46.2, 90), 'J10': (64.0, 46.0, 90),
    'J6': (46.4, 24.5, 90), 'J13': (60.6, 27.0, 90), 'J18': (71.5, 3.0, 90), 'U3': (71.5, 24.0, 90),
    'J4': (75.0, 10.0, 90), 'J5': (75.0, 29.0, 90), 'D1': (6.88, 11.73, 270), 'J24': (9.0, 17.5, 0),
    'H1': (4.0, 4.0, 0), 'H2': (106.0, 4.0, 0), 'H3': (4.0, 76.0, 0), 'H4': (106.0, 76.0, 0),
    'H5': (24.5, 14.75, 0), 'H6': (24.5, 20.25, 0), 'JP1': (40.0, 26.0, 0),
    # field connectors split (2026-12-12): outputs J20 (8-pin) then inputs J25 (7-pin); J25 ends where the
    # fit-checked 13-pin J20 ended (courtyard x 101.95), the spare width is the J20-J25 grip gap
    'J20': (59.0, 70.3, 0), 'J25': (84.0, 70.3, 0),
    # moved: JP6 1 mm down for its fifth pad; F1 2 mm in from the left edge (MF-R090 radial); VBAT to the top
    'JP6': (50.0, 31.0, 0), 'F1': (3.2, 57.0, 0), 'J23': (10.8, 3.0, 90),
    # strap and bias resistors, right of the C3 antenna keep-out
    'R10': (29.3, 25.9, 270), 'R11': (32.8, 25.9, 270), 'R12': (36.3, 25.9, 270),
    'R22': (33.0, 36.0, 270), 'R21': (36.4, 36.0, 270),
    # lid-LED feed, VBAT divider, radio pull-ups and bypass (top-left free area)
    'R20': (16.0, 10.8, 270), 'R1': (9.2, 7.6, 0), 'R31': (19.5, 1.8, 270), 'R32': (23.0, 1.8, 270), 'C8': (26.5, 1.8, 270),
    'R2': (30.0, 10.5, 270), 'R3': (33.5, 10.5, 270), 'C1': (36.7, 9.0, 270),   # 3V3 pad beside J2 pin 3; 5 mm pitch
    # bus series resistors, peripheral side of JP1
    'R15': (46.0, 41.0, 270), 'R16': (49.5, 41.0, 270), 'R17': (53.0, 41.0, 270), 'R18': (56.5, 41.0, 270),
    'R19': (60.0, 41.0, 270),
    # J_IO resistors above J21
    'R25': (46.1, 53.0, 270), 'R26': (49.6, 53.0, 270), 'R27': (53.1, 53.0, 270), 'R28': (56.6, 53.0, 270),
    'R29': (60.1, 53.0, 270), 'R30': (63.6, 53.0, 270),
    # field resistors above J20 (the area the optocouplers no longer need)
    'R8': (67.0, 53.0, 270), 'R9': (70.5, 53.0, 270), 'R23': (74.0, 53.0, 270), 'R7': (77.5, 53.0, 270),
    'R6': (81.0, 53.0, 270), 'R14': (84.5, 53.0, 270), 'R13': (88.0, 53.0, 270), 'R24': (91.5, 53.0, 270),
    'C6': (95.0, 53.0, 270), 'C7': (98.5, 53.0, 270),
    # expander passives
    'J11': (101.5, 33.0, 90), 'R4': (77.0, 3.0, 0), 'R5': (87.5, 3.0, 0), 'C3': (101.0, 13.2, 0),
}
PLACE_TP = {   # test pads by value; TP_J2_3V3/GND sit below the 5 mm C1
    'TP_J2_3V3': (38.9, 16.7), 'TP_J2_GND': (38.9, 20.3), 'TP_U3_3V3': (70.5, 29.0), 'TP_U3_GND': (70.5, 34.08),
    'TP_5V': (13.5, 61.8), 'TP_5V_GND': (17.0, 61.8),
    'TP_SCK': (46.0, 37.0), 'TP_MOSI': (49.2, 37.0), 'TP_MISO': (52.4, 37.0), 'TP_RAD_CS': (55.6, 37.0),
    'TP_EXP_CS': (58.8, 37.0), 'TP_SPI_GND': (62.0, 37.0),
    'TP_START': (74.0, 33.0), 'TP_PERMIT': (77.2, 33.0), 'TP_WARN': (80.4, 33.0), 'TP_WFB': (83.6, 33.0),
    'TP_IN1': (86.8, 33.0), 'TP_IN2': (90.0, 33.0), 'TP_FIELD_GND': (93.2, 33.0),
}
KEEPOUT = (17.55, 28.65, 27.55, 41.35)   # C3 antenna keep-out: no tracks, vias or pour on either layer


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def rect_poly(x0, y0, x1, y1):
    s = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        s.Append(mm(x), mm(y))
    s.SetClosed(True)
    return s


def tidy_reference(f):
    """Resistor references go inside the body; other references are placed later by place_references()."""
    name = f.GetFPID().GetLibItemName().wx_str()
    pads = list(f.Pads())
    if name.startswith('R_Axial') and len(pads) == 2:
        ref = f.Reference()
        a, b = pads[0].GetPosition(), pads[1].GetPosition()
        ref.SetPosition(pcbnew.VECTOR2I((a.x + b.x) // 2, (a.y + b.y) // 2))
        ref.SetTextAngleDegrees(90 if abs(a.x - b.x) < abs(a.y - b.y) else 0)
        ref.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        ref.SetTextThickness(mm(0.12))
        return True
    return False


def bbox_mm(box):
    return (pcbnew.ToMM(box.GetLeft()), pcbnew.ToMM(box.GetTop()), pcbnew.ToMM(box.GetRight()), pcbnew.ToMM(box.GetBottom()))


def courtyard(f):
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    return bbox_mm(c.BBox() if c.OutlineCount() else f.GetBoundingBox(False))


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def place_references(b, inside):
    """Put each remaining reference beside its part, at the first side clear of other parts and the edge."""
    fps = list(b.GetFootprints())
    boxes = {f.GetReference(): courtyard(f) for f in fps}
    taken = [boxes[r] for r in boxes] + [t for t in inside]
    placed = []
    for f in fps:
        r = f.GetReference()
        if r in inside_refs or f.Reference().GetLayer() != pcbnew.F_SilkS or not f.Reference().IsVisible():
            continue
        size = 0.8 if r.startswith(('TP', 'C', 'H')) else 1.0
        w, h = 0.75 * size * len(r) + 0.3, size + 0.3
        x0, y0, x1, y1 = boxes[r]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cands = []
        for dx in (0, -w / 2, w / 2, -w, w, -2 * w, 2 * w):
            cands += [(cx + dx, y0 - h / 2 - 0.15), (cx + dx, y1 + h / 2 + 0.15)]
        for dy in (0, -h, h, -2 * h, 2 * h):
            cands += [(x0 - w / 2 - 0.15, cy + dy), (x1 + w / 2 + 0.15, cy + dy)]
        best = None
        for x, y in cands:
            tb = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            if tb[0] < 0.5 or tb[1] < 0.5 or tb[2] > W - 0.5 or tb[3] > H - 0.5:
                continue
            if any(overlaps(tb, o) for k, o in boxes.items() if k != r) or any(overlaps(tb, o) for o in placed):
                continue
            best = (x, y, tb)
            break
        ref = f.Reference()
        ref.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        ref.SetTextThickness(mm(size * 0.15))
        ref.SetTextAngleDegrees(0)
        if best:
            ref.SetPosition(pt(best[0], best[1]))
            placed.append(best[2])
        else:
            print('no clear spot for the reference of', r)


inside_refs = set()


def main():
    path = str(ROOT / 'LoRaFlex.kicad_pcb')
    b = pcbnew.NewBoard(path)   # fresh board in this project: design settings come from LoRaFlex.kicad_pro
    b.SetCopperLayerCount(2)

    # outline
    for (x0, y0), (x1, y1) in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(x0, y0))
        s.SetEnd(pt(x1, y1))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.05))
        b.Add(s)

    # nets
    netmap = {}
    for name in sorted(d.nets()):
        n = pcbnew.NETINFO_ITEM(b, '/' + name)   # schematic local labels on the root sheet are named /NET
        b.Add(n)
        netmap[name] = n

    # footprints
    missing = []
    for p in d.PARTS:
        lib, name = p['fp'].split(':')
        f = pcbnew.FootprintLoad(LIB, name)
        if f is None:
            raise SystemExit('footprint not found: ' + p['fp'])
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        f.SetReference(p['ref'])
        f.SetValue(p['value'])
        if p['ref'] in PLACE:
            x, y, r = PLACE[p['ref']]
        elif p['ref'].startswith('TP') and p['value'] in PLACE_TP:
            (x, y), r = PLACE_TP[p['value']], 0
        else:
            missing.append(p['ref'])
            x, y, r = W + 10, 0, 0
        b.Add(f)
        f.SetExcludedFromBOM(not p['bom'])
        f.SetPath(pcbnew.KIID_PATH('/' + uid(p['ref'])))   # link to the schematic symbol
        f.SetSheetname('Root')
        f.SetSheetfile('LoRaFlex.kicad_sch')
        for fname, fval in (('Description', p['desc']), ('Population', p['pop'])):
            fld = f.GetField(fname) if f.HasField(fname) else None
            if fld is None:
                fld = pcbnew.PCB_FIELD(f, f.GetNextFieldOrdinal() if hasattr(f, 'GetNextFieldOrdinal') else 0, fname)
                fld.SetLayer(pcbnew.F_Fab)
                fld.SetVisible(False)
                f.Add(fld)
            fld.SetText(fval)
        f.SetPosition(pt(x, y))
        f.SetOrientationDegrees(r)
        for pad in f.Pads():
            num = pad.GetNumber()
            if num not in p['pins']:
                continue
            net = p['pins'][num]
            if net:
                pad.SetNet(netmap[net])
            else:   # no-connect pin: KiCad's own placeholder net, as Update PCB from Schematic assigns
                pname = p['names'].get(num, num)
                nc = pcbnew.NETINFO_ITEM(b, 'unconnected-(%s-%sPad%s)' % (p['ref'], '' if pname == num else pname + '-', num))
                b.Add(nc)
                pad.SetNet(nc)
        if tidy_reference(f):
            inside_refs.add(p['ref'])
    if missing:
        raise SystemExit('no placement for: ' + ' '.join(missing))

    place_references(b, [])

    # GND pour on both layers, 0.5 mm in from the edge
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(netmap['GND'])
        z.Outline().AddOutline(rect_poly(0.5, 0.5, W - 0.5, H - 0.5))
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.5))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)   # no floating copper islands
        z.SetZoneName('GND')
        b.Add(z)

    # C3 antenna keep-out, both layers
    k = pcbnew.ZONE(b)
    k.SetIsRuleArea(True)
    k.SetLayerSet(pcbnew.LSET.AllCuMask())
    k.SetDoNotAllowTracks(True)
    k.SetDoNotAllowVias(True)
    k.SetDoNotAllowZoneFills(True)
    k.SetDoNotAllowPads(False)
    k.SetDoNotAllowFootprints(False)
    k.SetZoneName('C3 antenna keep-out')
    k.Outline().AddOutline(rect_poly(*KEEPOUT))
    b.Add(k)

    # silkscreen identification
    for text, x, y, size in (('LoRaFlex Rev ' + d.REV, 84.0, 42.0, 1.5), ('C3 ANT KEEP-OUT', 22.55, 35.0, 0.8)):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(text)
        t.SetPosition(pt(x, y))
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(size * 0.15))
        b.Add(t)

    b.BuildConnectivity()
    pcbnew.SaveBoard(path, b)
    print('saved', path, len(list(b.GetFootprints())), 'footprints', len(netmap), 'nets')


if __name__ == '__main__':
    main()
