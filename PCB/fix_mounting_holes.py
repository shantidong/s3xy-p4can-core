# -*- coding: utf-8 -*-
"""给 3 个 MountingHole 封装补上真正的 NPTH 3.2mm 孔。

原文件里这 3 个封装只有 F.CrtYd 外框线，没有 (pad ...) 元素，
导致 Gerber 钻孔文件只有 0.3/0.8mm 两种刀具，板厂不会钻出安装孔。
用 np_thru_hole（非金属化）避免与相邻电池触点铜箔短路。
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(BASE, "S3XY_P4_CAN_v2.kicad_pcb")
s = open(PCB, encoding="utf-8").read()

pat = re.compile(r'\(footprint\s')
out, last, n = [], 0, 0
for m in pat.finditer(s):
    st = m.start(); d = 0; i = st
    while i < len(s):
        if s[i] == "(": d += 1
        elif s[i] == ")":
            d -= 1
            if d == 0: i += 1; break
        i += 1
    body = s[st:i]
    out.append(s[last:st]); last = i
    if "MountingHole:MountingHole_3.2mm_M3" not in body:
        out.append(body); continue
    if "(pad " in body:
        out.append(body); continue           # 已有焊盘则跳过（幂等）
    ref = re.search(r'\(property "Reference" "([^"]+)"', body)
    ref = ref.group(1) if ref else f"MH{n+1}"
    pad = (f'\n  (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) '
           f'(layers "*.Cu" "*.Mask") (uuid "npth-{ref.lower()}-3p2"))')
    close = body.rfind(")")
    body = body[:close] + pad + "\n" + body[close:]
    n += 1
    out.append(body)
out.append(s[last:])
new = "".join(out)
assert n == 3, f"期望修 3 个安装孔，实际 {n}"
open(PCB, "w", encoding="utf-8").write(new)
print(f"补齐 {n} 个 NPTH 3.2mm 孔；PCB pad 总数 {len(re.findall(r'\(pad ', new))}")
