# smsCat - M100M-B2 (Y410E) 4G短信猫

> 基于 **移远 Y410E (ASR平台)** 4G模组的中文短信收发解决方案。经过大量实测验证，**Text模式 + IRA + UCS-2 BigEndian 编码**为唯一可靠的中文短信发送方案。

## 硬件配置

| 项目 | 规格 |
|------|------|
| **模组** | M100M-B2（Y410E 芯片） |
| **平台** | ASR (翱捷科技) |
| **封装** | 双排排针 |
| **转换器** | CH340 USB-TTL |
| **串口** | COM3 @ 115200 baud |
| **SIM卡** | 普通手机SIM卡（移动/联通均可） |

### 支持的网络和频段

| 制式 | 频段 |
|------|------|
| **LTE FDD** | B1(2100MHz), B3(1800MHz), B5(850MHz), B8(900MHz) |
| **LTE TDD** | B34, B38, B39, B40, B41 |
| **运营商覆盖** | 中国移动 ✅ / 中国联通 ✅ / 中国电信 ✅ |

### 已验证的 SIM 卡

| 运营商 | IMSI前缀 | 状态 |
|--------|---------|------|
| 中国移动 | 460009834801410 | ✅ 正常 |
| 中国联通 | 460015067984318 | ✅ 正常 |

---

## 中文短信发送方案（核心成果）

> 详细文档见 [中文发送.md](./中文发送.md)

### 为什么这个方案是最终答案？

经过 **20+ 次实测**，测试了以下所有组合：

| 方案 | 结果 |
|------|------|
| PDU模式(CMGF=0) + DCS=08 | ❌ 手机收不到（模组返回OK但投递失败）|
| PDU + SMSC编码在PDU中 | ❌ 同上，Y410E的PDU实现可能有兼容性问题 |
| Text + GSM/ASCII编码中文 | ❌ 乱码 |
| Text + GBK编码 | ❌ 乱码（DCS标志位未设置）|
| Text + GB2312编码 | ❌ 乱码 |
| Text + UTF-8编码 | ❌ 不支持(CME ERROR:50) |
| Text + AT+CSCS="UCS2" | ❌ 无>提示符返回（Y410E UCS2模式有bug）|
| **Text + IRA + UCS-2 BigEndian** | **✅ 唯一可用！中文正常显示** |

### 发送流程

```
AT                    → OK              (基础测试)
AT+CPIN?              → READY           (SIM卡就绪)
AT+CMGF=1             → OK              (Text模式)
AT+CSCS="IRA"         → OK              (字符集设为IRA)
AT+CMGS="手机号"       → >               (等待提示符)
[写入 utf-16-be 编码的字节流]             (中文内容)
Ctrl+Z (0x1A)         → +CMGS: xxx OK   (发送成功)
```

### Python 核心代码

```python
import serial, time

# 编码：将中文文本转为 UCS-2 BigEndian 字节
enc_data = "你好".encode('utf-16-be')

ser = serial.Serial('COM3', 115200, timeout=5)
ser.write(b'AT+CMGF=1\r\n')          # Text模式
time.sleep(0.5)
ser.write(b'AT+CSCS="IRA"\r\n')      # IRA字符集
time.sleep(0.5)
ser.write(b'AT+CMGS="13800138000"\r\n')
time.sleep(1)
ser.write(enc_data)                   # 写入编码数据
time.sleep(0.15)
ser.write(b'\x1A')                    # Ctrl+Z 发送
```

---

## 项目文件说明

### 核心脚本（可直接使用）

| 文件 | 用途 |
|------|------|
| `sms_ucs2be_send.py` | **推荐使用** - Text+IRA+UCS2BE 中文短信发送脚本 |
| `sms_text_mode.py` | Text模式英文短信发送 |
| `sms_api.py` | FastAPI 短信服务（HTTP API接口）|
| `config.toml` | 配置文件（串口/波特率/API端口等）|

### 调试/诊断脚本（开发过程记录）

| 文件 | 用途 |
|------|------|
| `quick_check.py` | 快速检查 SIM + 网络 + 信号状态 |
| `deep_diagnose.py` | 深度诊断（SIM/网络/SMSC/CSMP等全套）|
| `full_diagnose.py` | 全面对比测试（英文+中文多种编码）|
| `diagnose_smsc.py` | SMSC 短信中心号诊断 |
| `fix_network.py` | 网络注册修复 |
| `sms_test.py` | 早期 PDU 模式测试 |
| `sms_ucs2_test.py` | UCS-2 显式设置 + PDU 测试 |
| `sms_official_test.py` | 官方文档格式 PDU 测试 |
| `final_pdu_test.py` | 最终 PDU 方案测试 |
| `sms_text_chinese.py` | Text模式多编码中文测试 |
| `sms_text_ira.py` | Text+IRA 多字符集对比测试 |
| `sms_text_unicode.py` | Text+Unicode 尝试 |
| `sms_text_csmp.py` | CSMP DCS 设置测试 |

### 文档

| 文件 | 内容 |
|------|------|
| [中文发送.md](./中文发送.md) | **核心文档** - 中文短信完整方案 + 踩坑记录 |
| `research_report_sms_gateway_hardware.md` | 短信网关硬件选型研究报告 |
| `research_report_ttgo_tcall_guide.md` | TTGO T-Call 开发指南 |
| `research_report_miniprogram_data_access.md` | 小程序数据访问研究 |
| `research_plan_ai_product_integration.md` | AI产品集成方案 |
| `get_weather_now.py` | 天气数据获取（用于构造天气短信内容）|

---

## 使用方法

### 1. 快速发一条中文短信

编辑 `sms_ucs2be_send.py` 中的手机号和内容：

```python
PHONE = '目标手机号'
SMS_TEXT = '要发送的中文内容'
```

然后运行：

```bash
python sms_ucs2be_send.py
```

### 2. HTTP API 服务

启动 FastAPI 服务：

```bash
python sms_api.py
```

然后通过 HTTP 接口发送：

```bash
POST /api/sms/send
Content-Type: application/json

{"Mobile": "13800138000", "Content": "你好！"}
```

配置文件 `config.toml` 可修改端口、串口等参数。

### 3. 发送前检查

如果遇到问题，先运行诊断：

```bash
python quick_check.py    # 快速检查
python deep_diagnose.py  # 深度诊断
```

---

## 常见问题

### Q: 换了SIM卡后检测不到？
A: SIM卡热插拔无效，必须**断电重启模块**才能重新识别新卡。

### Q: CME ERROR: 10 是什么意思？
A: 表示 SIM 卡未插入或未检测到。重新插拔 SIM 卡 + 断电重启模块。

### Q: 模组返回 +CMGS OK 但手机收不到？
A: 最常见原因是 **SMSC 短信中心号错误**。用 `AT+CSCA?` 查询正确值，确认与脚本一致。
- 中国移动绍兴：`+8613800571500`（注意是057不是575！）
- 联通/电信的 SMSC 不同，需查询当地值

### Q: 英文怎么发？
A: Text模式 + IRA + 直接ASCII文本即可，不需要任何特殊编码。参考 `sms_text_mode.py`。

### Q: 支持物联卡吗？
A: 不推荐。很多物联卡的短信功能被限制（只能收验证码），建议用普通手机SIM卡。

---

## 技术原理

### Y410E 芯片简介

Y410E 是翱捷科技（ASR）推出的 LTE Cat.1 bis 无线通信模组，主要特点：

- **集成基带、射频、电源管理于一体**
- 支持 LTE FDD/TDD 双模
- 低功耗设计（适合电池供电场景）
- 丰富的 AT 指令集兼容主流模组
- 广泛应用于 IoT 终端、POS机、DTU等场景

### 为什么 Text 模式的 UCS-2BE 能工作而其他不行？

这是一个有趣的发现。正常情况下，Text 模式下应该通过 `AT+CSCS="UCS2"` 来发送 Unicode 内容，但 Y410E 的 UCS2 字符集模式存在 bug——发送 `AT+CSCS="UCS2"` 后，后续的 `AT+CMGS` 命令不会返回 `>` 提示符，导致无法输入内容。

**变通方案**：保持字符集为 IRA（纯字节透传模式），手动将中文用 `utf-16-be` 编码为字节后直接写入串口。模组的协议栈会自动将这组字节作为 UCS-2 数据打包进 SMS PDU 中，并设置正确的 DCS（Data Coding Scheme = 0x08），使接收端手机能够正确解码显示中文。

### 短信中心号(SMSC)的重要性

PDU 模式下，SMSC 需要显式编码在数据包中。如果 SMSC 写错，模组虽然返回 OK（因为它只负责把消息交给基站），但运营商短信中心会因为目标 SMSC 不存在而丢弃消息，导致手机永远收不到。这是调试过程中最隐蔽的问题之一。

---

## 许可证

MIT License

## 作者

zhu88136797
