"""
M100M-B2 短信 - Text模式 + IRA字符集 (纯ASCII)
尝试不同字符集解决Text模式乱码问题
"""
import serial, time, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

COM_PORT = "COM3"; BAUD_RATE = 115200
PHONE_NUMBER = "17826879931"
SMS_TEXT = "Hello from Y410E 4G Module"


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


def send_text_sms(ser, label, charset_cmd, encode_func=None):
    """用指定字符集发送短信"""
    print(f"\n{'='*55}")
    print(f"  Test: {label}")
    print(f"{'='*55}")
    
    cmd(ser,"AT+CMGF=1",0.5)
    cmd(ser,charset_cmd,0.5)
    cmd(ser,"AT+CMGF?",0.5)
    cmd(ser,"AT+CSCS?",0.5)

    sc = f'AT+CMGS="{PHONE_NUMBER}"'
    print(f">>> {sc}")
    ser.write((sc+"\r\n").encode('ascii'))
    time.sleep(1)

    p=b''; got=False
    for _ in range(30):
        if ser.in_waiting>0:
            ch=ser.read(ser.in_waiting); p+=ch
            if b">" in ch: got=True; break
        time.sleep(0.1)
    ps=p.decode('ascii',errors='replace').strip()
    print(f"<<< Prompt: [{'YES' if got else 'NO'}] {ps}")

    # 根据编码函数处理内容
    if encode_func:
        payload = encode_func(SMS_TEXT)
        print(f"   Encoded ({len(payload)} bytes): {payload.hex()[:60]}...")
    else:
        payload = SMS_TEXT.encode('ascii')
        print(f"   Plain ASCII: {SMS_TEXT}")

    ser.write(payload); time.sleep(0.15)
    ser.write(b"\x1A"); print(">>> Ctrl+Z sent")
    time.sleep(8)

    res=b''
    while ser.in_waiting>0: res+=ser.read(ser.in_waiting); time.sleep(0.1)
    rs=res.decode('ascii',errors='replace').strip()
    print(f"<<< {rs}")

    ok = "+CMGS:" in rs and "OK" in rs
    print(f"[{'PASS' if ok else 'FAIL'}]")
    return ok


def main():
    print("="*55); print("  SMS Text Mode - Charset Comparison Test")
    print("="*55); print(f"\nTarget: {PHONE_NUMBER} | Content: [{SMS_TEXT}]")

    ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=8)
    try:
        cmd(ser,"AT"); r=cmd(ser,"AT+CPIN?")
        if "READY" not in r: print("[ERROR] SIM!"); return

        # 测试1: IRA 字符集 + 纯ASCII
        send_text_sms(ser, "IRA + ASCII", 'AT+CSCS="IRA"', None)

        # 测试2: UCS2 字符集 + UCS2编码内容
        def ucs2_enc(t): return t.encode("utf-16-be")
        send_text_sms(ser, "UCS2 + UTF16-BE", 'AT+CSCS="UCS2"', ucs2_enc)

        # 测试3: UTF-8 字符集 + UTF-8编码
        def utf8_enc(t): return t.encode("utf-8")
        send_text_sms(ser, "UTF8 + UTF-8", 'AT+CSCS="UTF-8"', utf8_enc)

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close(); print("\nDone.")


if __name__=="__main__":
    main()
