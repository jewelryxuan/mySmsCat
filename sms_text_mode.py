"""
M100M-B2/Y410E 短信发送 - Text模式 (CMGF=1)
Text模式只支持纯英文，但兼容性最好
"""
import serial
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

COM_PORT = "COM3"
BAUD_RATE = 115200
PHONE_NUMBER = "17826879931"
SMS_TEXT = "Hello from Y410E 4G Module"


def cmd(ser: serial.Serial, c: str, w: float = 1.5) -> str:
    print(f">>> {c}")
    ser.write((c + "\r\n").encode("ascii"))
    time.sleep(w)
    r = b""
    deadline = time.time() + max(w, 3)
    while time.time() < deadline:
        if ser.in_waiting > 0:
            r += ser.read(ser.in_waiting)
        time.sleep(0.05)
    s = r.decode("ascii", errors="replace").strip()
    print(f"<<< {s}\n")
    return s


def main():
    print("=" * 55)
    print("  SMS Send - TEXT MODE (CMGF=1)")
    print("=" * 55)
    print(f"\n[INFO] To:      {PHONE_NUMBER}")
    print(f"[INFO] Content: [{SMS_TEXT}]")

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=8)
        print(f"\n[OK] Serial opened\n")
    except Exception as e:
        print(f"[ERROR] {e}"); return

    try:
        # Step 1: AT
        cmd(ser, "AT")

        # Step 2: SIM卡
        r = cmd(ser, "AT+CPIN?")
        if "READY" not in r:
            print("[ERROR] SIM not ready!"); return

        # Step 3: 设置为TEXT模式！
        print("--- Step: Set TEXT Mode (CMGF=1) ---")
        r = cmd(ser, "AT+CMGF=1")
        if "OK" not in r:
            print("[ERROR] Cannot set text mode!"); return

        # Step 4: 字符集设为GSM/IRA
        print("--- Set charset to GSM ---")
        cmd(ser, 'AT+CSCS="GSM"')

        # Step 5: 检查当前模式确认
        cmd(ser, "AT+CMGF?")
        cmd(ser, "AT+CSCS?")

        # Step 6: 发送短信 - Text模式最简单
        print("=" * 55)
        print("  SENDING SMS (TEXT MODE)")
        print("=" * 55)

        send_cmd = f'AT+CMGS="{PHONE_NUMBER}"'
        print(f">>> {send_cmd}")
        ser.write((send_cmd + "\r\n").encode("ascii"))
        time.sleep(1)

        # 等待 > 提示符
        prompt = b""; got = False
        for _ in range(30):
            if ser.in_waiting > 0:
                chunk = ser.read(ser.in_waiting); prompt += chunk
                if b">" in chunk or b"> " in chunk:
                    got = True; break
            time.sleep(0.1)
        ps = prompt.decode("ascii", errors="replace").strip()
        print(f"<<< Prompt: [{ps}]")
        if not got:
            print("[WARN] No > prompt!")

        # 发送内容 + Ctrl+Z
        print(f">>> Sending text content...")
        # Text模式下直接发ASCII文本，不需要PDU编码
        ser.write(SMS_TEXT.encode("ascii"))
        time.sleep(0.15)
        ser.write(b"\x1A")  # Ctrl+Z 结束
        print(">>> Sent Ctrl+Z (0x1A)")

        # 等待结果
        print(">>> Waiting for response...")
        time.sleep(8)

        res = b""
        while ser.in_waiting > 0:
            res += ser.read(ser.in_waiting); time.sleep(0.1)
        rs = res.decode("ascii", errors="replace").strip()
        print(f"<<< Result:\n{rs}")

        if "+CMGS:" in rs and "OK" in rs:
            print("\n" + "=" * 55)
            print("[SUCCESS] SMS SENT! Check your phone!")
            print("=" * 55)
        elif "+CMS ERROR" in rs:
            print(f"\n[FAIL] CMS ERROR!")
        elif "+CME ERROR" in rs:
            print(f"\n[FAIL] CME ERROR!")
        else:
            print(f"\n[?] Unexpected: {rs}")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close()
        print("\nSerial closed.")


if __name__ == "__main__":
    main()
