"""
最终PDU方案：最简正确格式，只发1条中文短信
参考：3GPP TS 23.040 + 合宙官方文档
"""
import serial, time, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

COM_PORT="COM3"; BAUD_RATE=115200; PHONE="17826879931"
TEXT="你好工作顺利"
# 正确的SMSC（从AT+CSCA?读取的值）
SMSC="+8613800571500"


def swap(num):
    """半字节交换"""
    r=""
    for i in range(0,len(num),2): r+=num[i+1]+num[i]
    return r


def make_pdu(dest, msg):
    """
    构建标准PDU（3GPP TS 23.040 SMS-SUBMIT）
    
    TPDU字段布局（不含SMSC长度前缀字节）:
      PDU-Type(1) MR(1) DA(var) PID(1) DCS(1) VP(1/0) UDL(1) UD(var)
    """
    # === 1. SMSC地址部分 ===
    s=SMSC.strip()
    if s.startswith('+'): s=s[1:]
    if len(s)%2: s+='F'
    s_swapped=swap(s)
    smsc_bytes=(len(s_swapped)//2)+1  # 类型字节+号码字节
    smsc_part=f"{smsc_bytes:02X}91{s_swapped}"
    
    # === 2. TPDU部分 ===
    pdu_type="11"     # SMS-SUBMIT, VPF=00(relative), RD=0, VPF存在, SRR=0
    mr="00"           # 消息引用
    
    # 目标地址(TP-DA)
    d=dest.strip()
    if d.startswith('+'): d=d[1:]
    if d.startswith('86') and len(d)==13: d=d[2:]
    da_len=len(d)       # 号码数字位数(BCD半八位组数)
    if da_len%2: d+='F'
    da=f"{da_len:02X}91{swap(d)}"
    
    pid="00"           # 协议标识
    
    # 数据编码方案
    if any(ord(c)>127 for c in msg):
        dcs="08"        # UCS2
        ud=msg.encode("utf-16-be")
    else:
        dcs="00"        # GSM 7-bit
        ud=msg.encode("ascii")
    
    # 有效期（VPF在pdu_type中设为10=relative）
    vp="AA"            # 4天有效期
    
    # 用户数据长度（8-bit模式下=字节数）
    udl=f"{len(ud):02X}"
    ud_hex=ud.hex().upper()
    
    # 完整PDU = SMSC + TPDU
    pdu=smsc_part+pdu_type+mr+da+pid+dcs+vp+udl+ud_hex
    
    # AT+CMGS参数 = TPDU部分的八位组数（不含SMSC长度字节本身）
    tpdu_len=len(pdu)//2 - smsc_bytes
    
    return pdu, tpdu_len


def cmd(ser,c,w=1.5):
    print(f">>> {c}")
    ser.write((c+'\r\n').encode('ascii'))
    time.sleep(w)
    r=b''; d=time.time()+max(w,5)
    while time.time()<d:
        if ser.in_waiting>0: r+=ser.read(ser.in_waiting)
        time.sleep(0.05)
    s=r.decode('ascii',errors='replace').strip()
    print(f"<<< {s}\n"); return s


def main():
    print("="*58); print("  FINAL PDU TEST - Single Chinese SMS")
    print("="*58); print(f"\nTo: {PHONE} | Text: [{TEXT}] | SMSC: {SMSC}")
    
    pdu, cmgs_len = make_pdu(PHONE, TEXT)
    print(f"PDU total={len(pdu)//2} bytes, CMGS param={cmgs_len}")
    print(f"PDU: {pdu}")
    
    # 验证UD内容
    ud_hex=pdu.split("0008AA")[1] if "0008AA" in pdu else ""
    if ud_hex:
        try:
            decoded=bytes.fromhex(ud_hex).decode('utf-16-be')
            print(f"UD decodes back to: [{decoded}]")
        except: pass
    
    ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=10)
    try:
        cmd(ser,"AT")
        r=cmd(ser,"AT+CPIN?")
        if "READY" not in r: print("[ERROR] SIM!"); return
        
        # 清空输入缓冲区
        while ser.in_waiting>0: ser.read(ser.in_waiting)
        
        # 标准PDU发送流程
        print("--- Standard PDU Send Sequence ---")
        cmd(ser,"AT+CMGF=0",1)       # PDU模式
        cmd(ser,'AT+CSCS="UCS2"',1)   # 字符集
        cmd(ser,"AT+CSMP=17,167,0,8",1)# 短信参数
        
        # 先查询当前SMSC确认
        cmd(ser,'AT+CSCS="GSM"',0.5)
        r_smsc=cmd(ser,"AT+CSCA?")
        print(f"[INFO] Current SMSC from module: {r_smsc}")
        
        # 切回UCS2准备发送
        cmd(ser,'AT+CSCS="UCS2"',1)
        
        # 发送
        print("\n--- SEND ---")
        sc=f"AT+CMGS={cmgs_len}"
        print(f">>> {sc}")
        ser.write((sc+"\r\n").encode('ascii'))
        
        # 等待>提示符（给足够时间）
        time.sleep(2)
        p=b''; got=False
        for i in range(50):
            if ser.in_waiting>0:
                chunk=ser.read(ser.in_waiting); p+=chunk
                if b">" in chunk:
                    got=True; print(f"\n<<< Got '>' after {i*100}ms"); break
            time.sleep(0.1)
        ps=p.decode('ascii',errors='replace').strip()
        print(f"<<< Full prompt: [{ps}]")
        
        if not got:
            print("[WARN] No '>' after 5s! Dumping buffer:")
            # 再读一次看看有没有延迟到达的数据
            time.sleep(3)
            extra=b''
            while ser.in_waiting>0: extra+=ser.read(ser.in_waiting)
            if extra: print(f"  Late data: {extra.hex()}")
            else: print("  (nothing)")
        
        # 发送PDU数据
        print(f">>> Writing PDU ({len(pdu)} hex chars)...")
        ser.write(pdu.encode('ascii'))
        time.sleep(0.2)
        
        # Ctrl+Z结束
        print(">>> Sending Ctrl+Z (0x1A)")
        ser.write(b'\x1a')
        
        # 等待结果（足够长）
        print(">>> Waiting for final response (15s max)...")
        time.sleep(12)
        
        result=b''
        while ser.in_waiting>0:
            result+=ser.read(ser.in_waiting); time.sleep(0.1)
        rs=result.decode('ascii',errors='replace').strip()
        print(f"\n<<< FULL RESPONSE:\n{rs}\n")
        print("-"*58)
        
        if "+CMGS:" in rs and "OK" in rs:
            ref=rs.split("+CMGS:")[1].split()[0] if "+CMGS:" in rs else "?"
            print(f"*** SUCCESS! Ref={ref} ***")
            print(f"*** PLEASE CHECK YOUR PHONE NOW! ***")
            print(f"*** Look for message containing: {TEXT} ***")
        elif "+CMS ERROR" in rs:
            print(f"*** CMS ERROR: {rs} ***")
        elif "+CME ERROR" in rs:
            print(f"*** CME ERROR: {rs} ***")
        elif rs=="" or rs=="OK":
            print(f"*** EMPTY/OK-only response - message may be pending ***")
        else:
            print(f"*** UNEXPECTED: {rs} ***")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback; traceback.print_exc()
    finally:
        ser.close(); print("\nSerial closed.")


if __name__=="__main__":
    main()
