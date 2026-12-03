# -*- coding: utf-8 -*-
"""深度诊断：s-expression 语法完整性、短路几何定位、内电层平面感知连通性。"""
import os
import re
import sys
from collections import defaultdict, Counter

sys.stdout.reconfigure(encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(BASE, "S3XY_P4_CAN_v2.kicad_pcb")
s = open(PCB, encoding="utf-8").read()

# ---------- 1. 完整 s-expression 解析（能解析到底 = 语法合法）----------
def sexp_parse(t):
    stack, cur, buf = [], [], ""
    i, n = 0, len(t)
    def flush():
        nonlocal buf
        if buf.strip():
            cur.append(buf.strip()); buf = ""
    while i < n:
        c = t[i]
        if c == '"':                       # 字符串
            j = t.find('"', i+1)
            while j > 0 and t[j-1] == '\\':
                j = t.find('"', j+1)
            cur.append(t[i:j+1]); i = j+1
        elif c == '(':
            flush(); stack.append(cur); cur = []; i += 1
        elif c == ')':
            flush()
            if not stack: raise ValueError(f"多余的 ) @{i}")
            parent = stack.pop(); parent.append(cur); cur = parent; i += 1
        elif c in ' \t\r\n':
            flush(); i += 1
        else:
            buf += c; i += 1
    flush()
    if stack: raise ValueError(f"未闭合的 ( 共 {len(stack)} 层")
    return cur

try:
    tree = sexp_parse(s)
    top = tree[0] if tree else []
    print(f"[PASS] s-expression 完整解析：顶层 {len(tree)} 个 sexp，"
          f"root={top[0] if top else '?'}, 子节点 {len(top)-1}")
except ValueError as e:
    print(f"[FAIL] s-expression 解析失败：{e}")
    raise

# ---------- 2. footprint / pad / segment 数据 ----------
fps = []
def blocks(text, tag):
    pat = re.compile(r"\(" + re.escape(tag) + r"\s")
    for m in pat.finditer(text):
        st = m.start(); d = 0; i = st
        while i < len(text):
            if text[i] == "(": d += 1
            elif text[i] == ")":
                d -= 1
                if d == 0: i += 1; break
            i += 1
        yield text[st:i]

for body in blocks(s, "footprint"):
    m = re.match(r'\(footprint "([^"]+)" \(layer "([^"]+)"\).*?\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', body, re.S)
    fpx, fpy = float(m.group(3)), float(m.group(4))
    ref = re.search(r'\(property "Reference" "([^"]+)"', body)
    pads = []
    for pm in re.finditer(
        r'\(pad "([^"]*)" (smd|thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)(?: [-\d.]+)?\) '
        r'\(size ([-\d.]+) ([-\d.]+)\)(?: \(drill ([-\d.]+)\))? \(layers ([^)]*)\)'
        r'(?: \(net (\d+) "([^"]*)"\))?', body):
        pads.append(dict(num=pm.group(1), typ=pm.group(2),
                         x=fpx+float(pm.group(4)), y=fpy+float(pm.group(5)),
                         w=float(pm.group(6)), h=float(pm.group(7)),
                         nid=int(pm.group(10) or 0), net=pm.group(11) or ""))
    fps.append(dict(ref=ref.group(1) if ref else "?", x=fpx, y=fpy, pads=pads))

net_names = {int(a): b for a, b in re.findall(r'\(net (\d+) "([^"]+)"\)', s)}
segs = [(float(a),float(b),float(c),float(d),e,int(n)) for a,b,c,d,e,n in re.findall(
    r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width [-\d.]+\) '
    r'\(layer "([FB])\.Cu"\) \(net (\d+)', s)]
vias = [(float(a),float(b),int(n)) for a,b,n in re.findall(
    r'\(via \(at ([-\d.]+) ([-\d.]+)\) \(size [-\d.]+\) \(drill [-\d.]+\) '
    r'\(layers "F\.Cu" "B\.Cu"\) \(net (\d+)', s)]
GND = next(k for k,v in net_names.items() if v == "GND")
allpads = [(f,p) for f in fps for p in f["pads"]]

# ---------- 3. C1+ / CH 短路几何定位 ----------
def hit(seg, p):
    x1,y1,x2,y2,lay,nid = seg
    if p["typ"] != "thru_hole" and lay == "B": return False
    hw,hh = p["w"]/2-0.02, p["h"]/2-0.02
    steps = int(max(abs(x2-x1),abs(y2-y1))/0.05)+1
    for k in range(steps+1):
        x=x1+(x2-x1)*k/steps; y=y1+(y2-y1)*k/steps
        if p["x"]-hw<=x<=p["x"]+hw and p["y"]-hh<=y<=p["y"]+hh:
            return True
    return False

print("\n=== 短路对明细（层感知）===")
found = []
for seg in segs:
    nid = seg[5]
    if nid in (0,GND): continue
    for f,p in allpads:
        if p["nid"] in (0,GND,nid): continue
        if hit(seg,p):
            found.append((net_names.get(nid,"?"), p["net"], f["ref"], p["num"],
                          round(p["x"],3), round(p["y"],3), seg[:5]))
for r in found:
    print(f"  seg_net={r[0]:<8} pad_net={r[1]:<8} {r[2]}.{r[3]} "
          f"@({r[4]:.3f},{r[5]:.3f}) seg={r[6]}")

# 检查这些焊盘/线段是否真的属于不同网络且在同一物理层
print(f"\n  共 {len(found)} 处命中；去重后网络对 = "
      f"{set(tuple(sorted((r[0],r[1]))) for r in found)}")

# ---------- 4. 内电层平面感知连通性 ----------
# KiCad 的 (layers "F.Cu" "B.Cu") via 是贯穿孔，会连接 In1/In2 内层。
# In2.Cu 是整板实心 +3V3 平面；因此所有 +3V3 过孔在物理上通过内电层互通。
Q = 0.05
parent = {}
def find(a):
    parent.setdefault(a,a)
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[ra]=rb
def q(x,y): return (int(round(x/Q)),int(round(y/Q)))

by_net=defaultdict(list)
for x1,y1,x2,y2,lay,nid in segs:
    union((lay,q(x1,y1)),(lay,q(x2,y2)))
    by_net[nid].append((x1,y1,x2,y2,lay))
# 每个 via 把所有层（含内层平面）在孔位连成一点
VIA_LAYERS = ["F","In1","In2","B"]
for vx,vy,nid in vias:
    base = ("F",q(vx,vy))
    for l in VIA_LAYERS[1:]:
        union(base,(l,q(vx,vy)))
# 内电层整板平面：同网络的所有 In1/In2 点视为同一节点
for lay,nid in (("In1",GND),("In2",next(k for k,v in net_names.items() if v=="+3V3"))):
    plane = (lay,"PLANE",nid)
    for vx,vy,vn in vias:
        if vn==nid: union(plane,(lay,q(vx,vy)))
    for x1,y1,x2,y2,l in by_net.get(nid,[]):
        pass

netpads=defaultdict(list)
for f,p in allpads:
    if p["nid"]: netpads[p["nid"]].append((f,p))
bad=[]
for nid,items in netpads.items():
    nm=net_names.get(nid,"?")
    if nm=="GND" or len(items)<2: continue
    sets=[]
    for f,p in items:
        reach=max(p["w"],p["h"])/2+0.3
        roots=set()
        layers = ["F","B","In2"] if nm=="+3V3" else (["F","B"] if p["typ"]=="thru_hole" else ["F"])
        for lay in layers:
            pn=(lay,q(p["x"],p["y"]))
            for x1,y1,x2,y2,l in by_net.get(nid,[]):
                if l!=lay: continue
                for ex,ey in ((x1,y1),(x2,y2)):
                    if abs(ex-p["x"])<=reach and abs(ey-p["y"])<=reach:
                        union(pn,(lay,q(ex,ey)))
            for vx,vy,vn in vias:
                if vn==nid and abs(vx-p["x"])<=reach and abs(vy-p["y"])<=reach:
                    union(pn,(lay,q(vx,vy)))
            roots.add(find(pn))
        sets.append(roots)
    if not (set.intersection(*sets) if sets else set()):
        bad.append((nm,len(items)))
print("\n=== 平面感知连通性 ===")
print(f"  未连通网络: {len(bad)} {bad[:10]}")
print("  注：In2.Cu 为整板实心 +3V3 平面，via 为贯穿孔（F.Cu↔B.Cu 隐含贯穿内层）")

# ---------- 5. 半孔位置 ----------
cast=[f for f in fps if f["ref"]=="P1"]
print("\n=== 半孔几何 ===")
if cast:
    ys=sorted(set(round(p["y"],3) for p in cast[0]["pads"]))
    xs=sorted(round(p["x"],3) for p in cast[0]["pads"])
    print(f"  P1 焊盘 y={ys}, 板底边 y=140.0, 距边 {140-max(ys):.2f}mm")
    print(f"  P1 焊盘 x={xs}, 跨距 {max(xs)-min(xs):.3f}mm（截图标注 22.630mm）")
    edge_arcs = len(re.findall(r'\(gr_arc', s))
    print(f"  Edge.Cuts 中的 gr_arc（半孔缺口）= {edge_arcs}  -> "
          f"{'有半孔轮廓' if edge_arcs else '仅矩形板框，无半圆缺口'}")
