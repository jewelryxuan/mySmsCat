"""
深度诊断：网络注册问题排查 + 尝试修复
"""
import serial
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

COM_PORT = "COM3"
BAUD_RATE = 115200


def send_cmd(ser: serial.Serial, cmd: str, wait: float = 2.0) -> str:
    print(f">>> {cmd}")
    ser.write((cmd + "\r\n").encode("utf-8"))
    time.sleep(wait)
    response = b""
    # 等待响应，最多等待wait秒
    deadline = time.time() + wait
    while time.time() < deadline:
        if ser.in_waiting > 0:
            response += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
    resp_str = response.decode("utf-8", errors="replace").strip()
    print(f"<<< {resp_str}")
    print()
    return resp_str


def main():
    print("=" * 60)
    print("  Deep Diagnostic: Network Registration & SMS")
    print("=" * 60)

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=5)
        print(f"\n[OK] Serial {COM_PORT} opened\n")
    except Exception as e:
        print(f"\n[ERROR] Cannot open port: {e}\n")
        return

    try:
        # === 基础检查 ===
        print("=" * 60)
        print("  PHASE 1: Basic Checks")
        print("=" * 60)
        send_cmd(ser, "AT")
        
        # SIM卡状态
        print("--- SIM Card ---")
        send_cmd(ser, "AT+CPIN?")
        
        # IMSI（获取运营商信息）
        print("--- SIM IMSI ---")
        r = send_cmd(ser, "AT+CIMI")
        imsi = ""
        for line in r.split("\n"):
            line = line.strip()
            if len(line) == 15 and line.isdigit():
                imsi = line
                break
        if imsi:
            mcc_mnc = imsi[:5]
            print(f"   [INFO] MCC+MNC: {mcc_mnc}")
            operators = {
                "46000": "China Mobile (GSM)",
                "46001": "China Unicom (GSM)",
                "46002": "China Mobile (TDS)",
                "46003": "China Telecom (CDMA)",
                "46004": "China Mobile (satellite?)",
                "46005": "China Telecom",
                "46006": "China Unicom",
                "46007": "China Mobile",
                "46008": "China Mobile",
                "46009": "China Unicom",
                "46011": "China Telecom",
            }
            op_name = operators.get(mcc_mnc, "Unknown operator")
            print(f"   [INFO] Operator: {op_name}")

        # 信号强度
        print("--- Signal Quality ---")
        send_cmd(ser, "AT+CSQ")

        # === 网络注册详细检查 ===
        print("\n" + "=" * 60)
        print("  PHASE 2: Network Registration")
        print("=" * 60)

        # 开启详细CREG报告
        print("--- Enable detailed CREG ---")
        send_cmd(ser, "AT+CREG=2")  # 最详细的模式
        time.sleep(3)
        r = send_cmd(ser, "AT+CREG?")
        print(f"   [INFO] CREG raw response: {r}")
        
        creg_status = "unknown"
        if "+CREG:" in r:
            parts = r.split("+CREG:")[1].strip().split(",")
            if len(parts) >= 2:
                status_code = parts[1].strip()
                statuses = {
                    "0": "Not registered, not searching",
                    "1": "Registered, home network",
                    "2": "Searching...",
                    "3": "Registration denied",
                    "4": "Unknown",
                    "5": "Registered, roaming",
                }
                creg_status = statuses.get(status_code, f"Code={status_code}")
                print(f"   [STATUS] Network: {creg_status}")

        # 开启详细CGREG（GPRS）
        print("\n--- GPRS Registration (CGREG) ---")
        send_cmd(ser, "AT+CGREG=2")
        time.sleep(2)
        send_cmd(ser, "AT+CGREG?")

        # 运营商选择模式
        print("\n--- Operator Selection Mode ---")
        r = send_cmd(ser, "AT+COPS?")
        ops_mode = "unknown"
        if "+COPS:" in r:
            mode = r.split("+COPS:")[1].strip().split(",")[0]
            modes = {"0": "Auto", "1": "Manual", "2": "Deregister", "4": "Auto+CBS"}
            ops_mode = modes.get(mode, f"Mode={mode}")
            print(f"   [INFO] Selection mode: {ops_mode}")

        # 如果未注册，尝试强制搜网
        if "Not registered" in creg_status or creg_status.startswith("Code=0"):
            print("\n!!! WARNING: Module NOT registered to network !!!")
            print("\n--- Attempting: Force Network Search ---")
            
            # 切换到自动模式并重新搜索
            send_cmd(ser, "AT+COPS=0", wait=15)  # 自动注册，等久一点
            time.sleep(5)
            
            # 再查一次
            r_creg = send_cmd(ser, "AT+CREG?")
            r_cops = send_cmd(ser, "AT+COPS?")
            
            # 如果还是不行，手动列出可用网络
            if ",0," in r_creg or r_creg.endswith("+COPS: 0"):
                print("\n--- Available Networks (manual scan) ---")
                send_cmd(ser, "AT+COPS=?", wait=30)  # 手动搜网需要很久
        
        # === 短信功能测试 ===
        print("\n" + "=" * 60)
        print("  PHASE 3: SMS Function Test")
        print("=" * 60)
        
        # 再次确认网络已注册才发短信
        r_final = send_cmd(ser, "AT+CREG?", wait=1)
        if ",1," in r_final or ",5," in r_final:
            print("[GOOD] Network registered! Proceeding with SMS...")
        else:
            print(f"[WARN] Network may still have issues: {r_final}")
            print("       Will attempt SMS anyway...")

        # 设置短信参数
        print("\n--- Configure SMS ---")
        send_cmd(ser, 'AT+CSCS="GSM"')     # 先切GSM设置SMSC
        time.sleep(0.5)
        send_cmd(ser, 'AT+CSCA="+8613805751500",145')  # 显式设置移动短信中心号
        time.sleep(0.5)
        send_cmd(ser, 'AT+CSCS="UCS2"')    # 切回UCS2
        time.sleep(0.5)
        send_cmd(ser, "AT+CMGF=0")          # PDU模式
        time.sleep(0.5)
        send_cmd(ser, "AT+CSMP=17,167,0,255")
        time.sleep(0.5)
        
        # 验证配置
        send_cmd(ser, "AT+CSCA?")
        send_cmd(ser, "AT+CSMP?")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close()
        print("\nSerial port closed")


if __name__ == "__main__":
    main()
