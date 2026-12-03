# -*- coding: utf-8 -*-
"""Connectivity + layer-aware short verification for S3XY_P4_CAN_v2.kicad_pcb"""
import re, sys, math
from collections import defaultdict
sys.path.insert(0,'.')
import gen_s3xy_v2 as B
s=open(B.OUT,encoding='utf-8').read()

# parse segments (with layer)
segs=[]
for m in re.finditer(r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width [-\d.]+\) \(layer "(F|B)\.Cu"\) \(net (\d+)',s):
    segs.append((float(m.group(1)),float(m.group(2)),float(m.group(3)),float(m.group(4)),m.group(5),int(m.group(6))))
vias=[]
for m in re.finditer(r'\(via \(at ([-\d.]+) ([-\d.]+)\).*?\(net (\d+)',s):
    vias.append((float(m.group(1)),float(m.group(2)),int(m.group(3))))

# ---- short check (layer-aware) ----
def hit(seg,p):
    x1,y1,x2,y2,layer,nid=seg
    if not p['th'] and layer!='F': return False
    px,py=p['x'],p['y']; hw=p['w']/2-0.02; hh=p['h']/2-0.02
    steps=int(max(abs(x2-x1),abs(y2-y1))/0.05)+1
    for k in range(steps+1):
        x=x1+(x2-x1)*k/steps; y=y1+(y2-y1)*k/steps
        if px-hw<=x<=px+hw and py-hh<=y<=py+hh: return True
    return False
GND=B.net('GND')
shorts={}
for seg in segs:
    nid=seg[5]
    if nid==GND: continue
    for p in B.PADS:
        if p['nid'] in (0,GND,nid): continue
        if hit(seg,p):
            shorts.setdefault((B.net_names[nid],p['net']),0)
            shorts[(B.net_names[nid],p['net'])]+=1
print('=== SHORTS (layer-aware) ===',len(shorts),'pairs')
for r,c in sorted(shorts.items(),key=lambda x:-x[1])[:12]: print('  ',r,c)

# ---- connectivity via union-find ----
Q=0.05
def q(x,y): return (int(round(x/Q)),int(round(y/Q)))
parent={}
def find(a):
    parent.setdefault(a,a)
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[ra]=rb
seg_by_net=defaultdict(list)
for x1,y1,x2,y2,lay,nid in segs:
    union((lay,q(x1,y1)),(lay,q(x2,y2)))
    seg_by_net[nid].append((x1,y1,x2,y2,lay))
for vx,vy,nid in vias:
    union(('F',q(vx,vy)),('B',q(vx,vy)))
netpads=defaultdict(list)
for p in B.PADS:
    if p['nid']: netpads[p['nid']].append(p)
bad=[]
for nid,pads in netpads.items():
    nm=B.net_names[nid]
    if nm=='GND' or len(pads)<2: continue
    rootmap={}
    for p in pads:
        reach=max(p['w'],p['h'])/2+0.3
        roots=[]
        for lay in (['F','B'] if p['th'] else ['F']):
            pn=(lay,q(p['x'],p['y']))
            for x1,y1,x2,y2,l in seg_by_net.get(nid,[]):
                if l!=lay: continue
                for ex,ey in ((x1,y1),(x2,y2)):
                    if abs(ex-p['x'])<=reach and abs(ey-p['y'])<=reach:
                        union(pn,(lay,q(ex,ey)))
            for vx,vy,vn in vias:
                if vn==nid and abs(vx-p['x'])<=reach and abs(vy-p['y'])<=reach:
                    union(pn,('F',q(vx,vy)))
            for vx,vy,vn in vias:
                if vn==nid and abs(vx-p['x'])<=reach and abs(vy-p['y'])<=reach:
                    union(pn,('B',q(vx,vy)))
            roots.append(find(pn))
        rootmap[id(p)]=roots
    # a net is connected if all pads share at least one common root across their layer-roots
    sets=[set(rootmap[id(p)]) for p in pads]
    common=set.intersection(*sets) if sets else set()
    ok=bool(common)
    if not ok: bad.append((nm,len(pads)))
print('=== UNCONNECTED NETS ===',len(bad))
for x in bad[:15]: print('  ',x)
print('=== STATS ===')
print('footprints=%d pads=%d segments=%d vias=%d zones=3'%(s.count('(footprint'),s.count('(pad '),len(segs),len(vias)))
# ref uniqueness
refs=re.findall(r'\(property "Reference" "([^"]+)"',s)
print('refs=%d unique=%d'%(len(refs),len(set(refs))))
