# -*- coding: utf-8 -*-
"""
S3XY P4-CAN core module - rebuilt from user's 4 reference screenshots.
CONFIRMED from screenshots: 28.5x40.0mm / 4 layers / 3 mounting holes /
top-right PCB antenna / bottom 8 castellated pads (BBH,C1-,C1+,CH,PL,PH,GND,12V) /
bottom battery contact matrix / 3x SOIC-8 side-by-side / large QFN main chip /
22.630mm castellated span / silk "CL31".
INFERRED (function-based, NOT from screenshots): net names, GPIO mapping,
component values. See README.
"""
import uuid, os, json, math
OUTDIR = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31\PCB_S3XY"
OUT = os.path.join(OUTDIR, "S3XY_P4_CAN_v2.kicad_pcb")
def U(): return str(uuid.uuid4())

net_names=[""]; net_id={}
def net(name):
    if not name: return 0
    if name not in net_id:
        net_id[name]=len(net_names); net_names.append(name)
    return net_id[name]

FOOTS=[]; GRAPHS=[]; PADS=[]
SEGMENTS=[]; VIAS=[]   # filled by router
X0,Y0=100.0,100.0
X1,Y1=128.5,140.0   # 28.5 x 40.0 mm

def pad(num,x,y,w,h,netname,shape="rect",layers="F.Cu F.Paste F.Mask",drill=None,ref=""):
    nid=net(netname)
    p=dict(num=num,x=x,y=y,w=w,h=h,net=netname,nid=nid,shape=shape,
           th=(drill is not None),layers=layers,ref=ref)
    PADS.append(p)
    if drill is not None:
        s=('(pad "%s" thru_hole %s (at %.3f %.3f) (size %.3f %.3f) (drill %.3f) '
           '(layers "*.Cu" "*.Mask") (net %d "%s") (uuid "%s"))'
           %(num,shape,x,y,w,h,drill,nid,netname,U()))
    else:
        s=('(pad "%s" smd %s (at %.3f %.3f) (size %.3f %.3f) (layers %s) '
           '(net %d "%s") (uuid "%s"))'
           %(num,shape,x,y,w,h," ".join('"%s"'%q for q in layers.split()),nid,netname,U()))
    p["sexpr"]=s
    return p

def footprint(lib,ref,val,cx,cy,bw,bh,attr="smd",silk_ref=True,ref_dy=None):
    r=['(footprint "%s" (layer "F.Cu") (uuid "%s") (at %.3f %.3f)'%(lib,U(),cx,cy),
       '  (descr "%s")'%lib]
    dy=ref_dy if ref_dy is not None else -(bh/2+0.9)
    if silk_ref:
        r.append('  (property "Reference" "%s" (at %.3f %.3f 0) (layer "F.SilkS") (uuid "%s") '
                 '(effects (font (size 0.65 0.65) (thickness 0.10))))'%(ref,cx,cy+dy,U()))
    r.append('  (property "Value" "%s" (at %.3f %.3f 0) (layer "F.Fab") (uuid "%s") '
             '(effects (font (size 0.65 0.65) (thickness 0.10))))'%(val,cx,cy+bh/2+0.9,U()))
    r.append('  (attr %s)'%attr)
    hw,hh=bw/2,bh/2
    cc=[(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]
    for i in range(4):
        a,b=cc[i],cc[(i+1)%4]
        r.append('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "%s"))'%(a[0],a[1],b[0],b[1],U()))
    for p in PADS:
        if p["ref"]==ref: r.append('  '+p["sexpr"])
    r.append(')')
    FOOTS.append("\n".join(r))

def gr_line(x1,y1,x2,y2,layer="Edge.Cuts",w=0.10):
    GRAPHS.append('(gr_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type default)) (layer "%s") (uuid "%s"))'%(x1,y1,x2,y2,w,layer,U()))
def gr_text(t,x,y,size=0.8,thick=0.12,layer="F.SilkS",rot=0):
    rotS='' if rot==0 else ' %.1f'%rot
    GRAPHS.append('(gr_text "%s" (at %.3f %.3f%s) (layer "%s") (uuid "%s") (effects (font (size %.2f %.2f) (thickness %.2f))))'%(t,x,y,rotS,layer,U(),size,size,thick))

# ---------- board outline ----------
gr_line(X0,Y0,X1,Y0); gr_line(X1,Y0,X1,Y1)
gr_line(X1,Y1,X0,Y1); gr_line(X0,Y1,X0,Y0)

# ---------- 3 mounting holes ----------
for ref,(mx,my) in zip(["MH1","MH2","MH3"],[(114.25,102.4),(102.2,138.0),(126.3,138.0)]):
    footprint("MountingHole:MountingHole_3.2mm_M3",ref,"MH",mx,my,3.2,3.2,attr="np_thru_hole",silk_ref=False)
    pad("1",mx,my,3.2,3.2,"GND",shape="circle",drill=3.2,ref=ref)

# ---------- bottom 8 castellated pads ----------
castle=["BBH","C1-","C1+","CH","PL","PH","GND","12V"]
cyc=134.4; x_first=103.2; x_last=125.8
step=(x_last-x_first)/7
for i,nm in enumerate(castle):
    px=x_first+i*step
    pad(str(i+1),px,cyc,1.9,1.9,nm,shape="circle",drill=0.8,ref="J1")
    gr_text(nm,px,cyc-2.0,0.62,0.10,rot=90)
footprint("Connector:8xCastellated","J1","S3XY-8P",(x_first+x_last)/2,cyc,22.63,2.2,attr="thru_hole",silk_ref=False)

# ---------- battery contact matrix ----------
for r in range(2):
    for c in range(9):
        bx=104.0+c*1.35; by=136.5+r*1.2
        pad("P%d_%d"%(r+1,c+1),bx,by,0.55,0.55,"VBAT",shape="circle",ref="BT1")
footprint("Battery:Contacts","BT1","BAT",110.0,137.1,12.0,2.4,silk_ref=False)

# ---------- 2 large oval test pads upper-left ----------
for i,(ox,oy) in enumerate([(103.9,104.0),(103.9,108.4)]):
    pad(str(i+1),ox,oy,1.6,3.0,"BTN%d"%(i+1),shape="oval",ref="TP1")
footprint("TestPoint:Oval2","TP1","BTN",103.9,106.2,2.0,7.0,silk_ref=False)

# ---------- main QFN (ESP32-P4) center-upper ----------
# QFN-68 7x7mm 0.4mm pitch; pin->net is FUNCTION-BASED INFERENCE
qcx,qcy=112.0,109.0
body=7.0; nside=17; pitch=0.4
start=-(nside-1)*pitch/2
u1_net_top   =["+3V3","GND","XTAL_P","XTAL_N","ESP_EN","GND","+3V3","CAN1_TX","CAN1_RX","CAN2_TX","CAN2_RX","CAN3_TX","CAN3_RX","GND","+3V3","USB_DP","USB_DM"]
u1_net_right =["GND","+3V3","C6_TX","C6_RX","BBH","C1-","C1+","CH","PL","PH","GND","VBAT_SENSE","+3V3","GPIO_A","GPIO_B","GPIO_C","GND"]
u1_net_bot   =["+3V3","GND","BTN1","BTN2","CAN1_TX","CAN1_RX","CAN2_TX","CAN2_RX","CAN3_TX","CAN3_RX","GND","+3V3","LED","USB_DP","USB_DM","GND","+3V3"]
u1_net_left  =["GND","+3V3","XTAL_P","XTAL_N","ESP_EN","GND","C6_TX","C6_RX","CAN1H","CAN1L","CAN2H","CAN2L","CAN3H","CAN3L","GND","+3V3","GPIO_D"]
for i in range(nside):
    off=start+i*pitch
    pad(str(i+1),       qcx+off, qcy-body/2, 0.22,0.6, u1_net_top[i],   shape="rect",ref="U1")
    pad(str(17+i+1),    qcx+body/2, qcy+off, 0.6,0.22, u1_net_right[i], shape="rect",ref="U1")
    pad(str(34+i+1),    qcx-off, qcy+body/2, 0.22,0.6, u1_net_bot[i],   shape="rect",ref="U1")
    pad(str(51+i+1),    qcx-body/2, qcy-off, 0.6,0.22, u1_net_left[i],  shape="rect",ref="U1")
pad("69",qcx,qcy,3.0,3.0,"GND",shape="rect",ref="U1")
footprint("QFN:QFN-68_7x7mm_P0.4mm","U1","ESP32-P4",qcx,qcy,7.2,7.2)

# ---------- ESP32-C6 WiFi copro (QFN-16) ----------
ccx,ccy=122.5,107.5
c6_nets=["+3V3","GND","C6_RX","C6_TX","C6_RST","C6_BOOT","GND","+3V3",
         "GPIO_C","GPIO_D","GND","+3V3","ANT","GND","GPIO_A","GPIO_B"]
for i in range(8):
    off=(i-3.5)*0.5
    pad(str(i+1),ccx+off,ccy-2.0,0.3,0.6,c6_nets[i],shape="rect",ref="U2")
    pad(str(9+i),ccx+off,ccy+2.0,0.3,0.6,c6_nets[8+i],shape="rect",ref="U2")
pad("17",ccx,ccy,1.6,1.6,"GND",shape="rect",ref="U2")
footprint("QFN:QFN-16_4x4mm_P0.5mm","U2","ESP32-C6",ccx,ccy,4.2,4.2)

# ---------- 3x SOIC-8 CAN transceivers (SN65HVD230 function pinout) ----------
for k,(sx,sy) in enumerate([(104.4,117.5),(111.6,117.5),(118.8,117.5)],start=1):
    tag=str(k)
    netmap={1:"CAN%s_TX"%tag,2:"GND",3:"+3V3",4:"CAN%s_RX"%tag,
            5:"GND",6:"CAN%sL"%tag,7:"CAN%sH"%tag,8:"GND"}
    for i in range(4):
        off=(i-1.5)*1.27
        pad(str(i+1), sx-2.2, sy+off, 0.9,0.55, netmap[i+1],shape="rect",ref="U%d"%(k+2))
        pad(str(8-i), sx+2.2, sy+off, 0.9,0.55, netmap[8-i],shape="rect",ref="U%d"%(k+2))
    footprint("Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","U%d"%(k+2),"SN65HVD230",sx,sy,6.0,5.2)

# ---------- 12MHz crystal near U1 ----------
xtx,xty=106.5,105.5
for i,(dx,dy) in enumerate([(-1.2,0),(1.2,0)]):
    pad(str(i+1),xtx+dx,xty+dy,0.7,0.9,"XTAL_P" if i==0 else "XTAL_N",shape="rect",ref="X1")
footprint("Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm","X1","12MHz",xtx,xty,3.4,2.7)

# ---------- passives (decoupling + pull-ups) ----------
caps=[(105.5,115.0,"+3V3","GND"),(108.0,115.0,"+3V3","GND"),(110.5,115.0,"+3V3","GND"),
      (113.5,115.0,"+3V3","GND"),(116.0,115.0,"+3V3","GND"),(104.0,121.0,"+3V3","GND"),
      (107.0,121.0,"+3V3","GND"),(119.5,115.0,"+3V3","GND"),(121.0,121.0,"+12V","GND"),
      (122.0,110.0,"+3V3","GND"),(106.0,124.0,"+5V","GND"),(109.0,124.0,"+5V","GND"),
      (112.0,124.0,"+5V","GND"),(115.0,124.0,"+3V3","GND"),(118.0,124.0,"+3V3","GND")]
for i,(cx,cy,na,nb) in enumerate(caps):
    pad("1",cx-0.6,cy,0.4,0.5,na,shape="rect",ref="C%d"%(i+1))
    pad("2",cx+0.6,cy,0.4,0.5,nb,shape="rect",ref="C%d"%(i+1))
    footprint("Capacitor_SMD:C_0402_1005Metric","C%d"%(i+1),"100n",cx,cy,1.4,0.9,silk_ref=False)

# 5V->3V3 LDO SOT-223 near bottom-left
ldx,ldy=105.5,128.5
for num,(dx,dy,nn) in enumerate([(-1.6,1.0,"GND"),(0,1.0,"+3V3"),(1.6,1.0,"+5V")],start=1):
    pad(str(num),ldx+dx,ldy+dy,0.9,1.0,nn,shape="rect",ref="U6")
pad("4",ldx,ldy-1.0,2.0,1.2,"+5V",shape="rect",ref="U6")
footprint("Package_TO_SOT_SMD:SOT-223-3_TabPin2","U6","AMS1117-3.3",ldx,ldy,4.5,3.2)

# 12V->5V buck (simplified SOIC-8) near right-bottom
bdx,bdy=121.0,128.5
buckmap={1:"+12V",2:"+5V",3:"GND",4:"GND",5:"GND",6:"+5V",7:"+12V",8:"GND"}
for i in range(4):
    off=(i-1.5)*1.27
    pad(str(i+1),bdx-2.2,bdy+off,0.8,0.5,buckmap[i+1],shape="rect",ref="U7")
    pad(str(8-i),bdx+2.2,bdy+off,0.8,0.5,buckmap[8-i],shape="rect",ref="U7")
footprint("Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","U7","Buck5V",bdx,bdy,6.0,5.2)

# buttons / enable resistor network
for i,(rx,ry,na,nb) in enumerate([(103.5,112.0,"BTN1","GND"),(103.5,119.5,"BTN2","GND"),
                                   (120.5,112.0,"ESP_EN","+3V3")],start=1):
    pad("1",rx-0.6,ry,0.4,0.5,na,shape="rect",ref="R%d"%i)
    pad("2",rx+0.6,ry,0.4,0.5,nb,shape="rect",ref="R%d"%i)
    footprint("Resistor_SMD:R_0402_1005Metric","R%d"%i,"10k",rx,ry,1.4,0.9,silk_ref=False)

# ---------- antenna keepout + meander (top-right, from screenshot) ----------
ant_x0,ant_y0,ant_x1,ant_y1=123.3,100.6,128.0,109.5
gr_line(ant_x0,ant_y0,ant_x1,ant_y0,"F.SilkS",0.1)
gr_line(ant_x1,ant_y0,ant_x1,ant_y1,"F.SilkS",0.1)
gr_line(ant_x1,ant_y1,ant_x0,ant_y1,"F.SilkS",0.1)
gr_line(ant_x0,ant_y1,ant_x0,ant_y0,"F.SilkS",0.1)
seg=[]; my=101.2; x=123.6
for i in range(6):
    seg.append((x,my,x+3.6,my)); seg.append((x+3.6,my,x+3.6,my+1.0))
    seg.append((x+3.6,my+1.0,x,my+1.0)); seg.append((x,my+1.0,x,my+2.0))
    my+=2.0
for (x1,y1,x2,y2) in seg:
    GRAPHS.append('(gr_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.25) (type default)) (layer "F.Cu") (uuid "%s"))'%(x1,y1,x2,y2,U()))

# ---------- silkscreen ----------
gr_text("S3XY P4-CAN",110.0,101.0,0.85,0.13)
gr_text("CL31",121.0,135.0,0.7,0.11)
gr_text("ANT",125.6,110.2,0.6,0.10)

# ---------- 4-layer stack ----------
LAYERS='''  (layers
    (0 "F.Cu" signal)
    (1 "In1.Cu" signal)
    (2 "In2.Cu" signal)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user) (33 "F.Adhes" user)
    (34 "B.Paste" user) (35 "F.Paste" user)
    (36 "B.SilkS" user) (37 "F.SilkS" user)
    (38 "B.Mask" user) (39 "F.Mask" user)
    (40 "Dwgs.User" user) (41 "Cmts.User" user)
    (42 "Eco1.User" user) (43 "Eco2.User" user)
    (44 "Edge.Cuts" user) (45 "Margin" user)
    (46 "B.CrtYd" user) (47 "F.CrtYd" user)
    (48 "B.Fab" user) (49 "F.Fab" user)
  )'''
lines=['(kicad_pcb (version 20221018) (generator "pcbnew") (generator_version "7.0")',
       '  (general (thickness 1.6))','  (paper "A4")',LAYERS,
       '  (setup (pad_to_mask_clearance 0))']
lines+=FOOTS; lines+=GRAPHS
for n in net_names[1:]:
    lines.append('  (net %d "%s")'%(net(n),n))
lines.append(')')

def write_layout():
    open(OUT,'w',encoding='utf-8').write("\n".join(lines))
    print("WROTE",OUT,os.path.getsize(OUT),"bytes")
    print("board %.1f x %.1f mm, 4 layers, pads=%d footprints=%d nets=%d"%(X1-X0,Y1-Y0,len(PADS),len(FOOTS),len(net_names)-1))
    data=dict(bounds=[X0,X1,Y0,Y1],pads=[[p['x'],p['y'],p['w'],p['h'],p['shape'],p['net'],p['th']] for p in PADS],
              edges=[[X0,Y0,X1,Y0],[X1,Y0,X1,Y1],[X0,Y1,X0,Y1],[X0,Y1,X0,Y0]],ants=seg)
    json.dump(data,open(os.path.join(OUTDIR,"layout_v2.json"),'w',encoding='utf-8'),ensure_ascii=False)

if __name__=='__main__':
    write_layout()
