"""
UCS-2 字符集显式设置 + PDU模式 发送中文短信测试
"""
import serial
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

COM_PORT = "COM3"
BAUD_RATE = 115200
PHONE_NUMBER = "17826879931"
SMS_TEXT = "你好！祝你今天工作顺利！"


def contains_non_ascii(text: str) -> bool:
    return any(ord(char) > 127 for char in text)


def build_pdu(phone_number: str, content: str) -> str:
    """构建PDU格式短信（UCS-2编码支持中文）"""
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
        encoded_content = content.encode("utf-16-be")
        dcs = "08"   # UCS-2
        udl_hex = format(len(encoded_content), "02X")
    else:
        encoded_content = content.encode("ascii")
        dcs = "00"   # GSM 7-bit
        udl_hex = format(len(content), "02X")

    hex_content = encoded_content.hex().upper()

    pdu = (
        f"00"
        f"11"
        f"00"
        f"{number_len:02X}"
        f"91"
        f"{swapped_num}"
        f"00"
        f"{dcs}"
        f"AA"
        f"{udl_hex}"
        f"{hex_content}"
    )
    return pdu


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
    return resp_str


def main():
    print("=" * 50)
    print("  UCS-2 + PDU Mode SMS Test")
    print("=" * 50)

    need_ucs2 = contains_non_ascii(SMS_TEXT)
    print(f"\n[INFO] Text: [{SMS_TEXT}]")
    print(f"[INFO] Has Chinese: {'Yes' if need_ucs2 else 'No'}")

    pdu = build_pdu(PHONE_NUMBER, SMS_TEXT)
    pdu_len_bytes = len(pdu) // 2
    print(f"[INFO] PDU ({pdu_len_bytes} bytes): {pdu}")

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=3)
        print(f"\n[OK] Serial {COM_PORT} opened @ {BAUD_RATE}")
    except Exception as e:
        print(f"\n[ERROR] Cannot open port: {e}")
        return

    try:
        # Step 1: AT
        print("\n--- Step 1: AT test ---")
        resp = send_cmd(ser, "AT")
        if "OK" not in resp:
            print("[ERROR] No response!")
            return

        # Step 2: SIM check
        print("\n--- Step 2: SIM check ---")
        resp = send_cmd(ser, "AT+CPIN?")
        if "READY" not in resp:
            print("[ERROR] SIM not ready")
            return

        # Step 3: 显式设置字符集为 UCS-2
        print("\n--- Step 3: Set CSCS=UCS2 ---")
        resp = send_cmd(ser, 'AT+CSCS="UCS2"')
        if "OK" not in resp:
            print("[WARN] CSCS set failed, continuing...")

        # Step 4: 设置 PDU 模式
        print("\n--- Step 4: Set CMGF=0 (PDU mode) ---")
        resp = send_cmd(ser, "AT+CMGF=0")
        if "OK" not in resp:
            print("[ERROR] Cannot set PDU mode")
            return

        # Step 5: 发送短信
        print(f"\n--- Step 5: Send SMS ---")
        print(f"   To: {PHONE_NUMBER}")
        print(f"   Content: {SMS_TEXT}")

        cmd = f"AT+CMGS={pdu_len_bytes}"
        ser.write((cmd + "\r\n").encode("utf-8"))
        time.sleep(1)

        # 等待 > 提示符
        prompt = b""
        got_prompt = False
        for i in range(30):
            if ser.in_waiting > 0:
                chunk = ser.read(ser.in_waiting)
                prompt += chunk
                if b">" in chunk:
                    got_prompt = True
                    break
            time.sleep(0.1)

        prompt_str = prompt.decode("utf-8", errors="replace").strip()
        print(f"<<< Prompt: [{prompt_str}]")

        if not got_prompt:
            print("[WARN] No > prompt received, trying anyway...")

        # 发送 PDU 数据 + Ctrl+Z
        print(f">>> Sending PDU data...")
        ser.write(pdu.encode("ascii"))
        time.sleep(0.15)
        ser.write(b"\x1A")  # Ctrl+Z
        time.sleep(5)

        # 读结果
        result = b""
        while ser.in_waiting > 0:
            result += ser.read(ser.in_waiting)
            time.sleep(0.1)
        result_str = result.decode("utf-8", errors="replace").strip()
        print(f"<<< Result: {result_str}")

        if "+CMGS:" in result_str or "OK" in result_str:
            print("\n[SUCCESS] SMS SENT SUCCESSFULLY!")
            print(f"   Phone: {PHONE_NUMBER}")
            print(f"   Text:  {SMS_TEXT}")
        else:
            print(f"\n[WARN] Unexpected result: {result_str}")

    except Exception as e:
        print(f"\n[ERROR] Exception: {e}")
    finally:
        ser.close()
        print("\nSerial port closed")


if __name__ == "__main__":
    main()
