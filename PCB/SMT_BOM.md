# S3XY P4-CAN 28.5×40mm 四层板 — SMT 贴片清单 / BOM

> 本清单由最终 PCB 文件自动提取。元件取值与网络均为**功能推断**，非原厂 BOM；
> 投板前必须按真板核对（详见 README_对比与说明.txt）。

贴片位号合计：**26**；结构/非贴片件：**6**；总封装：**32**。

| 项 | 位号 | 值 | 封装 | 数量 | 工艺 | 备注 |
|---|---|---|---|---|---|---|
| 1 | MH1, MH2, MH3 | MH | MountingHole:MountingHole_3.2mm_M3 | 3 | NPTH 机械孔 | 结构件 |
| 2 | P1 | S3XY-8P | Connector:8xCastellated | 1 | 手工焊 半孔 | 结构件 |
| 3 | BT1 | BAT | Battery:Contacts | 1 | 手工焊 触点 | 结构件 |
| 4 | TP1 | BTN | TestPoint:Oval2 | 1 | 测试点 | 结构件 |
| 5 | U1 | ESP32-P4 | QFN:QFN-68_7x7mm_P0.4mm | 1 | SMT | ESP32-P4 裸芯片 QFN-68（按截图中央 QFN 推断） |
| 6 | U2 | ESP32-C6 | QFN:QFN-16_4x4mm_P0.5mm | 1 | SMT | ESP32-C6 协处理器 QFN-16（按固件仓库推断） |
| 7 | U3, U4, U5 | SN65HVD230 | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm | 3 | SMT | 按功能推断，投板前核对 |
| 8 | X1 | 12MHz | Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm | 1 | SMT | 按功能推断，投板前核对 |
| 9 | C1, C10, C11, C12, C13, C14, C15, C2, C3, C4, C5, C6, C7, C8, C9 | 100n | Capacitor_SMD:C_0402_1005Metric | 15 | SMT | 100 nF 0402 去耦（推断） |
| 10 | U6 | AMS1117-3.3 | Package_TO_SOT_SMD:SOT-223-3_TabPin2 | 1 | SMT | 按功能推断，投板前核对 |
| 11 | U7 | Buck5V | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm | 1 | SMT | 按功能推断，投板前核对 |
| 12 | R1, R2, R3 | 10k | Resistor_SMD:R_0402_1005Metric | 3 | SMT | 10 kΩ 0402（推断） |

## Pick & Place 坐标说明

- 文件：`SMT_PickAndPlace.csv`（CSV，UTF-8 BOM，Excel 可直接打开）
- 原点：板框**左下角**；X 向右为正，Y 向上为正；单位 mm。
- KiCad 原始坐标：板框左上角 (100,100)，Y 向下；转换式 `X = x - 100`，`Y = 140 - y`。
- Rotation 为 KiCad 封装角度（逆时针），贴片机如采用顺时针请取负角。
- 层：全部为 F.Cu 顶层贴片；无 B.Cu 贴片件。
