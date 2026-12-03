# -*- coding: utf-8 -*-
"""给缺失 Reference 的封装分配规范位号并写回 KiCad PCB。"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(BASE, "S3XY_P4_CAN_v2.kicad_pcb")

with open(PCB, encoding="utf-8") as f:
    txt = f.read()

starts = [m.start() for m in re.finditer(r'\(footprint "', txt)]

# 先收集已有位号
used = set()
for m in re.finditer(r'\(property "Reference" "([^"]+)"', txt):
    used.add(m.group(1))

def prefix_for(fp, val):
    if fp.startswith("MountingHole"): return "MH"
    if fp.startswith("Connector"):    return "P"
    if fp.startswith("Battery"):      return "BT"
    if fp.startswith("TestPoint"):    return "TP"
    if "C_0402" in fp:                return "C"
    if "R_0402" in fp:                return "R"
    if fp.startswith("Crystal"):      return "Y"
    return "U"

counters = {}
out = []
last = 0
for s in starts:
    # 找本 footprint 块的结束：下一个 footprint 起点或文件尾（简化：用括号平衡）
    depth, i = 0, s
    while i < len(txt):
        if txt[i] == "(": depth += 1
        elif txt[i] == ")":
            depth -= 1
            if depth == 0:
                i += 1
                break
        i += 1
    block = txt[s:i]
    out.append(txt[last:s])
    last = i

    if '(property "Reference"' in block:
        out.append(block)
        continue

    mfp = re.match(r'\(footprint "([^"]+)"', block)
    fp = mfp.group(1) if mfp else ""
    mval = re.search(r'\(property "Value" "([^"]*)"', block)
    val = mval.group(1) if mval else ""
    mat = re.search(r'\(property "Value" "[^"]*" \(at ([\d.]+) ([\d.]+) ([\d.]+)\)', block)
    ax, ay, ar = (mat.group(1), mat.group(2), mat.group(3)) if mat else ("0", "0", "0")

    pre = prefix_for(fp, val)
    n = counters.get(pre, 0) + 1
    while f"{pre}{n}" in used:
        n += 1
    counters[pre] = n
    ref = f"{pre}{n}"
    used.add(ref)

    prop = (
        f'\n    (property "Reference" "{ref}" (at {ax} {ay} {ar}) (layer "F.SilkS")'
        f' (uuid "ref-{ref}")'
        f' (effects (font (size 0.65 0.65) (thickness 0.10))))'
    )
    # 插到 Value 属性之前
    if mval:
        pos = mval.start()
        # 回退到该 property 行首
        ls = block.rfind("\n", 0, pos) + 1
        block = block[:ls] + prop.lstrip("\n") + "\n" + block[ls:]
    else:
        close = block.rfind(")")
        block = block[:close] + prop + "\n  " + block[close:]
    out.append(block)

out.append(txt[last:])
new = "".join(out)
with open(PCB, "w", encoding="utf-8") as f:
    f.write(new)

print(f"修复完成：新增 {sum(counters.values())} 个位号 -> {dict(counters)}")
print("当前 Reference 总数:", new.count('(property "Reference"'))
