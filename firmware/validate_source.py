"""Independent static source checks. Native KiCad zone fill/ERC/DRC are still required.
Run against this project's PCB as supplied.
"""
from collections import defaultdict
from pathlib import Path
import math
from kicad_reader import load_sexpr, items, item, value, prop, net_name, pad_geometry, pad_distance, point_segment_distance
EXPECTED_PADS = 278  # through-hole pads with a schematic pin

ROOT = Path(__file__).resolve().parents[1]
b = load_sexpr(ROOT/'LoRaFlex.kicad_pcb')
s = load_sexpr(ROOT/'LoRaFlex.kicad_sch')
assert b[0] == 'kicad_pcb' and s[0] == 'kicad_sch'
nets = {n[1]: n[2] for n in items(b, 'net') if len(n) == 3}
footprints = {prop(fp,'Reference'):fp for fp in items(b,'footprint')}
libs = {lib[1]:lib for lib in items(item(s,'lib_symbols'),'symbol')}
# Schematic-only power flags mark where supplies enter and have no PCB footprint.
# Exempt only genuine ones; any other hidden (#) reference is an error.
symbols = items(s,'symbol')
flags = [x for x in symbols if prop(x,'Reference').startswith('#')]
for x in flags:
    ref = prop(x,'Reference')
    assert value(x,'lib_id') == 'LoRaFlex:PWR_FLAG', (ref, 'unexpected hidden reference')
    assert value(x,'on_board') == 'no' and value(x,'in_bom') == 'no', (ref, 'power flag marked physical')
    assert not prop(x,'Footprint'), (ref, 'power flag has a footprint')
instances = {prop(x,'Reference'):x for x in symbols if x not in flags}

# Embedded symbol copies must match the project library: pin numbers, names and electrical types.
def pin_table(sym):
    return sorted((value(p,'number'), value(p,'name'), p[1])
                  for unit in items(sym,'symbol') for p in items(unit,'pin'))
local = {x[1]: x for x in items(load_sexpr(ROOT/'LoRaFlex.kicad_sym'), 'symbol')}
for name, sym in libs.items():
    lib, _, part = name.partition(':')
    assert lib == 'LoRaFlex' and part in local, (name, 'not in project library')
    assert pin_table(sym) == pin_table(local[part]), (name, 'embedded pins differ from library')

def pt(x, y): return (round(float(x), 5), round(float(y), 5))
def coords(node, name): return pt(*item(node,name)[1:3])

def add_edge(graph,a,c):
    graph[a].add(c); graph[c].add(a)

def reach(graph,a):
    seen={a}; todo=[a]
    while todo:
        for n in graph[todo.pop()]:
            if n not in seen: seen.add(n); todo.append(n)
    return seen

# Derive the schematic pin connectivity from actual pin locations, wires and labels.
graph=defaultdict(set)
labels=defaultdict(set)
for wire in items(s,'wire'):
    pts=item(wire,'pts'); xy=[pt(*p[1:3]) for p in pts[1:]]
    for p,q in zip(xy,xy[1:]): add_edge(graph,p,q)
for label in items(s,'label'): labels[coords(label,'at')].add('/'+label[1])
nc={coords(x,'at') for x in items(s,'no_connect')}
expected={}; pad_locations={}
for ref,inst in instances.items():
    fp=footprints[ref]; lib=libs[value(inst,'lib_id')]; sx,sy=coords(inst,'at')
    assert float(item(inst,'at')[3])==0, f'Unsupported symbol rotation: {ref}'
    assert ('dnp' in item(fp,'attr',[])) == (value(inst,'dnp')=='yes'), (ref,'DNP mismatch')
    assert value(fp,'path').rsplit('/',1)[-1]==value(inst,'uuid'),(ref,'symbol association')
    for sym in items(lib,'symbol'):
        for p in items(sym,'pin'):
            pn=value(p,'number'); name=value(p,'name'); x,y=coords(p,'at')
            pos=pt(sx+x,sy-y)
            if pos in nc:
                assert not labels[pos] and not graph[pos],(ref,pn,'no-connect pin has wire or label')
                expected[(ref,pn)] = f'unconnected-({ref}-{name}-Pad{pn})'
            else:
                names=set().union(*(labels[q] for q in reach(graph,pos)))
                assert len(names)==1,(ref,pn,names)
                expected[(ref,pn)]=names.pop()
actual={}
geometry={(g['ref'],g['num']):g for g in pad_geometry(b)}
for ref,fp in footprints.items():
    if ref not in instances:
        assert 'board_only' in item(fp,'attr',[]),ref
        continue
    for p in items(fp,'pad'):
        if p[2]!='thru_hole':continue
        actual[(ref,p[1])]=net_name(p,nets)
assert actual==expected, [(k,actual.get(k),expected.get(k)) for k in actual.keys()|expected.keys() if actual.get(k)!=expected.get(k)]
assert len(actual)==EXPECTED_PADS and len(nc)==11, (len(actual), len(nc))  # Ra-02 DIO2-5, J20 and J25 NC positions
assert {k for k,n in actual.items() if n.startswith('unconnected-(')} == {('J2',str(i)) for i in (7,8,10,11)} | {('J20',str(i)) for i in (2,4,6,8)} | {('J25',str(i)) for i in (2,4,6)}
dnp=sum(value(x,'dnp')=='yes' for x in instances.values())
print(f'PASS: {len(actual)} schematic pins and PCB pads agree by source inspection; {len(nc)} intentional no-connects have distinct nets; {dnp} DNP attributes and symbol associations agree.')

# Check that every net is one connected piece of tracks, vias and pads, using exact
# geometry (rotated pad shapes, track end points). Copper zones are not counted.
TOL=0.001
segs=[(net_name(t,nets),value(t,'layer'),*coords(t,'start'),*coords(t,'end'),float(value(t,'width'))) for t in items(b,'segment')]
vias=[(net_name(v,nets),*coords(v,'at'),float(item(v,'size')[1])) for v in items(b,'via')]
def connected(net):
    nodes=[('pad',g) for k,g in geometry.items() if k in actual and actual[k]==net]
    nodes+=[('seg',x) for x in segs if x[0]==net]+[('via',x) for x in vias if x[0]==net]
    parent=list(range(len(nodes)))
    def find(i):
        while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
        return i
    def ends(s): return ((s[2],s[3]),(s[4],s[5]))
    def touch(a,b2):
        (ka,x),(kb,y)=a,b2
        if ka==kb and ka in ('pad','via'): return False
        if ka!='seg' and kb=='seg': (ka,x),(kb,y)=(kb,y),(ka,x)
        if ka=='seg' and kb=='seg':
            return x[1]==y[1] and (any(point_segment_distance(*p,*y[2:6])<=y[6]/2+TOL for p in ends(x)) or
                                    any(point_segment_distance(*p,*x[2:6])<=x[6]/2+TOL for p in ends(y)))
        # A track joins a pad or via if a track end lies on it, or its centre (anchor) lies on the track.
        if ka=='seg' and kb=='pad':
            return any(pad_distance(y,*p)<=TOL for p in ends(x)) or point_segment_distance(y['x'],y['y'],*x[2:6])<=x[6]/2+TOL
        if ka=='seg' and kb=='via':
            return any(math.dist(p,y[1:3])<=y[3]/2+TOL for p in ends(x)) or point_segment_distance(*y[1:3],*x[2:6])<=x[6]/2+TOL
        v,pd=(x,y) if ka=='via' else (y,x)
        return pad_distance(pd,*v[1:3])<=TOL
    for i in range(len(nodes)):
        for j in range(i+1,len(nodes)):
            if find(i)!=find(j) and touch(nodes[i],nodes[j]): parent[find(i)]=find(j)
    return len({find(i) for i in range(len(nodes))})
functional=sorted(n for n in set(actual.values()) if not n.startswith('unconnected-('))
for n in functional:
    assert connected(n)==1,(n,'not one connected piece of tracks, vias and pads')
for k in [('U3','10'),('J4','2'),('J5','2'),('J9','2')]:
    g=geometry[k]; assert actual[k]=='/GND'
    # These pads may attach to the pour with one spoke (LoRaFlex.kicad_dru), so a routed ground track must reach them.
    assert any(s[0]=='/GND' and (min(pad_distance(g,*p) for p in ((s[2],s[3]),(s[4],s[5])))<=TOL or
               point_segment_distance(g['x'],g['y'],*s[2:6])<=s[6]/2+TOL) for s in segs),(k,'no explicit ground track')
print(f'PASS: all {len(functional)} functional nets are single connected pieces of tracks/vias/pads; the four one-spoke GND pads have explicit ground tracks. No copper-zone fill assumed.')

# Check four mechanical footprints against their local library and preserve geometry.
mount=load_sexpr(ROOT/'LoRaFlex.pretty/MountingHole_3.2mm_M3_Local.kicad_mod')
for ref,xy in {'H1':(4.0,4.0),'H2':(106.0,4.0),'H3':(4.0,76.0),'H4':(106.0,76.0)}.items():
    fp=footprints[ref];assert fp[1]=='LoRaFlex:'+mount[1] and coords(fp,'at')==xy
    p=item(fp,'pad');q=item(mount,'pad')
    assert p[1:4]==q[1:4] and p[2]=='np_thru_hole'
    for key in ('at','size','drill','layers'):assert item(p,key)==item(q,key),(ref,key)
    assert value(p,'drill')=='3.2' and item(fp,'attr')==item(mount,'attr')
print('PASS: H1-H4 use the matching local 3.2mm NPTH library footprint; 4 mm from each corner of the 110 x 80 mm board.')
print('LIMIT: native KiCad parsing, copper refill, ERC, DRC, and physical verification have not been replaced by these checks.')
