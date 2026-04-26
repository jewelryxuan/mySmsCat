"""
M100M-B2 短信 - Text模式 + Unicode字符集
CMGF=1 (Text模式) + CSCS=UNICODE (UCS2)
"""
import serial, time, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

COM_PORT = "COM3"
BAUD_RATE = 115200
PHONE_NUMBER = "17826879931"
SMS_TEXT = "Hello from Y410E 4G Module"


def cmd(ser, c, w=1.5):
    print(f">>> {c}")
    ser.write((c+'\r\n').encode('ascii'))
    time.sleep(w)
    r=b''
    d=time.time()+max(w,3)
    while time.time()<d:
        if ser.in_waiting>0: r+=ser.read(ser.in_waiting)
        time.sleep(0.05)
    s=r.decode('ascii',errors='replace').strip()
    print(f"<<< {s}\n")
    return s


def main():
    print("="*55); print("  TEXT MODE + UNICODE CHARSET"); print("="*55)
    print(f"\n[INFO] To:      {PHONE_NUMBER}")
    print(f"[INFO] Content: [{SMS_TEXT}]")

    ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=8)
    try:
        cmd(ser,"AT"); r=cmd(ser,"AT+CPIN?")
        if "READY" not in r: print("[ERROR] SIM not ready!"); return

        # Text模式 + UNICODE字符集
        print("--- Step: CMGF=1 (TEXT MODE) ---"); cmd(ser,"AT+CMGF=1")
        print("--- Step: CSCS=\"UNICODE\" ---"); cmd(ser,'AT+CSCS="UNICODE"')
        
        # 确认配置
        cmd(ser,"AT+CMGF?"); cmd(ser,"AT+CSCS?")

        # 发送短信 - Text模式下内容需要UCS2编码
        print("\n"+"="*55); print("  SENDING SMS"); print("="*55)

        send_cmd = f'AT+CMGS="{PHONE_NUMBER}"'
        print(f">>> {send_cmd}")
        ser.write((send_cmd+"\r\n").encode('ascii'))
        time.sleep(1)

        prompt=b''; got=False
        for _ in range(30):
            if ser.in_waiting>0:
                chunk=ser.read(ser.in_waiting); prompt+=chunk
                if b">" in chunk or b"> " in chunk: got=True; break
            time.sleep(0.1)
        ps=prompt.decode('ascii',errors='replace').strip()
        print(f"<<< Prompt: [{ps}]")
        if not got: print("[WARN] No > prompt!")

        # Text模式+UNICODE时，内容需UCS2(Big Endian)编码
        ucs2_content = SMS_TEXT.encode("utf-16-be")
        print(f">>> Sending content as UCS2 ({len(ucs2_content)} bytes): {ucs2_content.hex().upper()}")
        ser.write(ucs2_content)
        time.sleep(0.15)
        ser.write(b"\x1A")  # Ctrl+Z
        print(">>> Sent Ctrl+Z")

        print(">>> Waiting response..."); time.sleep(8)
        res=b''
        while ser.in_waiting>0:
            res+=ser.read(ser.in_waiting); time.sleep(0.1)
        rs=res.decode('ascii',errors='replace').strip()
        print(f"<<< Result:\n{rs}")

        if "+CMGS:" in rs and "OK" in rs:
            print("\n"+"="*55); print("[SUCCESS] SENT! Check phone!"); print("="*55)
        else:
            print(f"\n[FAIL] {rs}")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close(); print("\nSerial closed.")


if __name__=="__main__":
    main()
