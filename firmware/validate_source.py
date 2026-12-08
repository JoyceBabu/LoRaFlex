"""Independent static source checks. Native KiCad zone fill/ERC/DRC are still required.
Run against this project's PCB as supplied; graph checks use its 0.635mm routing grid.
"""
from collections import defaultdict
from pathlib import Path
import math
from kicad_reader import load_sexpr, items, item, value, prop, net_name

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
for ref,fp in footprints.items():
    if ref not in instances:
        assert 'board_only' in item(fp,'attr',[]),ref
        continue
    x,y=coords(fp,'at')
    a=item(fp,'at'); assert len(a)==3 or float(a[3])==0,ref
    for p in items(fp,'pad'):
        if p[2]!='thru_hole':continue
        px,py=coords(p,'at'); key=(ref,p[1]); n=net_name(p,nets)
        actual[key]=n; pad_locations[key]=pt(x+px,y+py)
assert actual==expected, [(k,actual.get(k),expected.get(k)) for k in actual.keys()|expected.keys() if actual.get(k)!=expected.get(k)]
assert len(actual)==244 and len(nc)==64
assert {k for k,n in actual.items() if n.startswith('unconnected-(')} == {('J12',str(i)) for i in range(1,61)} | {('J2',str(i)) for i in (7,8,10,11)}
print('PASS: 244 schematic pins and PCB pads agree by source inspection; 64 intentional no-connects have distinct nets; 16 DNP attributes and symbol associations agree.')

# Check each routed net by subdividing tracks on the original routing lattice.
# Through-hole pads and vias connect the two layers. No unfilled zone is counted.
G=defaultdict(lambda:defaultdict(set)); layer_names=('F.Cu','B.Cu'); attached=set()

def gridxy(x,y):
    u,v=round(x/.635),round(y/.635)
    assert math.isclose(u*.635,x,abs_tol=.00002) and math.isclose(v*.635,y,abs_tol=.00002),(x,y,'off original routing grid')
    return u,v

for k,n in actual.items():
    x,y=gridxy(*pad_locations[k]);add_edge(G[n],(0,x,y),(1,x,y))
for v in items(b,'via'):
    n=net_name(v,nets);x,y=gridxy(*coords(v,'at'));add_edge(G[n],(0,x,y),(1,x,y))
for t in items(b,'segment'):
    n=net_name(t,nets);l=layer_names.index(value(t,'layer'))
    x,y=gridxy(*coords(t,'start'));X,Y=gridxy(*coords(t,'end'))
    assert x==X or y==Y or abs(X-x)==abs(Y-y),'non-lattice segment'
    attached.update(((n,l,x,y),(n,l,X,Y)))
    dx=(X>x)-(X<x);dy=(Y>y)-(Y<y)
    while (x,y)!=(X,Y):
        add_edge(G[n],(l,x,y),(l,x+dx,y+dy));x+=dx;y+=dy
for n in sorted(set(actual.values())):
    locs=[gridxy(*pad_locations[k]) for k,v in actual.items() if v==n]
    start=(0,*locs[0]);seen=reach(G[n],start)
    assert all((0,*p) in seen for p in locs),(n,'unconnected pads')
    assert set(G[n]) <= seen,(n,'disconnected route fragment')
for k in [('U3','10'),('J2','16'),('J4','2')]:
    x,y=gridxy(*pad_locations[k]);assert actual[k]=='/GND' and ('/GND',1,x,y) in attached
print('PASS: all 54 functional nets are routed by tracks/vias; all three targeted pads have an explicit B.Cu ground trace. No copper-zone fill assumed.')

# Check four mechanical footprints against their local library and preserve geometry.
mount=load_sexpr(ROOT/'LoRaFlex.pretty/MountingHole_3.2mm_M3_Local.kicad_mod')
for ref,xy in {'H1':(3.175,3.175),'H2':(98.425,3.175),'H3':(3.175,73.025),'H4':(98.425,73.025)}.items():
    fp=footprints[ref];assert fp[1]=='LoRaFlex:'+mount[1] and coords(fp,'at')==xy
    p=item(fp,'pad');q=item(mount,'pad')
    assert p[1:4]==q[1:4] and p[2]=='np_thru_hole'
    for key in ('at','size','drill','layers'):assert item(p,key)==item(q,key),(ref,key)
    assert value(p,'drill')=='3.2' and item(fp,'attr')==item(mount,'attr')
print('PASS: H1-H4 use the matching local 3.2mm NPTH library footprint; original coordinates retained.')
print('LIMIT: native KiCad parsing, copper refill, ERC, DRC, and physical verification have not been replaced by these checks.')
