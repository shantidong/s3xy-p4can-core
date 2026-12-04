# S3XY P4-CAN 核心模块 PCB v3（按官方审计重做版）

> 针对 v2 的 3 项投板阻断问题，按乐鑫官方封装与硬件设计指南重做。
> **仍不是原厂工程文件**；网表、元件值、P1 引脚定义、C6 连接方式仍为功能推断。

---

## 状态

| 项目 | v2 | v3 | 依据 |
|---|---|---|---|
| U1 封装 | QFN-68 7×7mm（错） | **QFN-104 10×10mm，104 信号脚 + pad105 九段散热焊盘接地** | 乐鑫官方 `kicad-libraries/ESP32-P4.kicad_mod`（113 pad，0.2×0.65mm，pitch 0.35mm） |
| 主晶振 | 12MHz（错） | **40MHz ±10ppm** + 12pF 负载电容 | 官方硬件指南："固件仅支持 40MHz 晶振" |
| 外部 Flash | 无 | **W25Q256JVS 32MB Quad SPI**，VDDO_FLASH 供电 + CS 上拉 + 去耦 | 官方："requires off-package flash，最大 64MB" |
| 外部 DCDC | 无 | **ETA3485** + 2×499k 反馈 + 22pF 前馈 + 2.2uH 电感，EN_DCDC/FB_DCDC 控制 | 官方 v3.0 强制要求，验证型号之一 |
| 复位电路 | 无 | **CHIP_PU 10k 上拉 + 1uF 对地** | 官方推荐 RC 延时 |
| PSRAM / 1.8V | 误列为"缺失" | **不缺**——封装内叠封 OPI/HPI 1.8V PSRAM，引脚不外引，VDDO_PSRAM 由芯片输出 | 官方硬件指南 |
| 6 对焊盘重叠 | 存在（真短路） | **已消除**（官方焊盘几何 + 重新布局） | 自建审计 `audit_v3.py`：23 PASS / 0 FAIL |
| 底部 8 半孔 | 孔心 y=134.4 距板边 5.6mm、Edge.Cuts 完整矩形、物理上非半孔 | **已修**：孔心移到板边 y=140.0，Edge.Cuts 底边直线切过孔心 → 真邮票孔（孔被切成一半露镀铜壁）；半孔带收窄至 x=105.4~123.7 给两角安装孔让位 | `audit_v3.py` 新增 4 项半孔判据；钻孔表 8 孔本地 y=0；参考板实拍底部 crop |

## 仍存在的问题（未达可投板）

自动布线器在本板 0.35mm（U1）/0.5mm（U2 C6）细间距器件上达到能力边界：

- 2826 段走线 / 46 过孔 / 0 未连接网络
- 但残留 **约 13 处走线/过孔压异网络焊盘**（8 段 + 5 孔），细间距 QFN 的 escape routing 需要人工在 KiCad 里调整
- 0.35mm pitch 且 0.15mm 焊盘间隙，0.08mm 线 + 安全间距在物理上无法从相邻焊盘之间穿过；正确做法是焊盘正下方垂直扇出后再换层，自动网格布线做不到

> 注：`audit_v3_routes.py` 的 13 处压焊盘是布线残留，与半孔/封装修复无关；半孔修复后 `audit_v3.py` 几何审计 23 PASS / 0 FAIL。

**结论**：4 项原始阻断（封装/最小系统/焊盘重叠/半孔）已修复；本版可作为后续在 KiCad 中完成人工布线与 DRC 的基础，**仍不可直接投板**。

## 审计复现

```
python gen_s3xy_v3.py          # 生成布局（官方 QFN-104 pad 来自 u1_official_pads.json）
python route_s3xy_v3.py        # A* 布线 + 内电层（用绝对坐标避让，必须在 norm 之前）
python norm_v3.py              # pad 坐标规范为相对封装原点（KiCad 规范，布线之后再跑）
python audit_v3.py             # 焊盘几何/越界/位号/网络/半孔：23 PASS / 0 FAIL
python audit_v3_routes.py      # 走线/过孔 DRC：报残留压焊盘项
python export_gerber_v3.py     # 导出 24 个双命名 Gerber + 钻孔
python gen_smt_bom_v3.py       # SMT 清单 + Pick&Place
```

## 确定性分级

| 标记 | 内容 |
|---|---|
| `[官方]` | QFN-104 封装几何与 104 脚 pin 号、GPIO→pin 映射、40MHz 晶振、Flash/DCDC/复位要求、CAN1=GPIO20/21 等官方接线 |
| `[推断]` | U1 未使用 GPIO 的功能分配、C6 连接、元件取值（Flash/DCDC 具体型号、电感 2.2uH、晶振 12pF）、P1 八脚定义、天线匹配 |

## 目录

- `S3XY_P4_CAN_v3.kicad_pcb` —— 4 层完整走线 PCB
- `Gerber/` —— 24 个双命名 Gerber（现代 .gbr + Protel/PADS/DXP 传统扩展名）
- `SMT_BOM_v3.md/.csv`、`SMT_PickAndPlace_v3.csv` —— 贴片清单与坐标
- `gen_s3xy_v3.py` / `u1_official_pads.json` —— 官方封装数据源与生成器
- `route_s3xy_v3.py` / `norm_v3.py` —— 布线与坐标规范化
- `audit_v3.py` / `audit_v3_routes.py` —— 审计脚本
- `README.md`（v2 对照）、`README_v3.md`（本版）

## 免责声明

本工程为按截图外形与公开官方资料重建的学习/参考版本，非原厂设计。投板前必须：在 KiCad 中打开跑官方 DRC、修正残留压焊盘走线、按实物核对 P1 引脚与元件值、确认天线匹配。
