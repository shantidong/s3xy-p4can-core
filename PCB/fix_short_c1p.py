# -*- coding: utf-8 -*-
"""修复 C1+ -> CH 的真实短路：B.Cu 兜底横线压在 P1.4(CH) 通孔焊盘铜环上。

原路径（B.Cu, net 4 C1+）：
  (112.579,108.200) -> (112.579,134.400) -> (109.657,134.400) -> via -> P1.3
CH 焊盘 P1.4 中心 (112.886,134.400)，1.9mm 见方，覆盖 x∈[111.936,113.836]。
C1+ 横线 x∈[109.657,112.579] 与之重叠 0.64mm -> 真实短路。

改道：把横线抬到 y=132.800（焊盘上边缘 133.45 之外，余量 0.65mm），
两端各用一小段竖线接回原竖线末端与 via。
  (112.579,108.200) -> (112.579,132.800)
  (112.579,132.800) -> (109.657,132.800)
  (109.657,132.800) -> (109.657,134.400)
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(BASE, "S3XY_P4_CAN_v2.kicad_pcb")
s = open(PCB, encoding="utf-8").read()

A = '(segment (start 112.579 108.200) (end 112.579 134.400) (width 0.120) (layer "B.Cu") (net 4 "C1+") (uuid "0ae5b8f1-6bd4-4f04-99f8-c7f4ce836c6b"))'
B = '(segment (start 112.579 134.400) (end 109.657 134.400) (width 0.120) (layer "B.Cu") (net 4 "C1+") (uuid "80816833-8d06-4ee6-a610-fa97efd39a38"))'
assert s.count(A) == 1 and s.count(B) == 1, "待改走线未唯一命中，中止"

A2 = A.replace("(end 112.579 134.400)", "(end 112.579 132.800)")
B2 = ('(segment (start 112.579 132.800) (end 109.657 132.800) (width 0.120) '
      '(layer "B.Cu") (net 4 "C1+") (uuid "80816833-8d06-4ee6-a610-fa97efd39a38"))\n'
      '  (segment (start 109.657 132.800) (end 109.657 134.400) (width 0.120) '
      '(layer "B.Cu") (net 4 "C1+") (uuid "c1p-detour-109657-132800"))')

s = s.replace(A, A2).replace(B, B2)
open(PCB, "w", encoding="utf-8").write(s)
print("改道完成：2 段 -> 3 段，C1+ 网络连通性保持，横线 y=134.400 -> 132.800")
