"""
全面排查：英文短信 + 中文短信 + 深度诊断
目的：确认是编码问题还是SIM卡/网络问题
"""
import serial
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

COM_PORT = "COM3"
BAUD_RATE = 115200
PHONE_NUMBER = "17826879931"
SMSC_NUMBER = "+8613805751500"


def swap_semi_octet(num_str: str) -> str:
    result = ""
    for i in range(0, len(num_str), 2):
        result += num_str[i + 1] + num_str[i]
    return result


def contains_non_ascii(text: str) -> bool:
    return any(ord(char) > 127 for char in text)


def build_pdu_with_smsc(phone: str, content: str, smsc: str) -> tuple:
    """构造包含SMSC的完整PDU（合宙官方格式）"""
    # SMSC部分
    num = smsc.strip()
    if num.startswith("+"): num = num[1:]
    if len(num) % 2 != 0: num += "F"
    smsc_swapped = swap_semi_octet(num)
    smsc_part = f"{len(smsc_swapped)//2 + 1:02X}91{smsc_swapped}"

    # 固定头部
    pdu_type = "11"
    mr = "00"

    # 目标号码
    pnum = phone.strip()
    if pnum.startswith("+"): pnum = pnum[1:]
    if pnum.startswith("86") and len(pnum) == 13: pnum = pnum[2:]
    plen = len(pnum)
    if plen % 2 != 0: pnum += "F"
    da_part = f"{plen:02X}91{swap_semi_octet(pnum)}"

    pid = "00"

    # DCS & 内容编码
    if contains_non_ascii(content):
        dcs = "08"       # UCS-2
        encoded = content.encode("utf-16-be")
        udl = f"{len(encoded):02X}"
    else:
        dcs = "00"       # GSM 7-bit
        encoded = content.encode("ascii")
        udl_hex = len(content) * 7 // 8  # 7-bit packed length
        if len(content) * 7 % 8 != 0:
            udl_hex += 1
        udl = f"{udl_hex:02X}"

    vp = "00"
    ud_hex = encoded.hex().upper()

    pdu = f"{smsc_part}{pdu_type}{mr}{da_part}{pid}{dcs}{vp}{udl}{ud_hex}"
    cmgs_len = len(pdu) // 2
    return pdu, cmgs_len


def cmd(ser: serial.Serial, c: str, w: float = 1.5) -> str:
    print(f">>> {c}")
    ser.write((c + "\r\n").encode("utf-8"))
    time.sleep(w)
    r = b""
    deadline = time.time() + max(w, 3)
    while time.time() < deadline:
        if ser.in_waiting > 0:
            r += ser.read(ser.in_waiting)
        time.sleep(0.05)
    s = r.decode("utf-8", errors="replace").strip()
    print(f"<<< {s}\n")
    return s


def send_sms(ser: serial.Serial, label: str, text: str) -> bool:
    """发送一条短信，返回是否成功"""
    print(f"\n{'='*55}")
    print(f"  Sending [{label}]")
    print(f"{'='*55}")

    pdu, clen = build_pdu_with_smsc(PHONE_NUMBER, text, SMSC_NUMBER)
    print(f"[INFO] Text:   [{text}]")
    print(f"[INFO] PDU ({clen} bytes): {pdu}")

    # 设置模式
    cmd(ser, "AT+CMGF=0", 0.5)
    cmd(ser, 'AT+CSCS="UCS2"', 0.5)
    cmd(ser, "AT+CSMP=17,167,0,8", 0.5)

    # 发送
    ser.write(f"AT+CMGS={clen}\r\n".encode())
    time.sleep(1)

    prompt = b""; got = False
    for _ in range(30):
        if ser.in_waiting > 0:
            chunk = ser.read(ser.in_waiting); prompt += chunk
            if b">" in chunk: got = True; break
        time.sleep(0.1)
    print(f"[PROMPT] {'YES' if got else 'NO'}")

    ser.write(pdu.encode()); time.sleep(0.15)
    ser.write(b"\x1A"); time.sleep(8)

    res = b""
    while ser.in_waiting > 0:
        res += ser.read(ser.in_waiting); time.sleep(0.1)
    rs = res.decode("utf-8", errors="replace").strip()
    print(f"[RESULT] {rs}")
    
    success = ("+CMGS:" in rs or "OK" in rs) and "+CMS ERROR" not in rs and "+CME ERROR" not in rs
    print(f"[STATUS] {'SUCCESS' if success else 'FAIL'}\n")
    return success


def main():
    print("=" * 60)
    print("  Full Diagnostic & SMS Test Suite")
    print("=" * 60)

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=8)
        print(f"\n[OK] Serial opened\n")
    except Exception as e:
        print(f"[ERROR] {e}"); return

    try:
        # ===== 第一阶段：深度诊断 =====
        print("\n" + "=" * 60)
        print("  PHASE 1: Deep Diagnostic")
        print("=" * 60 + "\n")

        cmd(ser, "AT")

        # 开启详细错误码
        cmd(ser, "AT+CMEE=2")

        # SIM详情
        print("--- SIM Info ---")
        r_imsi = cmd(ser, "AT+CIMI")
        imsi = ""
        for line in r_imsi.split("\n"):
            t = line.strip()
            if len(t) == 15 and t.isdigit():
                imsi = t; break
        if imsi:
            mcc_mnc = imsi[:5]
            ops_map = {
                "46000": "China Mobile GSM", "46001": "China Unicom GSM",
                "46002": "China Mobile TD", "46003": "China Telecom CDMA",
                "46004": "CM Satellite?", "46005": "CT",
                "46006": "CU", "46007": "CM", "46008": "CM",
                "46009": "CU", "46011": "CT",
            }
            print(f"   IMSI:     {imsi}")
            print(f"   MCC+MNC:  {mcc_mnc} → {ops_map.get(mcc_mnc, 'Unknown')}")
            # 判断是否可能是物联卡
            mnc = imsi[3:5]
            print(f"   MNC:      {mnc}", end="")
            if imsi[5] == '9' or imsi[:6] == "46009":
                print(" ← 注意：MNC=09 可能是虚拟运营商/物联网卡！短信功能可能受限")
            elif mnc == "00":
                print(" (中国移动)")
            else:
                print()

        cmd(ser, "AT+CPIN?")
        
        # 网络状态
        print("\n--- Network Status ---")
        cmd(ser, "AT+CSQ")
        cmd(ser, "AT+CREG=2", 1)
        cmd(ser, "AT+CREG?", 3)
        cmd(ser, "AT+CGREG=2", 1)
        cmd(ser, "AT+CGREG?", 2)
        cmd(ser, "AT+COPS?", 2)

        # 短信相关配置
        print("\n--- SMS Configuration ---")
        cmd(ser, "AT+CSCS=\"GSM\"", 0.5)
        r_smsc = cmd(ser, "AT+CSCA?")
        # 解析SMSC（UCS2格式需要解码）
        print(f"   [RAW SMSC response]: {r_smsc}")
        cmd(ser, "AT+CSCS=\"UCS2\"", 0.5)
        cmd(ser, "AT+CMGF?")
        cmd(ser, "AT+CSMP?")

        # 存储容量检查
        print("\n--- SMS Memory ---")
        cmd(ser, "AT+CPMS?")   # 存储位置和容量
        cmd(ser, "AT+CMGD=1,4")  # 清空已读消息（防满）

        # 尝试读取收到的短信（看有没有回复或错误通知）
        print("\n--- Read Incoming Messages ---")
        cmd(ser, "AT+CMGL=ALL", 2)
        cmd(ser, "AT+CMGL=REC UNREAD", 2)

        # ===== 第二阶段：先发英文测试 =====
        print("\n" + "=" * 60)
        print("  PHASE 2: English SMS Test (排除编码问题)")
        print("=" * 60)
        eng_ok = send_sms(ser, "ENGLISH_TEST", "Hello from 4G module!")

        # ===== 第三阶段：中文测试 =====
        print("\n" + "=" * 60)
        print("  PHASE 3: Chinese SMS Test")
        print("=" * 60)
        chn_ok = send_sms(ser, "CHINESE_TEST", "你好祝你工作顺利")

        # ===== 结果汇总 =====
        print("\n" + "=" * 60)
        print("  SUMMARY")
        print("=" * 60)
        print(f"  English SMS: {'PASS ✓' if eng_ok else 'FAIL ✗'}")
        print(f"  Chinese SMS: {'PASS ✓' if chn_ok else 'FAIL ✗'}")
        
        if not eng_ok:
            print("\n  ⚠️ 英文短信也失败 → 问题在SIM/网络/SMSC，不是编码")
            print("     建议:")
            print("     1. 确认SIM是普通手机卡（不是物联卡/虚商卡）")
            print("     2. 在手机上验证该SIM能正常收发短信")
            print("     3. 联系运营商确认短信服务状态")
            print("     4. 尝试更换一张普通手机SIM卡")
        elif eng_ok and not chn_ok:
            print("\n  ⚠️ 英文成功但中文失败 → 编码/PDU构造问题")
        else:
            print("\n  ✓ 两条都成功! 请检查手机是否收到")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        ser.close()
        print("\nSerial closed.")


if __name__ == "__main__":
    main()
