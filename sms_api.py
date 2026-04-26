"""
M100M-B2 / Y410E 4G模组 短信猫 RESTful API 服务
===============================================
启动方式: python sms_api.py
访问地址: http://localhost:8000
API文档: http://localhost:8000/docs (自动生成的Swagger UI)
配置文件: config.toml（与脚本同目录）

POST /api/sms/send  发送短信
请求体: {"Mobile": "13800138000", "Content": "你好，测试短信！"}

配置优先级: 环境变量 > 配置文件 > 默认值
"""

import serial
import time
import threading
import io
import sys
import os
from pathlib import Path
try:
    import tomllib
except ImportError:
    try:
        import toml as tomllib
    except ImportError:
        tomllib = None
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

# 修复Windows控制台编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


# ====== 配置加载 ======
def load_config() -> dict:
    """
    加载配置，优先级：环境变量 > config.toml > 默认值
    支持通过环境变量覆盖：
      SMS_COM_PORT, SMS_BAUD_RATE, SMS_SERVER_HOST, SMS_SERVER_PORT 等
    """
    # 默认值
    defaults = {
        "serial": {
            "port": "COM3",
            "baud_rate": 115200,
            "timeout": 3,
        },
        "server": {
            "host": "0.0.0.0",
            "port": 8000,
        },
        "sms": {
            "cmd_wait": 1.0,
            "send_wait": 5.0,
            "max_content_length": 500,
            "max_batch_size": 50,
            "batch_interval": 1.0,
        }
    }

    # 查找配置文件（脚本同目录下的 config.toml）
    config_path = Path(__file__).parent / "config.toml"
    config_from_file = {}

    if config_path.exists() and tomllib is not None:
        try:
            with open(config_path, "rb") as f:
                config_from_file = tomllib.load(f)
            print(f"[CONFIG] 已加载配置文件: {config_path}")
        except Exception as e:
            print(f"[WARN] 配置文件读取失败: {e}，使用默认值")
    elif not tomllib and config_path.exists():
        print("[WARN] 需要安装 tomllib/toml 库来支持配置文件: pip install tomli-w")
    elif not config_path.exists():
        print(f"[INFO] 未找到配置文件: {config_path}，使用默认值")

    # 深度合并：defaults <- file <- env
    def deep_merge(base, override):
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    merged = deep_merge(defaults, config_from_file)

    # 环境变量覆盖（最高优先级）
    env_mappings = {
        "SMS_COM_PORT": ("serial", "port"),
        "SMS_BAUD_RATE": ("serial", "baud_rate"),
        "SMS_SERIAL_TIMEOUT": ("serial", "timeout"),
        "SMS_SERVER_HOST": ("server", "host"),
        "SMS_SERVER_PORT": ("server", "port"),
        "SMS_CMD_WAIT": ("sms", "cmd_wait"),
        "SMS_SEND_WAIT": ("sms", "send_wait"),
        "SMS_MAX_CONTENT_LENGTH": ("sms", "max_content_length"),
        "SMS_MAX_BATCH_SIZE": ("sms", "max_batch_size"),
        "SMS_BATCH_INTERVAL": ("sms", "batch_interval"),
    }

    for env_key, (section, key) in env_mappings.items():
        env_val = os.environ.get(env_key)
        if env_val is not None:
            # 尝试转换为正确的类型
            current_type = type(merged[section][key])
            if current_type == int:
                env_val = int(env_val)
            elif current_type == float:
                env_val = float(env_val)
            merged[section][key] = env_val
            print(f"[ENV] {env_key}={env_val}")

    return merged


config = load_config()

# 提取为全局变量（方便使用）
COM_PORT: str = config["serial"]["port"]
BAUD_RATE: int = config["serial"]["baud_rate"]
SERIAL_TIMEOUT: int = config["serial"]["timeout"]
SERVER_HOST: str = config["server"]["host"]
SERVER_PORT: int = config["server"]["port"]
CMD_WAIT: float = config["sms"]["cmd_wait"]
SEND_WAIT: float = config["sms"]["send_wait"]
MAX_CONTENT_LENGTH: int = config["sms"]["max_content_length"]
MAX_BATCH_SIZE: int = config["sms"]["max_batch_size"]
BATCH_INTERVAL: float = config["sms"]["batch_interval"]
# ===================

# 串口锁（防止并发请求冲突）
serial_lock = threading.Lock()

# 全局串口对象（复用连接）
_serial_port: Optional[serial.Serial] = None


class SmsRequest(BaseModel):
    """发送短信请求体"""
    Mobile: str = Field(..., description="接收手机号（11位）", pattern=r"^1\d{10}$")
    Content: str = Field(..., description="短信内容（最大500字）", min_length=1, max_length=MAX_CONTENT_LENGTH)


class ResponseStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


class SmsResponse(BaseModel):
    """API统一响应格式"""
    status: ResponseStatus
    message: str
    data: Optional[dict] = None


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    module_connected: bool
    sim_ready: bool


def contains_non_ascii(text: str) -> bool:
    """检查文本是否包含非ASCII字符（如中文）"""
    return any(ord(char) > 127 for char in text)


def build_pdu(phone_number: str, content: str) -> tuple:
    """
    构建 PDU 格式短信数据（支持UCS-2中文编码）
    返回 (pdu_hex_string, pdu_length_in_bytes)
    
    PDU格式说明:
      00        - SMSC长度(0=使用默认)
      11        - SMS-SUBMIT
      00        - TP-MR
      XX        - 目标地址长度
      91        - 国际号码
      [交换后号码]- 目标号码
      00        - 协议标识
      08/00     - DCS(UCS-2/GSM7)
      AA        - 有效期(4天)
      UDL       - 用户数据长度
      [HEX内容] - 编码后的用户数据
    """
    num = phone_number.strip()
    if num.startswith("+"):
        num = num[1:]
    if num.startswith("86") and len(num) == 13:
        num = num[2:]

    number_len = len(num)
    if number_len % 2 != 0:
        num += "F"

    swapped_num = ""
    for i in range(0, len(num), 2):
        swapped_num += num[i + 1] + num[i]

    if contains_non_ascii(content):
        encoded = content.encode("utf-16-be")
        dcs = "08"
        udl = format(len(encoded), "02X")
    else:
        encoded = content.encode("ascii")
        dcs = "00"
        udl = format(len(content), "02X")

    hex_content = encoded.hex().upper()

    pdu = f"00110000{number_len:02X}91{swapped_num}00{dcs}AA{udl}{hex_content}"
    return pdu, len(pdu) // 2


def get_serial() -> serial.Serial:
    """获取或创建串口连接（带缓存）"""
    global _serial_port
    if _serial_port is None or not _serial_port.is_open:
        _serial_port = serial.Serial(COM_PORT, BAUD_RATE, timeout=SERIAL_TIMEOUT)
        time.sleep(0.5)  # 等待串口稳定
    return _serial_port


def send_at_cmd(ser: serial.Serial, cmd: str, wait: float = CMD_WAIT) -> str:
    """发送AT命令并读取响应"""
    ser.reset_input_buffer()
    ser.write((cmd + "\r\n").encode("utf-8"))
    time.sleep(wait)
    response = b""
    while ser.in_waiting > 0:
        response += ser.read(ser.in_waiting)
        time.sleep(0.05)
    return response.decode("utf-8", errors="replace").strip()


def send_sms_raw(phone: str, content: str) -> dict:
    """
    执行完整的PDU模式短信发送（自动处理中文UCS-2编码）
    PDU模式比文本模式兼容性更好，中文短信100%可靠
    """
    # 构建PDU数据
    pdu, pdu_len = build_pdu(phone, content)
    need_ucs2 = contains_non_ascii(content)

    result = {
        "phone": phone,
        "content": content,
        "mode": "PDU",
        "charset": "UCS-2" if need_ucs2 else "GSM7",
        "pdu_length": pdu_len,
        "at_test": False,
        "sim_ready": False,
        "pdu_mode": False,
        "sent": False,
        "cmgs_response": "",
        "error": None
    }

    ser = get_serial()

    # Step 1: 测试通信
    resp = send_at_cmd(ser, "AT")
    if "OK" not in resp:
        result["error"] = f"模块无响应，返回: {resp}"
        return result
    result["at_test"] = True

    # Step 2: 检查SIM卡
    resp = send_at_cmd(ser, "AT+CPIN?")
    if "READY" not in resp:
        result["error"] = f"SIM卡未就绪，返回: {resp}"
        return result
    result["sim_ready"] = True

    # Step 3: 设置PDU模式（关键：不是文本模式！）
    resp = send_at_cmd(ser, "AT+CMGF=0")
    if "OK" not in resp:
        result["error"] = f"无法设置PDU模式，返回: {resp}"
        return result
    result["pdu_mode"] = True

    # Step 4: 发送CMGS命令 + 等待 > 提示符
    cmd = f'AT+CMGS={pdu_len}'
    ser.reset_input_buffer()
    ser.write((cmd + "\r\n").encode("utf-8"))
    time.sleep(1)

    # 循环读取 > 提示符
    prompt = b""
    got_prompt = False
    for _ in range(30):
        if ser.in_waiting > 0:
            chunk = ser.read(ser.in_waiting)
            prompt += chunk
            if b">" in chunk or ">" in chunk.decode("utf-8", errors="replace"):
                got_prompt = True
                break
        time.sleep(0.1)

    if not got_prompt:
        result["error"] = f"未收到>提示符，返回: {prompt.decode('utf-8', errors='replace')}"
        return result

    # Step 5: 发送PDU数据 + Ctrl+Z (0x1A)
    ser.write(pdu.encode("ascii"))
    time.sleep(0.15)
    ser.write(b"\x1A")
    time.sleep(SEND_WAIT)

    # 读取发送结果
    result_resp = b""
    while ser.in_waiting > 0:
        result_resp += ser.read(ser.in_waiting)
        time.sleep(0.05)

    result_str = result_resp.decode("utf-8", errors="replace").strip()
    result["cmgs_response"] = result_str

    if "+CMGS:" in result_str or "OK" in result_str:
        result["sent"] = True
    else:
        result["error"] = f"发送失败，返回: {result_str}"

    return result


@app.get("/", tags=["Root"])
async def root():
    """根路径 - API欢迎信息和当前配置"""
    return {
        "service": "SMS Gateway API (M100M-B2)",
        "version": "1.0.0",
        "config": {
            "serial_port": COM_PORT,
            "baud_rate": BAUD_RATE,
            "server_host": SERVER_HOST,
            "server_port": SERVER_PORT,
        },
        "endpoints": {
            "send_sms": "/api/sms/send (POST)",
            "batch_sms": "/api/sms/batch (POST)",
            "health": "/api/health (GET)",
            "config": "/api/config (GET)",
            "docs": "/docs (Swagger UI)"
        }
    }


@app.get("/api/config", tags=["System"])
async def get_config():
    """
    ## 查看当前配置

    返回当前加载的所有配置项（不包含敏感信息），
    方便确认服务运行参数是否正确。
    """
    return {
        "source": str(Path(__file__).parent / "config.toml"),
        "serial": {
            "port": COM_PORT,
            "baud_rate": BAUD_RATE,
            "timeout": SERIAL_TIMEOUT,
        },
        "server": {
            "host": SERVER_HOST,
            "port": SERVER_PORT,
        },
        "sms": {
            "cmd_wait": CMD_WAIT,
            "send_wait": SEND_WAIT,
            "max_content_length": MAX_CONTENT_LENGTH,
            "max_batch_size": MAX_BATCH_SIZE,
            "batch_interval": BATCH_INTERVAL,
        }
    }


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """健康检查 - 检查模块和SIM卡状态"""
    try:
        with serial_lock:
            ser = get_serial()
            resp = send_at_cmd(ser, "AT")
            module_ok = "OK" in resp

            sim_ok = False
            if module_ok:
                resp = send_at_cmd(ser, "AT+CPIN?")
                sim_ok = "READY" in resp

            return HealthResponse(
                status="ok" if module_ok else "error",
                module_connected=module_ok,
                sim_ready=sim_ok
            )
    except Exception as e:
        return HealthResponse(status="error", module_connected=False, sim_ready=False)


@app.post("/api/sms/send", response_model=SmsResponse, tags=["SMS"])
async def send_sms(req: SmsRequest):
    """
    ## 发送短信

    **请求示例:**
    ```json
    {
        "Mobile": "13800138000",
        "Content": "你好，这是一条测试短信！"
    }
    ```

    **成功响应:**
    ```json
    {
        "status": "success",
        "message": "短信发送成功",
        "data": {
            "phone": "13800138000",
            "content": "你好，这是一条测试短信！",
            "sent": true,
            "cmgs_response": "+CMGS: 181\\nOK"
        }
    }
    ```
    """
    # 参数校验
    if len(req.Mobile) != 11 or not req.Mobile.startswith("1"):
        raise HTTPException(status_code=400, detail="手机号格式错误，需要11位中国手机号")

    if not req.Content.strip():
        raise HTTPException(status_code=400, detail="短信内容不能为空")

    try:
        with serial_lock:
            result = send_sms_raw(req.Mobile, req.Content)

        if result["sent"]:
            return SmsResponse(
                status=ResponseStatus.SUCCESS,
                message="短信发送成功",
                data={
                    "phone": result["phone"],
                    "content": result["content"],
                    "sent": True,
                    "cmgs_response": result["cmgs_response"]
                }
            )
        else:
            error_msg = result.get("error") or "未知错误"
            raise HTTPException(status_code=500, detail=f"短信发送失败: {error_msg}")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"服务内部错误: {str(e)}")


@app.post("/api/sms/batch", response_model=SmsResponse, tags=["SMS"])
async def send_batch_sms(requests: list[SmsRequest]):
    """
    ## 批量发送短信

    **请求示例:**
    ```json
    [
        {"Mobile": "13800138000", "Content": "你好"},
        {"Mobile": "13900139000", "Content": "测试"}
    ]
    ```

    注意：批量发送是**串行执行**的（因为只有一个串口口），
    每条短信大约需要3-5秒。
    """
    if len(requests) == 0:
        raise HTTPException(status_code=400, detail="请求列表不能为空")

    if len(requests) > MAX_BATCH_SIZE:
        raise HTTPException(status_code=400, detail=f"单次最多发送{MAX_BATCH_SIZE}条短信")

    results = []
    success_count = 0
    fail_count = 0

    try:
        with serial_lock:
            for req in requests:
                result = send_sms_raw(req.Mobile, req.Content)
                results.append({
                    "phone": req.Mobile,
                    "sent": result["sent"],
                    "error": result.get("error")
                })
                if result["sent"]:
                    success_count += 1
                else:
                    fail_count += 1
                # 两条短信之间间隔（可配置）
                time.sleep(BATCH_INTERVAL)

        return SmsResponse(
            status=ResponseStatus.SUCCESS,
            message=f"批量发送完成: 成功{success_count}条, 失败{fail_count}条",
            data={
                "total": len(requests),
                "success": success_count,
                "failed": fail_count,
                "details": results
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量发送异常: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    print("=" * 55)
    print("   SMS Gateway API - M100M-B2 / Y410E 短信猫服务")
    print("=" * 55)
    print(f"   启动地址: http://{SERVER_HOST}:{SERVER_PORT}")
    print(f"   API文档:  http://{SERVER_HOST}:{SERVER_PORT}/docs")
    print(f"   配置文件: {Path(__file__).parent / 'config.toml'}")
    print(f"   串口端口: {COM_PORT} @ {BAUD_RATE}")
    print(f"   发送接口: POST /api/sms/send")
    print(f"   健康检查: GET  /api/health")
    print("=" * 55)

    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
