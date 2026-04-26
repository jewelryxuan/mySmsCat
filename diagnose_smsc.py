"""
SMSC及短信配置诊断脚本
检查：SMSC、CSMP、CSCS、CMGF、CNMI、CREG、COPS、CSQ
"""
import serial
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

COM_PORT = "COM3"
BAUD_RATE = 115200


def send_cmd(ser: serial.Serial, cmd: str, wait: float = 1.0) -> str:
    print(f">>> {cmd}")
    ser.write((cmd + "\r\n").encode("utf-8"))
    time.sleep(wait)
    response = b""
    while ser.in_waiting > 0:
        response += ser.read(ser.in_waiting)
        time.sleep(0.1)
    resp_str = response.decode("utf-8", errors="replace").strip()
    print(f"<<< {resp_str}")
    print()
    return resp_str


def main():
    print("=" * 55)
    print("  SMSC & SMS Configuration Diagnostic")
    print("=" * 55)

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=3)
        print(f"\n[OK] Serial {COM_PORT} opened\n")
    except Exception as e:
        print(f"\n[ERROR] Cannot open port: {e}\n")
        return

    try:
        # AT测试
        send_cmd(ser, "AT")

        # 1. 查询 SMSC（短信中心号）
        print("--- 1. Query SMSC (AT+CSCA?) ---")
        send_cmd(ser, "AT+CSCA?")

        # 2. 查询 CSMP（短信参数）
        print("--- 2. Query CSMP (AT+CSMP?) ---")
        send_cmd(ser, "AT+CSMP?")

        # 3. 查询 CSCS（字符集）
        print("--- 3. Query CSCS (AT+CSCS?) ---")
        send_cmd(ser, "AT+CSCS?")

        # 4. 查询 CMGF（PDU/Text模式）
        print("--- 4. Query CMGF (AT+CMGF?) ---")
        send_cmd(ser, "AT+CMGF?")

        # 5. 查询 CNMI（短信通知模式）
        print("--- 5. Query CNMI (AT+CNMI?) ---")
        send_cmd(ser, "AT+CNMI?")

        # 6. 查询 CREG（网络注册状态）
        print("--- 6. Query CREG (AT+CREG?) ---")
        send_cmd(ser, "AT+CREG?")

        # 7. 查询运营商
        print("--- 7. Query Operator (AT+COPS?) ---")
        send_cmd(ser, "AT+COPS?")

        # 8. 信号强度
        print("--- 8. Signal Quality (AT+CSQ) ---")
        send_cmd(ser, "AT+CSQ")

        # 9. 查询 SIM 卡号（本机号码）
        print("--- 9. Query Own Number (AT+CNUM) ---")
        send_cmd(ser, "AT+CNUM")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close()
        print("\nSerial port closed")


if __name__ == "__main__":
    main()
