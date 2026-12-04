# S3XY P4-CAN 核心模块 PCB（重建版）

> **按用户提供的 4 张真实截图重建的 28.5×40mm 四层 CAN 模块工程。**
> **它不是原厂工程文件，网表与元件取值均为功能推断。**

---

## ⚠️ 状态：不可投板

经全量审计，**当前版本存在 3 项投板阻断问题**，不可直接生产或贴片：

| 级别 | 问题 | 说明 |
|---|---|---|
| 🔴 致命 | U1 封装错误 | 本板用 `QFN-68 7×7mm / P0.4mm`，而 ESP32-P4 裸芯片官方封装为 **QFN-104 10×10mm**（含 pad105 散热焊盘阵列）。引脚数、pin→GPIO 映射全部不成立。 |
| 🔴 致命 | 最小系统不完整 | **缺外部 Flash**（官方要求必须外挂，最大 64MB）；X1 标 12MHz，但官方硬件指南明确**仅支持 40MHz 主晶振**（±10ppm）。<br>注：PSRAM 与 1.8V **不是缺件**——ESP32-P4 已把 OPI/HPI 1.8V PSRAM **封装内叠封、引脚不外引**，VDDO_PSRAM 由芯片自行输出，无需外部另供 1.8V。 |
| 🔴 致命 | 6 对焊盘重叠 | 不同网络焊盘铜箔实际相交，详见下方「阻断项详情」。 |

**正确做法**：拿到原厂网表与正确封装后整体重做布局布线，再用 KiCad 跑通官方 DRC。
本仓库可用于外形、坐标、文件格式的参考，不可直接生产。

---

## 项目简介

目标：对标 Tesla S3XY Button modboard 的 ESP32-P4 CAN 核心模块，按真图还原板框、孔位、天线与 8 半孔接口，并基于 `P4-CAN-Universal` 固件的官方接线定义重建三路 CAN。

- **板框**：28.5 × 40.0 mm，4 层
- **层叠**：F.Cu / In1.Cu(GND) / In2.Cu(+3V3) / B.Cu(GND)
- **接口**：底部 8 半孔 `BBH / C1- / C1+ / CH / PL / PH / GND / 12V`（跨距 22.630mm）
- **CAN**：3 路内置 TWAI，官方引脚 CAN1=GPIO20/21、CAN2=GPIO22/23、CAN3=GPIO26/27
- **协处理器**：ESP32-C6（WiFi/BLE，ESP-Hosted）
- **固件**：`P4-CAN-Universal` v3.35.2（仓库内 `Firmware/`）

### 确定性分级

| 标记 | 含义 | 内容 |
|---|---|---|
| `[图]` | 从截图直接读出，可信 | 板框、孔位、天线位置、8 脚名与顺序、22.63mm 跨距、电池触点、3×SOIC-8 并排、中央 QFN、CL31 丝印 |
| `[官]` | 官方固件仓库核实 | CAN1=GPIO20/21、CAN2=GPIO22/23、CAN3=GPIO26/27；**移除 120Ω 终端电阻** |
| `[推]` | 按功能推断，需核对 | 焊盘网络名、QFN 脚→GPIO 映射、元件取值、C6 连接、电源树 |

---

## 与参考板对比

| 项目 | 用户专业板（参考） | 本重建版 | 状态 |
|---|---|---|---|
| 板框 | 28.5×40.0 mm | 28.5×40.0 mm | ✅ |
| 层数 | 4 层 | 4 层 | ✅ |
| 安装孔 | 3 个（顶中/左下/右下） | 3 个 NPTH 3.2mm | ✅ |
| 右上天线 | PCB 蛇形天线 + 净空区 | 蛇形铜线 + 丝印框 | ✅ |
| 底部 8 半孔 | BBH C1- C1+ CH PL PH GND 12V | 逐字还原 | ⚠️ 见下 |
| 半孔跨距 | 22.630 mm | 22.600 mm（差 0.03mm） | ⚠️ |
| 电池触点 | 底部点阵 | 2×9 点阵 | ✅ |
| 3×SOIC-8 | 并排 | 4 颗（多 U7 Buck5V） | ⚠️ |
| 中央 QFN | 大芯片 | QFN-68 7×7mm | 🔴 应为 QFN-104 |
| 走线 | 人工精细布线 | A* 自动布线 | ⚠️ |
| 元件取值 / 引脚网络 | 真实 BOM / 网表 | 功能推断 | ⚠️ |
| 120Ω 终端 | 按官方要求移除 | 未放置 | ✅ |

---

## 全量审计结果

运行 `python audit_s3xy.py` 可复现：**35 项 PASS / 0 FAIL / 6 WARN**。

- 32 封装 / 191 焊盘（188 元件焊盘 + 3 个 NPTH 安装孔）/ 2837 段走线 / 194 过孔 / 205 个钻孔
- 短路检查：**0 对**。原 `C1+/CH` 是真短路（B.Cu 兜底横线压在 P1.4 通孔焊盘铜环上），已改道到 y=132.800 修复
- 连通性：**0 未连通**。把内电层平面与贯穿过孔纳入模型后，`+3V3`（29 焊盘）连通；旧验证器只算 F/B 两层属算法局限
- s-expression 完整解析通过（3160 节点），位号 32/32 唯一，焊盘均在板框内
- 文件格式修复：188 个 pad 的 `(at x y)` 原误写为绝对板坐标，已改为 KiCad 规范要求的**相对封装原点**坐标；修复前后 24 个 Gerber 逐字节一致
- 补齐 3 个安装孔：原封装只有 `F.CrtYd` 外框线、无焊盘无钻孔，钻孔表新增 `T3C3.200` 刀具

### 阻断项详情（未修复）

1. **U1 封装错误**：QFN-68 应为 QFN-104 10×10mm，引脚数与映射全不成立。
2. **最小系统不完整**：缺外部 Flash；晶振 12MHz 应为 40MHz（官方仅支持 40MHz）。
   PSRAM 与 1.8V 不缺——PSRAM 已封装内叠封、引脚不外引，VDDO_PSRAM 由芯片输出。
3. **6 对焊盘重叠**（真实 DRC 违规）：
   - `U1.1(+3V3)/U1.68(GPIO_D)`、`U1.18(GND)/U1.17(USB_DM)`、
     `U1.35(+3V3)/U1.34(GND)`、`U1.52(GND)/U1.51(+3V3)` 各重叠 0.11×0.11mm
   - `U2.10(GPIO_D)/C10.1(+3V3)`、`U2.13(ANT)/C10.2(GND)` 各重叠 0.20×0.05mm
   - 局部缩焊盘无意义，根因是封装错误，应随封装一起重做
4. **半孔名不副实**：8 半孔中心 y=134.4，距板底边 5.6mm；Edge.Cuts 是完整矩形、无 `gr_arc` 半圆缺口，物理上不是邮票孔半孔。
5. **能力边界**：本机未安装 KiCad，无法跑官方 DRC；以上结论来自自建解析器 + KiCad 官方 s-expression 格式文档核对。

---

## SMT 贴片清单

见 `PCB/SMT_BOM.md`、`PCB/SMT_BOM.csv`、`PCB/SMT_PickAndPlace.csv`。

- 共 32 个封装：**26 个 SMT 贴片件**（U1/U2 两颗 QFN、U3~U5 三路 CAN 收发器、U6 LDO、U7 Buck、C1~C15、R1~R3、X1 晶振）+ **6 个非贴片件**（MH1~MH3、P1、BT1、TP1）
- 坐标原点：板框左下角 (100,140)，X 向右 / Y 向上，单位 mm；角度为 KiCad 逆时针
- 全部 SMT 件在顶层 F.Cu，无底贴件
- ⚠️ **元件取值与芯片型号是功能推断，不是原厂 BOM**。CAN 收发器按 SN65HVD230 兼容件给出，实际可能是 TJA1050/TJA1042 等，贴片前必须按真板核对

---

## 目录结构

```text
.
├── README.md                      # 本说明
├── PCB/
│   ├── S3XY_P4_CAN_v2.kicad_pcb   # 4 层完整走线 PCB（KiCad 7）
│   ├── SMT_BOM.md / .csv          # 贴片清单
│   ├── SMT_PickAndPlace.csv       # 贴片机坐标
│   ├── audit_s3xy.py              # 全量审计（35 项）
│   ├── diag_s3xy.py               # 深度诊断（语法/短路/连通性）
│   ├── fix_pad_coords.py          # 焊盘坐标规范化（已执行）
│   ├── fix_short_c1p.py           # C1+/CH 短路改道（已执行）
│   ├── fix_mounting_holes.py      # 补齐安装孔（已执行）
│   ├── gen_smt_bom.py / fix_refs.py
│   ├── gen_s3xy_v2.py / route_s3xy.py / verify_s3xy.py
│   └── s3xy_p4can_preview.png     # 布局走线预览
├── Gerber/                        # 现代 .gbr + Protel/PADS/DXP 传统扩展名双命名
└── Firmware/                      # P4-CAN-Universal v3.35.2 (32MB fullflash)
```

## 使用说明

- **打开 PCB**：KiCad 7 或立创 EDA 专业版导入 `PCB/S3XY_P4_CAN_v2.kicad_pcb`
- **投板**：使用 `Gerber/` 下的 `.gbr` + `.drl`（或传统扩展名副本 `.GTL/.GBL/...`）
- **复核**：在 `PCB/` 目录运行 `python audit_s3xy.py` 和 `python diag_s3xy.py`
- **重新导出 Gerber**：`python export_gerber_s3xy.py`

## 官方资料

- 固件仓库：`06066060606060/P4can-universal-unlock`
- 官方接线：CAN1=GPIO20/21、CAN2=GPIO22/23、CAN3=GPIO26/27，移除 120Ω 终端电阻
- 芯片封装：Espressif 官方 KiCad 库 `ESP32-P4.kicad_mod`（QFN-104）
- 硬件设计指南：docs.espressif.com（40MHz 主晶振必选、外部 Flash 必选最大 64MB；
  1.8V PSRAM 为封装内叠封、引脚不外引，VDDO_PSRAM 由芯片输出）

---

## 免责声明

本工程为按截图外形重建的技术研究产物，**不是原厂设计、不是可量产方案**。
作者不对使用本文件造成的硬件损坏、车辆故障或安全事故负责。
上车前必须完成：正确封装替换、最小系统补全、KiCad DRC、台架验证、引脚定义核对。


---

## 🆕 V3 重做版（2026-12-04）

按官方审计重做了 v2 的 3 项投板阻断问题，详见 **[V3/PCB/README_v3.md](V3/PCB/README_v3.md)**：

- ✅ U1 换官方 **QFN-104 10×10mm**（113 pad，pad105 散热焊盘接地）
- ✅ 补 **40MHz 晶振 + 32MB 外部 Flash + 外部 DCDC(ETA3485) + 复位 RC**（PSRAM/1.8V 为封装内，不需外置）
- ✅ 消除 6 对焊盘重叠（官方几何 + 重排布局），`audit_v3.py` 23 PASS / 0 FAIL
- ✅ 底部 8 半孔移到板边 y=140，真邮票孔（孔心落在切割线被切成半圆）
- ❌ **KiCad 10.0.2 官方 DRC：原始 904 违规 + 50 未连接；局部修复后 874 违规 + 12 未连接，仍禁止投板**。此前"约 13 处"是自建脚本网格近似、严重低估；真实几何下有约 499 处间距违规、179 处短路。局部修复（NPTH 孔 / F.Cu 铺铜 / 丝印 / 封装元数据警告）见 [V3/DRC/drc_local_fixed.rpt](V3/DRC/drc_local_fixed.rpt)，原始见 [V3/DRC/drc_final.rpt](V3/DRC/drc_final.rpt)

V3 工程包：[V3/Releases/S3XY_P4_CAN_v3_完整工程.zip](V3/Releases/S3XY_P4_CAN_v3_完整工程.zip)
