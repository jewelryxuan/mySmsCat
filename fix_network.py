"""
修复网络注册 + 显式设置SMSC + 发送测试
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
        dcs = "08"
        udl_hex = format(len(encoded_content), "02X")
    else:
        encoded_content = content.encode("ascii")
        dcs = "00"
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
    print()
    return resp_str


def main():
    print("=" * 55)
    print("  Fix Network + Set SMSC + Send SMS")
    print("=" * 55)

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=5)
        print(f"\n[OK] Serial {COM_PORT} opened\n")
    except Exception as e:
        print(f"\n[ERROR] Cannot open port: {e}\n")
        return

    try:
        # Step 0: AT
        send_cmd(ser, "AT")

        # Step 1: 开启网络注册状态详细报告
        print("--- Step 1: Enable CREG detail mode ---")
        send_cmd(ser, "AT+CREG=1")
        time.sleep(2)
        r = send_cmd(ser, "AT+CREG?")
        print(f"   [INFO] Registration status: {r}")

        # Step 2: 查询当前运营商
        print("--- Step 2: Check Operator ---")
        r = send_cmd(ser, "AT+COPS?")

        # Step 3: 如果未注册，尝试手动搜网
        if ",0," in r or r.endswith("+COPS: 0"):
            print("[WARN] Not registered, searching for operators...")
            print("--- Step 3a: Manual network search ---")
            send_cmd(ser, "AT+COPS=?", wait=10)  # 手动搜索需要较长时间
            time.sleep(3)
            # 尝试自动注册
            print("--- Step 3b: Auto-register ---")
            send_cmd(ser, "AT+COPS=0", wait=10)
            time.sleep(5)
            # 再次检查
            r = send_cmd(ser, "AT+COPS?")
            r2 = send_cmd(ser, "AT+CREG?")
            print(f"[INFO] After re-register: COPS={r}, CREG={r2}")

        # Step 4: 显式设置 SMSC 短信中心号
        print("--- Step 4: Set SMSC explicitly ---")
        # 中国移动通用短信中心号（根据SIM卡归属地调整）
        # 当前检测到的是 +8613805751500（浙江绍兴移动）
        smsc = "+8613805751500"
        r = send_cmd(ser, f'AT+CSCA="{smsc}",145')
        if "OK" not in r:
            print("[WARN] SMSC set failed, trying GSM charset...")
            # 尝试GSM字符集设置SMSC
            send_cmd(ser, 'AT+CSCS="GSM"')
            r = send_cmd(ser, f'AT+CSCA="{smsc}",145')
            # 切回UCS2
            send_cmd(ser, 'AT+CSCS="UCS2"')

        # 验证SMSC
        print("--- Verify SMSC ---")
        send_cmd(ser, "AT+CSCA?")

        # Step 5: 设置CSMP参数
        print("--- Step 5: Set CSMP parameters ---")
        send_cmd(ser, "AT+CSMP=17,167,0,255")

        # Step 6: 设置PDU模式
        print("--- Step 6: Set PDU Mode ---")
        send_cmd(ser, "AT+CMGF=0")
        send_cmd(ser, 'AT+CSCS="UCS2"')

        # Step 7: 构建并发送PDU短信
        print("--- Step 7: Send SMS ---")
        pdu = build_pdu(PHONE_NUMBER, SMS_TEXT)
        pdu_len_bytes = len(pdu) // 2
        print(f"[INFO] Text: {SMS_TEXT}")
        print(f"[INFO] To: {PHONE_NUMBER}")
        print(f"[INFO] PDU ({pdu_len_bytes} bytes): {pdu}")

        cmd = f"AT+CMGS={pdu_len_bytes}"
        ser.write((cmd + "\r\n").encode("utf-8"))
        time.sleep(1)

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
            print("[WARN] No > prompt!")

        print(f">>> Sending PDU data...")
        ser.write(pdu.encode("ascii"))
        time.sleep(0.15)
        ser.write(b"\x1A")  # Ctrl+Z
        time.sleep(6)

        result = b""
        while ser.in_waiting > 0:
            result += ser.read(ser.in_waiting)
            time.sleep(0.1)
        result_str = result.decode("utf-8", errors="replace").strip()
        print(f"<<< Result: {result_str}")

        if "+CMGS:" in result_str or "OK" in result_str:
            print("\n[SUCCESS] SMS SENT!")
            print(f"   Phone: {PHONE_NUMBER}")
            print(f"   Text:  {SMS_TEXT}")
        else:
            print(f"\n[WARN] Result: {result_str}")

    except Exception as e:
        print(f"\n[ERROR] Exception: {e}")
    finally:
        ser.close()
        print("\nSerial port closed")


if __name__ == "__main__":
    main()
