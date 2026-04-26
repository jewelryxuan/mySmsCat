"""
最终方案：Text模式(CMGF=1) + CSMP设置DCS=08(UCS2) + IRA发送UCS2字节
原理：Text模式的AT+CSMP第4个参数可以强制指定DCS编码方案
这样手机收到后会按UCS-2解码中文内容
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


def main():
    print("="*55); print("  Text Mode + CSMP(DCS=08) + UCS2 payload")
    print("="*55); print(f"\nContent: [{SMS_TEXT}]")

    ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=8)
    try:
        cmd(ser,"AT"); r=cmd(ser,"AT+CPIN?")
        if "READY" not in r: print("[ERROR] SIM!"); return

        # 关键：Text模式 + 设置CSMP的DCS字段为08(UCS2)
        print("--- Step 1: TEXT MODE ---")
        cmd(ser,"AT+CMGF=1")
        
        # 关键步骤！CSMP的第4个参数=DCS
        # 17=VP格式(relative), 167=有效期(24h), 0=PID, 08=UCS2编码
        print("--- Step 2: Set CSMP DCS=08 (UCS-2) ---")
        cmd(ser,"AT+CSMP=17,167,0,8")
        
        # IRA字符集（用于传输原始字节）
        print("--- Step 3: IRA Charset ---")
        cmd(ser,'AT=CSCS="IRA"')
        
        # 验证配置
        cmd(ser,"AT+CSMP?")
        cmd(ser,"AT+CMGF?")
        
        # 发送短信
        print("="*55); print("  SENDING CHINESE SMS"); print("="*55)
        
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

        # 内容用UTF-16-BE(UCS2)编码
        payload = SMS_TEXT.encode("utf-16-be")
        print(f">>> Content: {SMS_TEXT}")
        print(f">>> UCS2 hex: {payload.hex().upper()}")
        print(f">>> Sending {len(payload)} bytes...")
        
        ser.write(payload); time.sleep(0.15)
        ser.write(b"\x1A"); print(">>> Ctrl+Z sent")
        
        print(">>> Waiting response...")
        time.sleep(10)
        
        res=b''
        while ser.in_waiting>0: res+=ser.read(ser.in_waiting); time.sleep(0.1)
        rs=res.decode('ascii',errors='replace').strip()
        print(f"<<< Result:\n{rs}")
        
        if "+CMGS:" in rs and "OK" in rs:
            print("\n"+"="*55)
            print("[SUCCESS] SENT! Please check your phone NOW!")
            print("="*55)
            print(f"   If still garbled, the issue is Y410E firmware ignoring")
            print(f"   CSMP DCS in Text mode. Will need pure PDU fix.")
        else:
            print(f"\n[FAIL] {rs}")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close(); print("\nDone.")


if __name__=="__main__":
    main()
