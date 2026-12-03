# -*- coding: utf-8 -*-
"""S3XY P4-CAN 最终工程全量审计（不依赖生成器内存数据，全部从落盘文件解析）。"""
import csv
import hashlib
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31"
BASE = os.path.join(ROOT, "PCB_S3XY")
GER = os.path.join(ROOT, "Gerber_S3XY_P4")
PCB = os.path.join(BASE, "S3XY_P4_CAN_v2.kicad_pcb")
ZIP = os.path.join(ROOT, "S3XY_P4_CAN_28.5x40_完整工程.zip")

REPORT = []
def chk(tag, ok, msg, level="FAIL"):
    REPORT.append((tag, bool(ok), msg, level))
    print(f"[{'PASS' if ok else level:4}] {tag}: {msg}")

def blocks(text, tag):
    """按括号平衡切出所有 (tag ...) 顶层块，返回 (start, end, body)。"""
    out = []
    pat = re.compile(r"\(" + re.escape(tag) + r"\s")
    for m in pat.finditer(text):
        s = m.start()
        d, i = 0, s
        while i < len(text):
            if text[i] == "(":
                d += 1
            elif text[i] == ")":
                d -= 1
                if d == 0:
                    i += 1
                    break
            i += 1
        out.append((s, i, text[s:i]))
    return out

with open(PCB, encoding="utf-8") as f:
    s = f.read()

# ---------------- 1. 层定义 / 板框 ----------------
layers = {int(m.group(1)): m.group(2) for m in re.finditer(r'\((\d+) "([^"]+)" (?:signal|user)\)', s)}
chk("layer B.Cu=31", layers.get(31) == "B.Cu", f"31 -> {layers.get(31)}")
chk("layer In1/In2", layers.get(1) == "In1.Cu" and layers.get(2) == "In2.Cu",
    f"1->{layers.get(1)}, 2->{layers.get(2)}")
chk("layer Edge.Cuts=44", layers.get(44) == "Edge.Cuts", f"44 -> {layers.get(44)}")

edges = [(float(a), float(b), float(c), float(d)) for a, b, c, d in re.findall(
    r'\(gr_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\).*?\(layer "Edge\.Cuts"\)', s)]
pts = [(a, b) for a, b, _, _ in edges] + [(c, d) for _, _, c, d in edges]
X0, X1 = min(p[0] for p in pts), max(p[0] for p in pts)
Y0, Y1 = min(p[1] for p in pts), max(p[1] for p in pts)
chk("board 28.5x40", abs((X1-X0)-28.5) < 1e-6 and abs((Y1-Y0)-40.0) < 1e-6,
    f"{X1-X0:.3f} x {Y1-Y0:.3f} mm, {len(edges)} edge lines")
deg = Counter()
for a, b, c, d in edges:
    deg[(a, b)] += 1
    deg[(c, d)] += 1
chk("outline closed", len(edges) == 4 and all(v == 2 for v in deg.values()),
    f"corners={len(deg)} degrees={sorted(deg.values())}")

# ---------------- 2. footprints / pads ----------------
fps = []
for st, en, body in blocks(s, "footprint"):
    m = re.match(r'\(footprint "([^"]+)" \(layer "([^"]+)"\).*?\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', body, re.S)
    if not m:
        continue
    fpx, fpy, fpr = float(m.group(3)), float(m.group(4)), float(m.group(5) or 0)
    ref = re.search(r'\(property "Reference" "([^"]+)"', body)
    val = re.search(r'\(property "Value" "([^"]+)"', body)
    pads = []
    for pm in re.finditer(
        r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\) '
        r'\(size ([-\d.]+) ([-\d.]+)\)(?: \(drill ([-\d.]+)\))? \(layers ([^)]*)\)'
        r'(?: \(net (\d+) "([^"]*)"\))?', body):
        px, py = float(pm.group(4)), float(pm.group(5))
        pads.append(dict(num=pm.group(1), type=pm.group(2), shape=pm.group(3),
                         rx=px, ry=py, w=float(pm.group(7)), h=float(pm.group(8)),
                         drill=float(pm.group(9)) if pm.group(9) else None,
                         layers=pm.group(10), nid=int(pm.group(11) or 0),
                         net=pm.group(12) or ""))
    fps.append(dict(fp=m.group(1), layer=m.group(2), x=fpx, y=fpy, rot=fpr,
                    ref=ref.group(1) if ref else "", val=val.group(1) if val else "",
                    pads=pads))

refs = [f["ref"] for f in fps]
chk("fp count 32", len(fps) == 32, f"{len(fps)} footprints")
chk("refs all present", all(refs), f"{sum(1 for r in refs if r)} / {len(fps)}")
chk("refs unique", len(set(refs)) == len(refs),
    f"unique={len(set(refs))} dup={[k for k,v in Counter(refs).items() if v>1]}")
chk("values all present", all(f["val"] for f in fps), f"{sum(1 for f in fps if f['val'])}/{len(fps)}")
chk("all rot=0", all(f["rot"] == 0 for f in fps),
    f"nonzero={[f['ref'] for f in fps if f['rot'] != 0]}")

allpads = [(f, p) for f in fps for p in f["pads"]]
chk("pad count 191", len(allpads) == 191,
    f"{len(allpads)} pads (188 元件焊盘 + 3 个 NPTH 安装孔)")

# KiCad 规范：footprint 内 pad (at x y) 是相对封装原点。检测是否误写绝对坐标。
abs_like, rel_like = [], []
for f, p in allpads:
    # 相对坐标应落在封装尺寸量级内（|rx|<10mm）；绝对坐标会接近 fpx/fpy（~100mm）
    if abs(p["rx"]) < 20 and abs(p["ry"]) < 20:
        rel_like.append((f["ref"], p["num"]))
    else:
        abs_like.append((f["ref"], p["num"], p["rx"], p["ry"]))
chk("pad coords relative (KiCad-spec)", len(abs_like) == 0,
    f"relative={len(rel_like)} absolute-looking={len(abs_like)} "
    f"e.g. {abs_like[:3]}", level="FAIL")

# 物理绝对位置 = 意图绝对坐标（当前 pad at 写的是绝对值，Gerber 也据此导出）
for f, p in allpads:
    p["ax"] = p["rx"] if abs_like else f["x"] + p["rx"]
    p["ay"] = p["ry"] if abs_like else f["y"] + p["ry"]

oob = [(f["ref"], p["num"], round(p["ax"], 2), round(p["ay"], 2))
       for f, p in allpads
       if p["ax"] - p["w"]/2 < X0-0.01 or p["ax"] + p["w"]/2 > X1+0.01
       or p["ay"] - p["h"]/2 < Y0-0.01 or p["ay"] + p["h"]/2 > Y1+0.01]
chk("pads inside outline", not oob, f"out-of-board={len(oob)} {oob[:5]}")

# 半孔是否真的在板边（邮票孔应中心落在板边线上）
cast = [f for f in fps if f["fp"].startswith("Connector:8xCastellated")]
if cast:
    ys = [p["ay"] for p in cast[0]["pads"]]
    chk("castellated pads on board edge", any(abs(y-Y1) < 0.6 for y in ys),
        f"pad y={sorted(set(round(y,2) for y in ys))}, bottom edge y={Y1:.1f}, "
        f"gap={Y1-max(ys):.2f}mm", level="WARN")

# ---------------- 3. segments / vias / zones ----------------
segs = [(float(a), float(b), float(c), float(d), e, int(n)) for a,b,c,d,e,n in re.findall(
    r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width [-\d.]+\) '
    r'\(layer "([FB])\.Cu"\) \(net (\d+)', s)]
vias = [(float(a), float(b), float(d), int(n)) for a,b,d,n in re.findall(
    r'\(via \(at ([-\d.]+) ([-\d.]+)\) \(size [-\d.]+\) \(drill ([-\d.]+)\) '
    r'\(layers "F\.Cu" "B\.Cu"\) \(net (\d+)', s)]
zones = re.findall(r'\(zone \(net (\d+) "([^"]+)"\) \(net_name "[^"]+"\) \(layer "([^"]+)"\)', s)
chk("segments 2837", len(segs) == 2837,
    f"{len(segs)} (2836 原始 + 1 段：C1+ 短路改道 2段->3段)")
chk("vias 194", len(vias) == 194, f"{len(vias)}")
chk("zones 3 (GND/3V3/GND)", len(zones) == 3 and zones[0][2] == "In1.Cu" and zones[1][2] == "In2.Cu",
    f"{[(z[1], z[2]) for z in zones]}")

seg_oob = [(a,b,c,d) for a,b,c,d,_,_ in segs
           if min(a,c) < X0-0.01 or max(a,c) > X1+0.01 or min(b,d) < Y0-0.01 or max(b,d) > Y1+0.01]
chk("segments inside outline", not seg_oob, f"out={len(seg_oob)} {seg_oob[:3]}")
via_oob = [(x,y) for x,y,_,_ in vias if not (X0 <= x <= X1 and Y0 <= y <= Y1)]
chk("vias inside outline", not via_oob, f"out={len(via_oob)} {via_oob[:3]}")

# ---------------- 4. 短路 / 连通性（基于 PCB 实际焊盘与走线）----------------
net_names = {int(m.group(1)): m.group(2) for m in re.finditer(r'\(net (\d+) "([^"]+)"\)', s)}
GND = next((k for k,v in net_names.items() if v == "GND"), 1)

def pad_hit(seg, p, f):
    x1,y1,x2,y2,lay,nid = seg
    if p["type"] == "np_thru_hole":
        return False                      # 非金属化孔无铜环
    # thru_hole 焊盘贯穿两层；SMD 只在 F
    if p["type"] != "thru_hole" and lay == "B":
        return False
    px, py = p["ax"], p["ay"]
    hw, hh = p["w"]/2-0.02, p["h"]/2-0.02
    steps = int(max(abs(x2-x1), abs(y2-y1))/0.05)+1
    for k in range(steps+1):
        x = x1+(x2-x1)*k/steps; y = y1+(y2-y1)*k/steps
        if px-hw <= x <= px+hw and py-hh <= y <= py+hh:
            return True
    return False

shorts = Counter()
for seg in segs:
    nid = seg[5]
    if nid in (0, GND):
        continue
    for f, p in allpads:
        if p["nid"] in (0, GND, nid):
            continue
        if pad_hit(seg, p, f):
            shorts[tuple(sorted((net_names.get(nid, "?"), p["net"])))] += 1
chk("no cross-net short", not shorts,
    f"{len(shorts)} short pairs: {list(shorts.items())[:6]}", level="WARN")

# 不同网络焊盘之间几何重叠（同层）——独立于走线的短路检查
overlap = []
for i, (fa, pa) in enumerate(allpads):
    if pa["type"] == "np_thru_hole" or pa["nid"] == 0: continue
    la = ("F", "B") if pa["type"] == "thru_hole" else ("F",)
    for fb, pb in allpads[i+1:]:
        if pb["type"] == "np_thru_hole" or pb["nid"] == 0: continue
        if pa["nid"] == pb["nid"]: continue
        lb = ("F", "B") if pb["type"] == "thru_hole" else ("F",)
        if not (set(la) & set(lb)): continue
        ox = min(pa["ax"]+pa["w"]/2, pb["ax"]+pb["w"]/2) - max(pa["ax"]-pa["w"]/2, pb["ax"]-pb["w"]/2)
        oy = min(pa["ay"]+pa["h"]/2, pb["ay"]+pb["h"]/2) - max(pa["ay"]-pa["h"]/2, pb["ay"]-pb["h"]/2)
        if ox > 0.01 and oy > 0.01:
            overlap.append((f'{fa["ref"]}.{pa["num"]}({net_names.get(pa["nid"])})',
                            f'{fb["ref"]}.{pb["num"]}({net_names.get(pb["nid"])})',
                            round(ox,3), round(oy,3)))
chk("no pad-to-pad overlap", not overlap,
    f"{len(overlap)} overlapping pad pairs: {overlap[:6]}", level="WARN")

# union-find 连通性
Q = 0.05
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
def q(x, y): return (int(round(x/Q)), int(round(y/Q)))

by_net = defaultdict(list)
for x1,y1,x2,y2,lay,nid in segs:
    union((lay,q(x1,y1)), (lay,q(x2,y2)))
    by_net[nid].append((x1,y1,x2,y2,lay))
# KiCad 的 (layers "F.Cu" "B.Cu") via 为贯穿孔，隐含连接 In1/In2 内层；
# 内电层是整板实心平面，需纳入连通性模型，否则 +3V3 会被误报为分裂。
for vx,vy,_,nid in vias:
    base = ("F", q(vx,vy))
    for l in ("In1", "In2", "B"):
        union(base, (l, q(vx,vy)))
PWR = next((k for k,v in net_names.items() if v == "+3V3"), 12)
for lay, nid in (("In1", GND), ("In2", PWR)):
    plane = (lay, "PLANE", nid)
    for vx,vy,_,vn in vias:
        if vn == nid:
            union(plane, (lay, q(vx,vy)))

netpads = defaultdict(list)
for f, p in allpads:
    if p["nid"]: netpads[p["nid"]].append((f, p))
bad = []
for nid, items in netpads.items():
    nm = net_names.get(nid, "?")
    if nm == "GND" or len(items) < 2:
        continue
    sets = []
    for f, p in items:
        reach = max(p["w"], p["h"])/2 + 0.3
        roots = set()
        for lay in (["F","B","In2"] if nm == "+3V3" else
                    (["F","B"] if p["type"] == "thru_hole" else ["F"])):
            pn = (lay, q(p["ax"], p["ay"]))
            for x1,y1,x2,y2,l in by_net.get(nid, []):
                if l != lay: continue
                for ex,ey in ((x1,y1),(x2,y2)):
                    if abs(ex-p["ax"]) <= reach and abs(ey-p["ay"]) <= reach:
                        union(pn, (lay,q(ex,ey)))
            for vx,vy,_,vn in vias:
                if vn == nid and abs(vx-p["ax"]) <= reach and abs(vy-p["ay"]) <= reach:
                    union(pn, (lay,q(vx,vy)))
            roots.add(find(pn))
        sets.append(roots)
    if not (set.intersection(*sets) if sets else set()):
        bad.append((nm, len(items)))
chk("all nets connected", not bad,
    f"unconnected={len(bad)} {bad[:12]}", level="WARN")

# ---------------- 5. SMT 清单 / 坐标文件交叉比对 ----------------
pnp_path = os.path.join(BASE, "SMT_PickAndPlace.csv")
with open(pnp_path, encoding="utf-8-sig") as f:
    pnp = list(csv.DictReader(f))
chk("PnP rows = 32", len(pnp) == 32, f"{len(pnp)} rows")
pm = {r["Ref"]: r for r in pnp}
mismatch = []
for f in fps:
    r = pm.get(f["ref"])
    if not r:
        mismatch.append((f["ref"], "missing")); continue
    ex, ey = round(f["x"]-X0, 3), round(Y1-f["y"], 3)
    if (abs(float(r["X(mm)"])-ex) > 1e-3 or abs(float(r["Y(mm)"])-ey) > 1e-3
        or r["Footprint"] != f["fp"] or r["Value"] != f["val"] or r["Layer"] != f["layer"]):
        mismatch.append((f["ref"], f'csv=({r["X(mm)"]},{r["Y(mm)"]}) pcb=({ex},{ey})'))
chk("PnP matches PCB", not mismatch, f"mismatch={len(mismatch)} {mismatch[:5]}")
chk("PnP coords in board", all(0 <= float(r["X(mm)"]) <= 28.5 and 0 <= float(r["Y(mm)"]) <= 40 for r in pnp),
    f"range X=[{min(float(r['X(mm)']) for r in pnp):.2f},{max(float(r['X(mm)']) for r in pnp):.2f}] "
    f"Y=[{min(float(r['Y(mm)']) for r in pnp):.2f},{max(float(r['Y(mm)']) for r in pnp):.2f}]")

bom_path = os.path.join(BASE, "SMT_BOM.csv")
with open(bom_path, encoding="utf-8-sig") as f:
    bom = list(csv.DictReader(f))
bom_refs = [x.strip() for r in bom for x in r["Refs"].split(",")]
chk("BOM refs == PCB refs", sorted(bom_refs) == sorted(refs),
    f"bom={len(bom_refs)} pcb={len(refs)} missing={set(refs)-set(bom_refs)} extra={set(bom_refs)-set(refs)}")
chk("BOM qty sum == 32", sum(int(r["Qty"]) for r in bom) == 32,
    f"sum={sum(int(r['Qty']) for r in bom)}, groups={len(bom)}")

# ---------------- 6. Gerber ----------------
gfiles = sorted(os.listdir(GER)) if os.path.isdir(GER) else []
modern = [n for n in gfiles if n.endswith(".gbr")]
trad = {"F_Cu":"GTL","In1_Cu":"G1L","In2_Cu":"G2L","B_Cu":"GBL","F_Mask":"GTS",
        "B_Mask":"GBS","F_Silkscreen":"GTO","B_Silkscreen":"GBO","F_Paste":"GTP",
        "B_Paste":"GBP","Edge_Cuts":"GKO"}
chk("Gerber 11 modern layers", len(modern) == 11, f"{len(modern)} .gbr files")
copy_bad = []
for a, b in trad.items():
    p1 = os.path.join(GER, f"S3XY_P4-{a}.gbr"); p2 = os.path.join(GER, f"S3XY_P4.{b}")
    if not (os.path.exists(p1) and os.path.exists(p2)) or open(p1,"rb").read() != open(p2,"rb").read():
        copy_bad.append(b)
chk("traditional copies identical", not copy_bad, f"mismatch={copy_bad}")
fmt_bad = []
coord_bad = []
for n in modern:
    b = open(os.path.join(GER, n), "rb").read().decode("ascii")
    if "%FSLAX46Y46*%" not in b or "%MOMM*%" not in b or not b.rstrip().endswith("M02*"):
        fmt_bad.append(n)
    if "%%" in b.replace("%%ADD", "@ADD"):  # 忽略 aperture 定义里的 %ADD
        pass
    for m in re.finditer(r"X(-?\d+)Y(-?\d+)D0[123]\*", b):
        x, y = int(m.group(1))/1e6, int(m.group(2))/1e6
        if not (-0.5 <= x <= 29.0 and -0.5 <= y <= 40.5):
            coord_bad.append((n, round(x,2), round(y,2)))
            break
chk("Gerber format valid", not fmt_bad, f"bad={fmt_bad}")
chk("Gerber coords in board", not coord_bad, f"out={coord_bad[:5]}")

drl = open(os.path.join(GER, "S3XY_P4-Drill.drl"), encoding="ascii").read()
hole_coords = re.findall(r"X(\d+)Y(\d+)", drl)
expected_holes = len(vias) + sum(1 for _, p in allpads if p["drill"])
chk("drill holes count", len(hole_coords) == expected_holes,
    f"drl={len(hole_coords)} pcb={expected_holes} (vias={len(vias)}+thru_hole={expected_holes-len(vias)})")

# ---------------- 7. ZIP ----------------
with zipfile.ZipFile(ZIP) as z:
    names = z.namelist()
    bad_crc = z.testzip()
    fw = z.read("Firmware/P4-CAN-Universal-v3.35.2.bin") if "Firmware/P4-CAN-Universal-v3.35.2.bin" in names else b""
    readme = z.read("PCB/README_对比与说明.txt").decode("utf-8")
chk("zip CRC", bad_crc is None, f"bad={bad_crc}, entries={len(names)}")
chk("zip has SMT files", all(any(k in n for n in names) for k in ["SMT_BOM.md","SMT_BOM.csv","SMT_PickAndPlace.csv"]),
    "3 SMT files packaged")
chk("firmware 32MB", len(fw) == 33554432, f"{len(fw)} bytes")
chk("README count 26+6", "26 个 SMT" in readme and "6 个非贴片件" in readme, "26+6 text")

# ---------------- 8. 工程级硬伤 ----------------
u1 = next((f for f in fps if f["ref"] == "U1"), None)
x1 = next((f for f in fps if f["ref"] == "X1"), None)
soic = [f for f in fps if "SOIC-8" in f["fp"]]
r120 = [f for f in fps if f["val"] in ("120", "120R", "120Ω") or "120" in f["val"]]
chk("U1 package vs real ESP32-P4", u1 and "QFN-104" in u1["fp"],
    f"PCB U1={u1['fp']} value={u1['val']}; 乐鑫官方为 QFN-104 10x10mm", level="WARN")
chk("X1 40MHz main crystal", x1 and "40" in x1["val"],
    f"PCB X1={x1['val']}; 官方硬件指南要求 40MHz 主晶振", level="WARN")
chk("SOIC-8 count 3 (screenshot)", len(soic) == 3,
    f"PCB SOIC-8={len(soic)} ({[f['ref'] for f in soic]}); 截图为 3 颗并排", level="WARN")
chk("no 120R termination", not r120,
    f"120R parts={[f['ref'] for f in r120]}; 官方明确要求移除 120Ω", level="WARN")
flash_psram = [f["ref"] for f in fps if any(k in f["val"].upper() for k in ("FLASH","PSRAM","1V8","1.8"))]
chk("Flash/PSRAM/1.8V present", bool(flash_psram),
    f"found={flash_psram}; ESP32-P4 需 32MB Flash + PSRAM + 独立 1.8V", level="WARN")

# ---------------- summary ----------------
print("\n" + "="*70)
cnt = Counter(r[3] if not r[1] else "PASS" for r in REPORT)
print(f"SUMMARY: PASS={sum(1 for r in REPORT if r[1])}, "
      f"FAIL={sum(1 for r in REPORT if not r[1] and r[3]=='FAIL')}, "
      f"WARN={sum(1 for r in REPORT if not r[1] and r[3]=='WARN')}")
print("FAILED / WARN ITEMS:")
for tag, ok, msg, lv in REPORT:
    if not ok:
        print(f"  [{lv}] {tag}: {msg}")
print("="*70)
