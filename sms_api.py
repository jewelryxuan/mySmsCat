"""
M100M-B2 / Y410E 4G模组 短信猫 RESTful API 服务 v2.0
=====================================================
验证通过的发送方案: Text模式 + IRA字符集 + UCS-2 BigEndian编码

启动方式: python sms_api.py
访问地址: http://localhost:8000
API文档: http://localhost:8000/docs (Swagger UI)
配置文件: config.toml

=== 接口列表 ===
POST   /api/sms/send          发送短信（中文/英文自动识别）
POST   /api/sms/batch         批量发送短信
GET    /api/sms/list          获取已存储短信列表
GET    /api/sms/read/{index}  读取指定序号的短信
DELETE /api/sms/delete/{index} 删除指定序号短信
DELETE /api/sms/delete/all     清空所有已读短信
GET    /api/status            模组状态检查（SIM/网络/信号）
GET    /                    根路径信息
"""

import serial
import time
import threading
import io
import sys
import os
from pathlib import Path
from binascii import unhexlify
try:
    import tomllib
except ImportError:
    try:
        import toml as tomllib
    except ImportError:
        tomllib = None
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


# ====== 配置加载 ======

def load_config() -> dict:
    defaults = {
        "serial": {"port": "COM3", "baud_rate": 115200, "timeout": 5},
        "server": {"host": "0.0.0.0", "port": 8000},
        "sms": {
            "cmd_wait": 1.0,
            "send_wait": 6.0,
            "prompt_wait": 10.0,
            "max_content_length": 500,
            "max_chinese_chars": 70,
            "max_batch_size": 50,
            "batch_interval": 1.0,
        }
    }
    config_path = Path(__file__).parent / "config.toml"
    config_from_file = {}
    if config_path.exists() and tomllib is not None:
        try:
            with open(config_path, 'rb') as f:
                config_from_file = tomllib.load(f)
        except Exception as e:
            print(f"[WARN] config.toml read failed: {e}")
    elif not config_path.exists():
        print(f'[INFO] No config.toml at {config_path}, using defaults')

    def deep_merge(base, override):
        result = base.copy()
        for k, v in override.items():
            if k in result and isinstance(result[k], dict) and isinstance(v, dict):
                result[k] = deep_merge(result[k], v)
            else:
                result[k] = v
        return result

    merged = deep_merge(defaults, config_from_file)

    env_map = {
        "SMS_COM_PORT": ("serial", "port"),
        "SMS_BAUD_RATE": ("serial", "baud_rate"),
        "SMS_SERVER_HOST": ("server", "host"),
        "SMS_SERVER_PORT": ("server", "port"),
    }
    for env_key, (sec, key) in env_map.items():
        val = os.environ.get(env_key)
        if val is not None:
            if type(merged[sec][key]) == int:
                val = int(val)
            merged[sec][key] = val
    return merged


config = load_config()
COM_PORT = config["serial"]["port"]
BAUD_RATE = int(config["serial"]["baud_rate"])
SERIAL_TIMEOUT = int(config["serial"]["timeout"])
SERVER_HOST = config["server"]["host"]
SERVER_PORT = int(config["server"]["port"])
CMD_WAIT = float(config["sms"]["cmd_wait"])
SEND_WAIT = float(config["sms"]["send_wait"])
PROMPT_WAIT = float(config["sms"]["prompt_wait"])
MAX_CONTENT_LENGTH = int(config["sms"]["max_content_length"])
MAX_CHINESE_CHARS = int(config["sms"]["max_chinese_chars"])


# ====== FastAPI App ======

app = FastAPI(
    title="SMS Cat API",
    description="M100M-B2 (Y410E) 4G模块 短信收发RESTful API服务 | 方案: Text+IRA+UCS2BE",
    version="2.0.0",
)

# 串口锁，防止并发请求冲突
serial_lock = threading.Lock()


# ====== 数据模型 ======

class SmsRequest(BaseModel):
    Mobile: str = Field(..., description="接收手机号（11位）")
    Content: str = Field(..., description="短信内容", min_length=1, max_length=MAX_CONTENT_LENGTH)


class BatchRequest(BaseModel):
    messages: List[SmsRequest] = Field(..., max_items=50, description="批量短信列表")


class ResponseStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


class ApiResponse(BaseModel):
    status: ResponseStatus
    message: str
    data: Optional[dict] = None


class SmsMessage(BaseModel):
    index: int
    sender: str
    time: str
    status: str
    content: Optional[str] = None
    raw_hex: Optional[str] = None


class StatusInfo(BaseModel):
    module_connected: bool
    sim_ready: bool
    imsi: Optional[str] = None
    operator: Optional[str] = None
    signal: Optional[int] = None
    network_registered: bool
    sms_count: int
    storage_total: int


# ====== 串口操作核心 ======

class SerialManager:
    """每次操作独立开/关串口，用上下文管理器确保释放"""

    def __init__(self):
        self._ser = None

    def __enter__(self):
        self._ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=SERIAL_TIMEOUT)
        time.sleep(0.8)  # 等待串口稳定和模组响应就绪
        return self._ser

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._ser and self._ser.is_open:
            self._ser.close()
        self._ser = None
        return False


def send_at(ser: serial.Serial, cmd: str, wait: float = CMD_WAIT) -> str:
    """发送AT命令并读取完整响应"""
    ser.reset_input_buffer()
    ser.write((cmd + '\r\n').encode('ascii'))
    time.sleep(wait)
    buf = b''
    deadline = time.time() + wait + 1
    while time.time() < deadline:
        if ser.in_waiting > 0:
            buf += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
    return buf.decode('utf-8', errors='replace').strip()


def wait_prompt(ser: serial.Serial, timeout: float = PROMPT_WAIT) -> tuple[bool, bytes]:
    """等待 > 提示符"""
    buf = b''
    deadline = time.time() + timeout
    while time.time() < deadline:
        if ser.in_waiting > 0:
            chunk = ser.read(ser.in_waiting)
            buf += chunk
            if b'>' in chunk:
                return True, buf
        time.sleep(0.05)
    return False, buf


def decode_sms_content(raw: str) -> str:
    """
    解码短信原始内容。
    模组返回的Text模式下接收到的内容可能是：
    - 直接可读文本（英文/数字）
    - UCS-2 BE hex编码（中文），需要 utf-16-be 解码
    """
    # 去掉引号和空白
    clean = raw.strip().strip('"')

    # 如果全是hex字符且长度足够，尝试当作UCS2BE hex解码
    if len(clean) >= 8 and len(clean) % 2 == 0:
        try:
            if all(c in '0123456789ABCDEFabcdef' for c in clean):
                decoded = unhexlify(clean).decode('utf-16-be', errors='strict')
                # 验证解码结果包含有效Unicode字符（排除纯ASCII误判）
                if any(ord(c) > 127 for c in decoded):
                    return decoded
        except Exception:
            pass

    # 直接返回原文
    return raw.strip('"')


def parse_cmgl_line(header: str) -> dict:
    """解析 CMGL 返回的头行信息"""
    # 格式: +CMGL: index,"status","sender",,"time"
    info = {'index': 0, 'status': '', 'sender': '', 'time': ''}
    parts = header.replace('+CMGL:', '').strip().split(',')
    if len(parts) >= 1:
        info['index'] = int(parts[0].strip())
    if len(parts) >= 2:
        info['status'] = parts[1].strip().strip('"')
    if len(parts) >= 3:
        info['sender'] = parts[2].strip().strip('"')
    if len(parts) >= 5:
        info['time'] = parts[4].strip().strip('"')
    return info


# ====== 业务逻辑：发送短信 ======

def do_send_sms(phone: str, content: str) -> dict:
    """
    执行短信发送（使用验证通过的 Text+IRA+UCS2BE 方案）
    每次调用内部管理串口生命周期：打开→操作→关闭
    """
    has_chinese = any(ord(c) > 127 for c in content)

    result = {
        "phone": phone,
        "content": content,
        "has_chinese": has_chinese,
        "encoded_bytes": 0,
        "sent": False,
        "cmgs_response": "",
        "error": None,
    }

    with SerialManager() as ser:
        # 1. AT测试
        resp = send_at(ser, 'AT')
        if 'OK' not in resp:
            result['error'] = f'模块无响应: {resp}'
            return result

        # 2. SIM卡
        resp = send_at(ser, 'AT+CPIN?')
        if 'READY' not in resp:
            result['error'] = f'SIM卡未就绪: {resp}'
            return result

        # 3. Text模式
        resp = send_at(ser, 'AT+CMGF=1')
        if 'OK' not in resp:
            result['error'] = f'Text模式设置失败: {resp}'
            return result

        # 4. IRA字符集
        resp = send_at(ser, 'AT+CSCS="IRA"')
        if 'OK' not in resp:
            result['error'] = f'字符集设置失败: {resp}'
            return result

        # 5. 编码内容
        enc_data = content.encode('utf-16-be')  # UCS-2 BigEndian
        result['encoded_bytes'] = len(enc_data)
        chinese_char_count = len(enc_data) // 2

        if chinese_char_count > MAX_CHINESE_CHARS:
            result['error'] = f'内容超长: {chinese_char_count}字（上限{MAX_CHINESE_CHARS}字/140字节）'
            return result

        # 6. 发送（注意：不能使用send_at，因为它会消费掉>提示符）
        ser.reset_input_buffer()
        ser.write(f'AT+CMGS="{phone}"\r\n'.encode('ascii'))
        time.sleep(1.0)
        got, prompt_buf = wait_prompt(ser)
        if not got:
            result['error'] = f'未收到>提示符: {prompt_buf.decode("utf-8","replace")}'
            return result

        ser.write(enc_data)
        time.sleep(0.15)
        ser.write(b'\x1A')  # Ctrl+Z
        time.sleep(SEND_WAIT)

        # 7. 读结果
        buf = b''
        while ser.in_waiting > 0:
            buf += ser.read(ser.in_waiting)
            time.sleep(0.05)
        result_str = buf.decode('utf-8', errors='replace').strip()
        result['cmgs_response'] = result_str

        if '+CMGS:' in result_str or ('OK' in result_str and '+CMS' in result_str):
            result['sent'] = True
        else:
            result['error'] = f'发送异常: {result_str}'

    # SerialManager.__exit__ 自动关闭串口
    return result


# ====== 业务逻辑：接收/读取/删除短信 ======

def do_list_sms(status_filter: str = "ALL") -> List[dict]:
    """
    读取短信列表
    status_filter: ALL / REC UNREAD / REC READ / STO UNSENT / STO SENT
    """
    messages = []
    with SerialManager() as ser:
        send_at(ser, 'AT')
        send_at(ser, 'AT+CMGF=1', 0.5)
        send_at(ser, 'AT+CSCS="IRA"', 0.5)
        resp = send_at(ser, f'AT+CMGL="{status_filter}"', 3)

        lines = [l.strip() for l in resp.split('\n') if l.strip()]
        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith('+CMGL'):
                info = parse_cmgl_line(line)
                raw_content = ''
                # 下一行是内容
                if i + 1 < len(lines):
                    next_line = lines[i + 1]
                    if not next_line.startswith('+') and next_line != 'OK':
                        raw_content = next_line
                        i += 1
                decoded = decode_sms_content(raw_content) if raw_content else ''
                messages.append({
                    'index': info['index'],
                    'sender': info['sender'],
                    'time': info['time'],
                    'status': info['status'],
                    'content': decoded,
                })
            i += 1
    return messages


def do_read_sms(index: int) -> Optional[dict]:
    """读取指定序号的单条短信详情"""
    with SerialManager() as ser:
        send_at(ser, 'AT')
        send_at(ser, 'AT+CMGF=1', 0.5)
        send_at(ser, 'AT+CSCS="IRA"', 0.5)
        resp = send_at(ser, f'AT+CMGR={index}', 3)

        if '+CMS ERROR' in resp or '+CME ERROR' in resp:
            return None

        lines = [l.strip() for l in resp.split('\n') if l.strip()]
        header_info = {}
        raw_content = ''
        for line in lines:
            if line.startswith('+CMGR'):
                # +CMGR:"status","sender",,"time"
                parts = line.replace('+CMGR:', '').split(',')
                if len(parts) >= 2:
                    header_info['status'] = parts[0].strip().strip('"')
                if len(parts) >= 3:
                    header_info['sender'] = parts[1].strip().strip('"')
                if len(parts) >= 5:
                    header_info['time'] = parts[4].strip().strip('"')
            elif line and not line.startswith('+') and line != 'OK':
                raw_content = line

        if not header_info:
            return None

        return {
            'index': index,
            'sender': header_info.get('sender', ''),
            'time': header_info.get('time', ''),
            'status': header_info.get('status', ''),
            'content': decode_sms_content(raw_content) if raw_content else '',
        }


def do_delete_sms(index: int) -> bool:
    """删除指定序号短信"""
    with SerialManager() as ser:
        send_at(ser, 'AT')
        resp = send_at(ser, f'AT+CMGD={index}', 2)
        return 'OK' in resp


def do_delete_all_read() -> dict:
    """删除所有已读短信"""
    with SerialManager() as ser:
        send_at(ser, 'AT')
        resp = send_at(ser, 'AT+CMGD=1,4', 2)
        return {'ok': 'OK' in resp, 'response': resp}


def do_get_status() -> dict:
    """获取模组完整状态"""
    status = {
        'module_connected': False,
        'sim_ready': False,
        'imsi': None,
        'operator': None,
        'signal': None,
        'network_registered': False,
        'sms_count': 0,
        'storage_total': 10,
    }
    try:
        with SerialManager() as ser:
            resp = send_at(ser, 'AT', 1)
            status['module_connected'] = 'OK' in resp

            if not status['module_connected']:
                return status

            resp = send_at(ser, 'AT+CPIN?', 2)
            status['sim_ready'] = 'READY' in resp

            if status['sim_ready']:
                resp = send_at(ser, 'AT+CIMI', 2)
                if 'ERROR' not in resp:
                    for line in resp.split('\n'):
                        line = line.strip()
                        if line.isdigit() and len(line) > 5:
                            status['imsi'] = line
                            break

                resp = send_at(ser, 'AT+COPS?', 2)
                for line in resp.split('\n'):
                    if 'COPS:' in line:
                        parts = line.split(',')
                        if len(parts) >= 3:
                            op = parts[2].strip().strip('"')
                            status['operator'] = op
                        break

                resp = send_at(ser, 'AT+CSQ', 1)
                for line in resp.split('\n'):
                    if 'CSQ:' in line:
                        rssi = line.split(':')[1].split(',')[0].strip()
                        status['signal'] = int(rssi)
                        break

                resp = send_at(ser, 'AT+CREG?', 1)
                reg_val = '0'
                for line in resp.split('\n'):
                    if 'CREG:' in line:
                        parts = line.split(',')
                        reg_val = parts[-1].strip().rstrip('\r\n').strip() if len(parts) > 1 else '0'
                        break
                status['network_registered'] = reg_val in ('1', '5')

            # 短信数量
            send_at(ser, 'AT+CMGF=1', 0.5)
            resp = send_at(ser, 'AT+CMGL="ALL"', 2)
            count = sum(1 for l in resp.split('\n') if l.strip().startswith('+CMGL'))
            status['sms_count'] = count

            # 存储容量
            resp = send_at(ser, 'AT+CPMS?', 1)
            for line in resp.split('\n'):
                if 'CPMS:' in line:
                    parts = line.split(',')
                    if len(parts) >= 3:
                        total = parts[1].strip()
                        try:
                            status['storage_total'] = int(total)
                        except ValueError:
                            pass
                    break

    except Exception as e:
        status['error'] = str(e)
    return status


# ====== API 接口 ======

@app.get("/", tags=["Root"])
async def root():
    return {
        "service": "SMS Cat API v2.0",
        "module": "M100M-B2 (Y410E)",
        "send_method": "Text Mode + IRA + UCS-2 BigEndian",
        "endpoints": {
            "send": "POST /api/sms/send",
            "batch": "POST /api/sms/batch",
            "list": "GET  /api/sms/list",
            "read": "GET  /api/sms/read/{index}",
            "delete_one": "DELETE /api/sms/delete/{index}",
            "delete_all": "DELETE /api/sms/delete/all",
            "status": "GET  /api/status",
            "docs": "/docs",
        },
    }


@app.post("/api/sms/send", response_model=ApiResponse, tags=["SMS Send"])
async def api_send_sms(req: SmsRequest):
    """## 发送短信（支持中英文自动检测）

    **请求示例:**
    ```json
    {"Mobile": "13800138000", "Content": "你好！祝你工作顺利！"}
    ```
    """
    if len(req.Mobile) != 11 or not req.Mobile.startswith('1'):
        raise HTTPException(400, "手机号格式错误，需要11位中国手机号")
    if not req.Content.strip():
        raise HTTPException(400, "短信内容不能为空")

    with serial_lock:
        result = do_send_sms(req.Mobile, req.Content)

    if result['sent']:
        return ApiResponse(
            status=ResponseStatus.SUCCESS,
            message="短信发送成功",
            data={
                "phone": result['phone'],
                "content": result['content'],
                "has_chinese": result['has_chinese'],
                "encoded_bytes": result['encoded_bytes'],
                "sent": True,
                "cmgs_response": result['cmgs_response'],
            },
        )
    else:
        raise HTTPException(500, detail=f"发送失败: {result.get('error', '未知错误')}")


@app.post("/api/sms/batch", response_model=ApiResponse, tags=["SMS Send"])
async def api_send_batch(batch_req: BatchRequest):
    """## 批量发送短信（串行执行）

    **请求示例:**
    ```json
    {
      "messages": [
        {"Mobile": "13800138000", "Content": "你好"},
        {"Mobile": "13900139000", "Content": "测试"}
      ]
    }
    ```
    """
    msgs = batch_req.messages
    if not msgs:
        raise HTTPException(400, "消息列表不能为空")

    results = []
    ok = 0
    fail = 0

    with serial_lock:
        for req in msgs:
            result = do_send_sms(req.Mobile, req.Content)
            results.append({
                "phone": req.Mobile,
                "content": req.Content[:20] + "..." if len(req.Content) > 20 else req.Content,
                "sent": result['sent'],
                "error": result.get('error'),
            })
            if result['sent']:
                ok += 1
            else:
                fail += 1
            time.sleep(1)

    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        message=f"批量完成: 成功{ok}条, 失败{fail}条",
        data={"total": len(msgs), "success": ok, "failed": fail, "details": results},
    )


@app.get("/api/sms/list", response_model=ApiResponse, tags=["SMS Receive"])
async def api_list_sms(status: str = "ALL"):
    """## 获取已存储短信列表

    **status参数:** ALL / REC UNREAD / REC READ / STO UNSENT / STO SENT
    """
    valid_statuses = ["ALL", "REC UNREAD", "REC READ", "STO UNSENT", "STO SENT"]
    if status.upper() not in valid_statuses:
        raise HTTPException(400, f"无效的status参数，可选值: {valid_statuses}")

    with serial_lock:
        messages = do_list_sms(status.upper())

    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        message=f"共{len(messages)}条短信",
        data={"count": len(messages), "messages": messages},
    )


@app.get("/api/sms/read/{index}", response_model=ApiResponse, tags=["SMS Receive"])
async def api_read_sms(index: int):
    """## 读取指定序号的单条短信（含完整解码内容）"""
    with serial_lock:
        msg = do_read_sms(index)

    if msg is None:
        raise HTTPException(404, f"第{index}序号没有短信")

    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        message="读取成功",
        data=msg,
    )


@app.delete("/api/sms/delete/{index}", response_model=ApiResponse, tags=["SMS Receive"])
async def api_delete_sms(index: int):
    """## 删除指定序号的短信"""
    with serial_lock:
        ok = do_delete_sms(index)

    if ok:
        return ApiResponse(status=ResponseStatus.SUCCESS, message=f"已删除第{index}条短信", data=None)
    else:
        raise HTTPException(500, detail=f"删除第{index}条短信失败")


@app.delete("/api/sms/delete/all", response_model=ApiResponse, tags=["SMS Receive"])
async def api_delete_all_sms():
    """## 清空所有已读短信"""
    with serial_lock:
        result = do_delete_all_read()

    if result['ok']:
        return ApiResponse(status=ResponseStatus.SUCCESS, message="已清空所有已读短信", data=None)
    else:
        raise HTTPException(500, detail=f"清空失败: {result.get('response')}")


@app.get("/api/status", response_model=ApiResponse, tags=["System"])
async def api_status():
    """## 查看模组和SIM卡完整状态（信号、运营商、网络注册、短信数量等）"""
    with serial_lock:
        status = do_get_status()

    return ApiResponse(
        status=ResponseStatus.SUCCESS if status.get('module_connected') else ResponseStatus.FAILED,
        message="模组状态正常" if status.get('module_connected') else "模组无响应",
        data=status,
    )


# ====== 启动入口 ======

if __name__ == "__main__":
    import uvicorn

    print("=" * 58)
    print("   SMS Cat API v2.0  |  M100M-B2 (Y410E)")
    print("=" * 58)
    print(f"   地址: http://{SERVER_HOST}:{SERVER_PORT}")
    print(f"   文档: http://{SERVER_HOST}:{SERVER_PORT}/docs")
    print(f"   串口: {COM_PORT} @ {BAUD_RATE}")
    print(f"   发送方案: Text + IRA + UCS-2 BigEndian")
    print("=" * 58)

    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
