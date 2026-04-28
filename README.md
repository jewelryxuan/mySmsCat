# mySmsCat - 4G短信猫完整解决方案

> 基于 **移远 M100M-B2（Y410E ASR平台）** 4G模组的中文短信收发系统，包含 Python FastAPI 后端服务 + 纯前端 Web 管理后台。经过大量实测验证，**Text 模式 + IRA 字符集 + UCS-2 BigEndian 编码**为该模组唯一可靠的中文短信发送方案。

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 功能特性

### 后端 API 服务 (`sms_api.py`)

| 功能 | 说明 |
|------|------|
| 中文短信发送 | Text 模式 + IRA + UCS-2BE 编码，单条上限 70 汉字 |
| 英文短信发送 | Text 模式 + IRA + ASCII 直接发送 |
| 短信接收 / 解码 | AT+CMGL 读取 + UCS-2BE/GSM 自动解码 |
| 短信删除 | 单条删除 / 清空全部已读 |
| 模组状态查询 | 模块连接、SIM 卡、IMSI、运营商、信号强度、网络注册、存储容量 |
| Dashboard 合并接口 | 一次串口会话内完成状态查询 + 短信列表，性能优化 |
| 批量发送 | 可配置间隔的逐条发送，支持重试机制 |
| 内存缓存系统 | 多级 TTL 缓存（15s/30s），避免频繁串口访问 |
| CORS 跨域支持 | 前后端分离部署友好 |

### Web 管理后台 (`web/`)

| 页面 | 功能 |
|------|------|
| **仪表盘** | 模组状态总览、信号强度圆环、收发统计、最近消息列表、快捷操作入口 |
| **发送短信** | 单条中英文发送、实时字数统计（70字限制）、模板快捷填充、元数据设置 |
| **消息记录** | 收发列表统一展示、搜索过滤、详情弹窗、单条删除/清空已读 |
| **批量发送** | 手动输入批量数据、发送间隔配置、逐条发送+重试、实时结果统计 |
| **硬件状态** | Bento Grid 布局监控面板、AT 指令日志、10 秒自动刷新 |

---

## 硬件要求

### 必备硬件

| 项目 | 规格 | 参考价格 |
|------|------|----------|
| **4G 模组** | M100M-B2（Y410E 芯片，ASR 平台） | ~30 元 |
| **USB-TTL 转换器** | CH340 / CP2102 均可 | ~5 元 |
| **SIM 卡** | 普通手机 SIM 卡（移动/联通） | — |
| **杜邦线** | 母对母 4 根（VCC/TXD/RXD/GND） | ~2 元 |

### 接线方式

```
M100M-B2          CH340 USB-TTL
--------          -------------
VCC    ──────────   5V  (或 3.3V)
TXD    ──────────   RXD
RXD    ──────────   TXD
GND    ──────────   GND
```

> 注意：Y410E 工作电压 3.3V~4.2V，CH340 的 5V VCC 通常也能正常工作。通信波特率固定 **115200**。

### 支持的网络频段

| 制式 | 频段 |
|------|------|
| LTE FDD | B1(2100MHz), B3(1800MHz), B5(850MHz), B8(900MHz) |
| LTE TDD | B34, B38, B39, B40, B41 |

覆盖中国移动 / 中国联通 / 中国电信三大运营商。

---

## 中文短信编码方案（核心成果）

### 为什么这个方案是最终答案？

经过 **20+ 次实测**，测试了以下所有编码组合：

| 方案 | 结果 |
|------|------|
| PDU 模式(CMGF=0) + DCS=08 | 手机收不到（模组返回 OK 但投递失败）|
| PDU + SMSC 编码在 PDU 中 | 同上，Y410E 的 PDU 实现有兼容性问题 |
| Text + GSM/ASCII 编码中文 | 乱码 |
| Text + GBK/GB2312 编码 | 乱码（DCS 标志位未设置）|
| Text + UTF-8 编码 | 不支持 (CME ERROR: 50) |
| Text + `AT+CSCS="UCS2"` | 无提示符返回（Y410E UCS2 模式存在 bug）|
| **Text + IRA + UCS-2 BigEndian** | 唯一可用！中文正常显示 |

详细技术文档见：[中文发送.md](./中文发送.md)

### AT 指令发送流程

```
AT                     →  OK              (基础连通测试)
AT+CPIN?               →  READY           (SIM 卡就绪确认)
AT+CMGF=1              →  OK              (切换到 Text 模式)
AT+CSCS="IRA"          →  OK              (字符集设为 IRA —— 纯字节透传)
AT+CMGS="13800138000"  →  >               (等待输入提示符)
[写入 utf-16-be 编码的字节流]                      (中文内容)
Ctrl+Z (0x1A)           →  +CMGS: xxx  OK   (发送成功确认)
```

### 核心 Python 代码

```python
import serial, time

# 将中文文本编码为 UCS-2 BigEndian 字节流
enc_data = "你好世界".encode('utf-16-be')  # b'\x4f\x60\x59\x7d\x75\x4c\x75\x75'

ser = serial.Serial('COM3', 115200, timeout=5)

ser.write(b'AT+CMGF=1\r\n')          # Text 模式
time.sleep(0.5)
ser.write(b'AT+CSCS="IRA"\r\n')      # IRA 字符集（字节透传）
time.sleep(0.5)
ser.write(b'AT+CMGS="13800138000"\r\n')
time.sleep(1)                         # 等 > 提示符
ser.write(enc_data)                   # 写入编码后的中文内容
time.sleep(0.15)
ser.write(b'\x1A')                    # Ctrl+Z 发送
```

### 技术原理

正常情况下 Text 模式应通过 `AT+CSCS="UCS2"` 发送 Unicode 内容，但 Y410E 的 UCS2 字符集模式存在 bug——发送后 `AT+CMGS` 不会返回 `>` 提示符，导致无法输入内容。

变通方案是保持字符集为 IRA（纯字节透传模式），手动将中文用 `utf-16-be` 编码后直接写入串口。模组的协议栈会自动将这组字节作为 UCS-2 数据打包进 SMS PDU，并设置正确的 DCS（Data Coding Scheme = 0x08），使接收端手机能够正确解码显示中文。

---

## 快速开始

### 环境依赖

```bash
# Python 3.9+
python --version

# 安装依赖
pip install fastapi uvicorn pyserial toml
```

### 方式一：命令行直接发短信

编辑 `sms_ucs2be_send.py` 中的目标手机号和内容：

```bash
python sms_ucs2be_send.py
```

### 方式二：启动完整的 API 服务 + Web 管理后台

```bash
# 终端 1：启动后端 API（端口 8000）
cd sms/
python sms_api.py

# 终端 2：启动前端静态服务器（端口 3000）
cd sms/web/
python -m http.server 3000

# 浏览器打开 http://localhost:3000
```

### 配置文件

编辑 `config.toml` 自定义参数：

```toml
[serial]
port = "COM3"           # 串口号（根据实际修改）
baud_rate = 115200      # 波特率
timeout = 5             # 读取超时（秒）

[server]
host = "0.0.0.0"        # 监听地址
port = 8000             # API 端口

[sms]
max_chinese_chars = 70   # 中文短信最大字数（UCS-2 上限）
batch_interval = 1.0     # 批量发送间隔（秒）
max_batch_size = 50      # 批量发送单次最大条数
```

---

## API 接口文档

基础地址：`http://localhost:8000`

### 状态查询

```http
GET /
```
返回服务信息和版本号。

```http
GET /api/status
```
获取模组完整状态（模块连接/SIM卡/IMSI/运营商/信号/网络注册/短信数量/存储容量）。响应示例：

```json
{
  "module_connected": true,
  "sim_ready": true,
  "imsi": "460015067984318",
  "operator": "China Unicom",
  "signal": 25,
  "network_registered": true,
  "sms_count": 5,
  "storage_total": 25,
  "timestamp": "2026-04-28T16:30:00"
}
```

### 短信发送

```http
POST /api/sms/send
Content-Type: application/json

{
  "Mobile": "13800138000",
  "Content": "你好！这是一条测试短信"
}
```

成功响应：

```json
{
  "success": true,
  "message": "+CMGS: 22 OK",
  "mobile": "13800138000",
  "content_length": 12,
  "chinese_char_count": 11,
  "encoding": "UCS2-BE",
  "timestamp": "2026-04-28T16:30:00"
}
```

### 短信列表

```http
GET /api/sms/list?status=ALL
```

参数 `status` 可选值：
- `ALL` - 全部消息（默认）
- `REC UNREAD` - 未读
- `REC READ` - 已读
- `STO UNSENT` - 未发（草稿）
- `STO SENT` - 已发送

### Dashboard 合并接口（推荐前端使用）

```http
GET /api/dashboard
```

一次请求同时获取状态 + 短信列表 + 发送记录，减少串口访问次数：

```json
{
  "status": { /* 同 /api/status */ },
  "messages": [
    { "index": 1, "sender": "13800138000", "content": "...", "direction": "received", ... },
    { "sender": "→ 13900139000", "content": "...", "direction": "sent", ... }
  ],
  "sent_count": 3,
  "received_count": 5
}
```

### 其他接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/sms/delete/{index}` | 删除指定索引的短信 |
| POST | `/api/sms/clear-read` | 删除所有已读短信 |
| GET | `/api/sms/stats` | 获取用户统计信息 |
| POST | `/api/sms/toggle-favorite/{index}` | 收藏/取消收藏短信 |
| GET | `/api/sms/favorites` | 获取收藏列表 |

### 缓存策略

| 接口 | TTL | 说明 |
|------|-----|------|
| `/api/status` | 15s | 状态查询高频但变化慢 |
| `/api/sms/list` | 30s | 短信列表缓存 |
| `/api/dashboard` | 30s | 合并接口缓存 |
| 写操作接口 | 不缓存 | 发送/删除等立即执行 |

---

## 项目结构

```
mySmsCat/
├── sms_api.py                 # FastAPI 后端主程序（核心）
├── config.toml                # 配置文件
│
├── sms_ucs2be_send.py         # ★ 推荐：Text+IRA+UCS2BE 中文发送脚本
├── sms_receive.py             # 短信接收脚本
├── sms_read.py                # 短信读取与解码
├── sms_text_mode.py           # Text 模式英文发送
├── sms_cat_sender.py          # 封装好的发送类
│
├── quick_check.py             # 快速诊断工具
├── deep_diagnose.py           # 深度诊断脚本
├── full_diagnose.py           # 全面对比测试
├── diagnose_smsc.py           # SMSC 短信中心号诊断
│
├── web/                       # ★ 前端 Web 管理后台
│   ├── index.html             # SPA 入口页
│   ├── css/app.css            # 自定义样式
│   └── js/
│       ├── app.js             # 主应用（路由+侧边栏+组件）
│       ├── api.js             # HTTP API 封装层
│       ├── utils.js           # 工具函数库
│       └── pages/
│           ├── dashboard.js   # 仪表盘
│           ├── send-sms.js    # 发送短信
│           ├── messages.js    # 消息记录
│           ├── batch-send.js  # 批量发送
│           └── status.js      # 硬件监控
│
├── 中文发送.md                 # ★ 核心技术文档（中文方案踩坑全记录）
├── README.md                  # 本文件
└── .gitignore
```

---

## 架构设计

```
┌─────────────────────────────────────────────┐
│              浏览器 (Web 前端)                │
│         Tailwind CSS + Vanilla JS SPA        │
└────────────────────┬────────────────────────┘
                     │ HTTP / REST API
                     ▼
┌─────────────────────────────────────────────┐
│           FastAPI 后端服务 (:8000)            │
│                                             │
│  ┌───────────┐  ┌──────────┐  ┌──────────┐ │
│  │ 路由层     │→│ 业务逻辑  │→│ 缓存层    │ │
│  │ 13个端点   │  │ do_xxx() │  │ _cache   │ │
│  └───────────┘  └────┬─────┘  └──────────┘ │
│                        │                     │
│  ┌─────────────────────▼───────────────────┐ │
│  │         串口管理器 (SerialManager)        │ │
│  │   上下文管理器 / 自动开合 / 异常安全       │ │
│  └─────────────────────┬───────────────────┘ │
└────────────────────────┼─────────────────────┘
                         │ Serial (COM3 @ 115200)
                         ▼
              ┌──────────────────────┐
              │   M100M-B2 (Y410E)    │
              │   4G 模组 + SIM 卡     │
              └──────────────────────┘
```

### 性能优化要点

1. **Dashboard 合并接口**：`GET /api/dashboard` 在一次串口会话内完成全部 AT 指令，相比分开调用 `/api/status` + `/api/sms/list` 减少约 50% 耗时（从 ~15s 降至 ~8s）
2. **内存缓存系统**：多级 TTL 避免高频轮询时反复访问串口（串口每次交互约 0.5-2s）
3. **内部函数复用**：`_do_status_cmds(ser)` 和 `_do_list_cmds(ser)` 为接受串口对象的内部函数，被多个业务函数共享调用，消除重复代码
4. **线程安全**：发送记录列表使用 `threading.Lock` 保护并发读写

---

## 故障排查

### SIM 卡相关问题

| 现象 | 原因 | 解决方法 |
|------|------|----------|
| CME ERROR: 10 | SIM 未检测到 | 重新插拔 + 断电重启模块 |
| CME ERROR: 14 | SIM 需要 PIN | 输入 PIN 码或使用无锁 SIM 卡 |
| 换卡后检测不到 | 热插拔无效 | 必须断电重启模块才能识别新卡 |

### 发送问题

| 现象 | 原因 | 解决方法 |
|------|------|----------|
| 返回 OK 但手机收不到 | SMSC 短信中心号错误 | 用 `AT+CSCA?` 查询正确值 |
| CME ERROR: 500 | 未知错误 | 检查 SIM 是否欠费/停机 |
| CME ERROR: 50 | 编码不支持 | 改用 Text + IRA + UCS-2BE 方案 |
| 中文乱码 | 编码方案错误 | 确认使用 utf-16-be 编码 |

### SMSC 短信中心号参考

| 运营商 | 地区 | SMSC |
|--------|------|------|
| 中国移动 | 绍兴 | `+8613800571500` |
| 中国联通 | 全国通用 | `+8613010110500` |

> 用 `AT+CSCA?` 查询当前设置的 SMSC，用 `AT+CSCA="+86xxx",145` 设置新值。
> 注意：移动绍兴的号码是 **057** 不是 575！

### 英文短信发送

Text 模式 + IRA + ASCII 文本即可，无需特殊编码。参考 `sms_text_mode.py`：

```python
ser.write(b'AT+CMGS="13800138000"\r\n')
time.sleep(1)
ser.write(b'Hello from SMS Cat!\x1A')  # ASCII 直接写
```

### 物联卡兼容性

不推荐使用物联卡。很多物联卡的 SMS 功能被运营商限制（仅能接收验证码），建议使用普通手机 SIM 卡。

---

## 开发调试工具

```bash
# 快速检查 SIM + 网络 + 信号状态
python quick_check.py

# 深度诊断（SIM/网络/SMSC/CSMP 全套）
python deep_diagnose.py

# 全面对比测试（英文 + 中文多种编码方案对比）
python full_diagnose.py
```

---

## 技术栈

| 层 | 技术 | 说明 |
|----|------|------|
| **后端语言** | Python 3.9+ | |
| **Web 框架** | FastAPI + Uvicorn | 高性能异步 API |
| **串口通信** | pyserial | 与模组的物理通信层 |
| **配置解析** | tomli (stdlib) | TOML 格式配置文件 |
| **前端框架** | Vanilla JS | Hash-based SPA Router |
| **UI 框架** | Tailwind CSS v3 (CDN) | 无需构建工具 |
| **图标字体** | Material Symbols | Google 图标库 |
| **硬件** | M100M-B2 (Y410E) | LTE Cat.1 bis 4G 模组 |

---

## 许可证

MIT License

Copyright (c) 2026 jewelryxuan

基于 [zhu88136797/smsCat](https://github.com/zhu88136797/smsCat) 项目开发。
