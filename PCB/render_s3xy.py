# -*- coding: utf-8 -*-
"""从 TSCAN_P4.kicad_pcb 渲染俯视预览 PNG (纯Python导出坐标 -> PowerShell System.Drawing绘制)"""
import re,sys,json,os
sys.path.insert(0,'.')
import gen_s3xy_v2 as B
s=open(B.OUT,encoding='utf-8').read()

X0,Y0,X1,Y1=B.X0,B.Y0,B.X1,B.Y1
# segments (layer-aware, merge into polylines not needed for PNG)
segs=[]
for m in re.finditer(r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width [-\d.]+\) \(layer "(F|B)\.Cu"\)',s):
    segs.append([float(m.group(1)),float(m.group(2)),float(m.group(3)),float(m.group(4)),m.group(5)])
vias=[]
for m in re.finditer(r'\(via \(at ([-\d.]+) ([-\d.]+)\)',s):
    vias.append([float(m.group(1)),float(m.group(2))])
# text
texts=[]
for m in re.finditer(r'\(gr_text "([^"]*)" \(at ([-\d.]+) ([-\d.]+)[^)]*\) \(layer "F\.SilkS"\)',s):
    texts.append([m.group(1),float(m.group(2)),float(m.group(3))])

data=dict(bounds=[X0,X1,Y0,Y1],pads=[[p['x'],p['y'],p['w'],p['h'],p['shape'],p['net'],p['th']] for p in B.PADS],
          segs=segs,vias=vias,texts=texts,
          ants=[])
json.dump(data,open('render_data.json','w',encoding='utf-8'),ensure_ascii=False)
print('render data: seg=%d via=%d pad=%d text=%d'%(len(segs),len(vias),len(B.PADS),len(texts)))
