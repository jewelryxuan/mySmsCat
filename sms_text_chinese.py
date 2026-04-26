"""
Text模式下发送中文短信的多种尝试方案
"""
import serial, time, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

COM_PORT="COM3"; BAUD_RATE=115200; PHONE_NUMBER="17826879931"
SMS_TEXT = "你好工作顺利"


def cmd(ser, c, w=1.5):
    print(f">>> {c}")
    ser.write((c+'\r\n').encode('ascii'))
    time.sleep(w)
    r=b''; d=time.time()+max(w,3)
    while time.time()<d:
        if ser.in_waiting>0: r+=ser.read(ser.in_waiting)
        time.sleep(0.05)
    s=r.decode('ascii',errors='replace').strip()
    print(f"<<< {s}\n"); return s


def test_send(ser, label, text_bytes, desc=""):
    """通用发送函数，发送原始字节"""
    print(f"\n{'='*55}")
    print(f"  {label}")
    if desc: print(f"  ({desc})")
    print(f"{'='*55}")
    
    cmd(ser,"AT+CMGF=1",0.5); cmd(ser,'AT+CSCS="IRA"',0.5)

    sc=f'AT+CMGS="{PHONE_NUMBER}"'
    print(f">>> {sc}")
    ser.write((sc+"\r\n").encode('ascii')); time.sleep(1)

    p=b''; got=False
    for _ in range(30):
        if ser.in_waiting>0:
            ch=ser.read(ser.in_waiting); p+=ch
            if b">" in ch: got=True; break
        time.sleep(0.1)
    ps=p.decode('ascii',errors='replace').strip()
    print(f"<<< Prompt [{'YES' if got else 'NO'}]: {ps}")

    print(f">>> Sending {len(text_bytes)} bytes: {text_bytes.hex()[:80]}...")
    ser.write(text_bytes); time.sleep(0.15)
    ser.write(b"\x1A"); print(">>> Ctrl+Z sent")
    time.sleep(8)

    res=b''
    while ser.in_waiting>0: res+=ser.read(ser.in_waiting); time.sleep(0.1)
    rs=res.decode('ascii',errors='replace').strip()
    print(f"<<< {rs}")
    ok="+CMGS:" in rs and "OK" in rs
    print(f"[{'PASS' if ok else 'FAIL'}]\n")
    return ok


def main():
    print("="*55); print("  Text Mode - Chinese SMS Experiments")
    print("="*55); print(f"\nContent: [{SMS_TEXT}] | Target: {PHONE_NUMBER}")

    ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=8)
    try:
        cmd(ser,"AT")
        r=cmd(ser,"AT+CPIN?")
        if "READY" not in r: print("[ERROR] SIM!"); return

        # 方案1: 中文GBK编码 → 直接发字节
        gbk_bytes = SMS_TEXT.encode("gbk")
        test_send(ser, "Test 1: GBK encoded bytes", gbk_bytes,
                  f"GBK: {SMS_TEXT} → {gbk_bytes.hex()}")

        # 方案2: 中文GB2312编码
        gb2312_bytes = SMS_TEXT.encode("gb2312")
        test_send(ser, "Test 2: GB2312 encoded bytes", gb2312_bytes,
                  f"GB2312: {gb2312_bytes.hex()}")

        # 方案3: UCS2-BigEndian 原始字节
        ucs2_bytes = SMS_TEXT.encode("utf-16-be")
        test_send(ser, "Test 3: UCS2(BE) raw bytes via IRA", ucs2_bytes,
                  f"UCS2-BE: {ucs2_bytes.hex()}")

        # 方案4: UTF-8 原始字节
        utf8_bytes = SMS_TEXT.encode("utf-8")
        test_send(ser, "Test 4: UTF-8 raw bytes via IRA", utf8_bytes,
                  f"UTF-8: {utf8_bytes.hex()}")

        # 方案5: 先设UCS2再发（给更长时间等>）
        print("--- Test 5: TextMode + UCS2 charset (longer wait) ---")
        cmd(ser,"AT+CMGF=1",0.5); cmd(ser,'AT+CSCS="UCS2"',0.5)
        sc=f'AT+CMGS="{PHONE_NUMBER}"'
        print(f">>> {sc}")
        ser.write((sc+"\r\n").encode('ascii'))
        # 等更久
        time.sleep(3)
        p=b''; got=False
        for _ in range(50):   # 50次 × 0.1s = 5秒
            if ser.in_waiting>0:
                ch=ser.read(ser.in_waiting); p+=ch
                if b">" in ch: got=True; break
            time.sleep(0.1)
        ps=p.decode('ascii',errors='replace').strip()
        print(f"<<< Prompt [{'YES' if got else 'NO'}]: {ps}")
        
        ucs2_payload = SMS_TEXT.encode("utf-16-be")
        print(f">>> Sending UCS2 payload ({len(ucs2_payload)} bytes)")
        if got or True:  # 不管有没有都试发
            ser.write(ucs2_payload); time.sleep(0.15)
            ser.write(b"\x1A"); print(">>> Ctrl+Z sent")
            time.sleep(10)
            res=b''
            while ser.in_waiting>0: res+=ser.read(ser.in_waiting); time.sleep(0.1)
            rs=res.decode('ascii',errors='replace').strip()
            print(f"<<< {rs}")
            print(f"[{'PASS' if '+CMGS:' in rs else 'FAIL'}]")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close(); print("\nDone.")


if __name__=="__main__":
    main()
