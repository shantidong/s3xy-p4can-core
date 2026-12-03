# -*- coding: utf-8 -*-
"""把 footprint 内 pad 的 (at x y) 从绝对坐标改为 KiCad 规范要求的相对封装原点坐标。

修复前：pad at 写的是绝对板坐标（如 103.2 134.4），KiCad 会解释为相对偏移，
        导致焊盘叠加到 footprint at (114.5 134.4) 上，整体飞出板外。
修复后：pad at = 绝对坐标 - footprint at，物理绝对位置保持不变。
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(BASE, "S3XY_P4_CAN_v2.kicad_pcb")

with open(PCB, encoding="utf-8") as f:
    s = f.read()

# 按括号平衡切出所有 footprint 块
fps = []
pat = re.compile(r'\(footprint\s')
for m in pat.finditer(s):
    st = m.start(); d = 0; i = st
    while i < len(s):
        if s[i] == "(": d += 1
        elif s[i] == ")":
            d -= 1
            if d == 0:
                i += 1; break
        i += 1
    fps.append((st, i, s[st:i]))

out, last, changed = [], 0, 0
for st, en, body in fps:
    out.append(s[last:st]); last = en
    m = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', body[:400])
    fpx, fpy = float(m.group(1)), float(m.group(2))
    rot = float(m.group(3) or 0)
    assert rot == 0, "仅支持 rot=0，否则需做坐标旋转"

    # 只替换 pad 自己的 (at ... )，保留后面的 (size ...)/(drill ...) 等
    def repl(pm):
        global changed
        num, typ, shape, x, y, extra = (pm.group(1), pm.group(2), pm.group(3),
                                        float(pm.group(4)), float(pm.group(5)), pm.group(6) or "")
        rx, ry = round(x - fpx, 6), round(y - fpy, 6)
        changed += 1
        return (f'(pad "{num}" {typ} {shape} (at {rx:g} {ry:g}{extra})')

    body2 = re.sub(
        r'\(pad "([^"]*)" (smd|thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)',
        repl, body)
    out.append(body2)
out.append(s[last:])
new = "".join(out)

# 校验：转换后相对坐标量级合理
pads = re.findall(r'\(pad "[^"]*" (?:smd|thru_hole) \w+ \(at ([-\d.]+) ([-\d.]+)', new)
big = [(x, y) for x, y in pads if abs(float(x)) > 20 or abs(float(y)) > 20]
assert not big, f"仍有疑似绝对坐标: {big[:5]}"
assert len(pads) == 188, f"pad 数变化: {len(pads)}"

with open(PCB, "w", encoding="utf-8") as f:
    f.write(new)
print(f"修复 {changed} 个 pad 坐标；相对坐标范围 "
      f"x=[{min(float(x) for x,_ in pads):.2f},{max(float(x) for x,_ in pads):.2f}] "
      f"y=[{min(float(y) for _,y in pads):.2f},{max(float(y) for _,y in pads):.2f}]")
