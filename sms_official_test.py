"""
M100M-B2/Y410E 中文短信发送 - 参考合宙官方文档
关键修复：
  1. PDU中显式包含SMSC短信中心号（不用00）
  2. 按官方示例格式构造完整PDU
"""
import serial
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ====== 配置 ======
COM_PORT = "COM3"
BAUD_RATE = 115200
PHONE_NUMBER = "17826879931"
SMS_TEXT = "Hello from Y410E 4G Module"
# 短信中心号（中国移动绍兴，必须与AT+CSCA?查询结果一致）
SMSC_NUMBER = "+8613800571500"
# ================


def contains_non_ascii(text: str) -> bool:
    return any(ord(char) > 127 for char in text)


def swap_semi_octet(num_str: str) -> str:
    """半字节交换：13800138000 → 3180108300F0"""
    result = ""
    for i in range(0, len(num_str), 2):
        result += num_str[i + 1] + num_str[i]
    return result


def encode_smsc(smsc: str) -> str:
    """
    编码SMSC到PDU格式
    输入: +8613805751500
    输出: 08916831087005150F0
      08 = SMSC信息长度(后续字节数)
      91 = 国际号码类型
      683108700551500F0 = 半字节交换后的号码+F
    """
    num = smsc.strip()
    if num.startswith("+"):
        num = num[1:]
    # 补F凑偶数位
    if len(num) % 2 != 0:
        num += "F"
    swapped = swap_semi_octet(num)
    length = len(swapped) // 2 + 1  # 号码字节数 + 1(类型字节)
    return f"{length:02X}91{swapped}"


def encode_phone_number(phone: str) -> str:
    """
    编码目标手机号到PDU格式
    输入: 17826879931
    输出: 0B917128869739F100
      0B = 号码长度(11位)
      91 = 国际类型
      7128869739F1 = 半字节交换后的号码+补F
    """
    num = phone.strip()
    if num.startswith("+"):
        num = num[1:]
    if num.startswith("86") and len(num) == 13:
        num = num[2:]

    number_len = len(num)  # 原始数字位数
    if number_len % 2 != 0:
        num += "F"

    swapped = swap_semi_octet(num)
    return f"{number_len:02X}91{swapped}"


def build_pdu_with_smsc(phone: str, content: str, smsc: str) -> tuple:
    """
    构建包含SMSC的完整PDU（参考合宙官方格式）

    返回: (pdu_string, cmgs_length)

    完整PDU结构示例（发送"你好"到13800138000）:
    0891683108100050F011000D916831180081038F000800004604D9675D

    字段分解:
    ┌──────────────────┬────┬────┬────┬───────┬────┬────┬─────┬──────┐
    │ SMSC             │Type│ MR │ DA   │ PID │ DCS│ VP │ UDL │ UD   │
    ├──────────────────┼────┼────┼───────┼────┼────┼─────┼──────┤
    │0891683108100050F0│11  │00  │0D9168..│00  │08  │00   │04    │数据 │
    └──────────────────┴────┴────┴───────┴────┴────┴─────┴──────┘
    """
    # 1. SMSC部分
    smsc_part = encode_smsc(smsc)

    # 2. 固定头部
    pdu_type = "11"   # SMS-SUBMIT, VPF=relative format
    mr = "00"         # Message Reference

    # 3. 目标地址
    da_part = encode_phone_number(phone)

    # 4. 协议标识
    pid = "00"

    # 5. Data Coding Scheme
    if contains_non_ascii(content):
        dcs = "08"     # UCS-2 (中文)
        # 内容用UCS2大端编码
        encoded_ud = content.encode("utf-16-be")
    else:
        dcs = "00"     # GSM 7-bit (纯英文)
        encoded_ud = content.encode("ascii")

    # 6. Validity Period (配合AT+CSMP设置，这里用00)
    vp = "00"

    # 7. User Data Length (UCS2模式下是字符数×2=字节数)
    udl = f"{len(encoded_ud):02X}"

    # 8. User Data (内容hex)
    ud_hex = encoded_ud.hex().upper()

    # 组装完整PDU
    pdu = (
        f"{smsc_part}"
        f"{pdu_type}"
        f"{mr}"
        f"{da_part}"
        f"{pid}"
        f"{dcs}"
        f"{vp}"
        f"{udl}"
        f"{ud_hex}"
    )

    # CMGS长度 = PDU总字节数 - SMSC长度字段本身
    # 即整个PDU的十六进制字符串长度的一半
    cmgs_length = len(pdu) // 2

    return pdu, cmgs_length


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
    print("=" * 60)
    print("  M100M-B2 Chinese SMS (Official Format with SMSC)")
    print("=" * 60)
    print(f"\n[INFO] To:      {PHONE_NUMBER}")
    print(f"[INFO] Content: [{SMS_TEXT}]")
    print(f"[INFO] SMSC:    {SMSC_NUMBER}")

    # 构造PDU
    pdu, cmgs_len = build_pdu_with_smsc(PHONE_NUMBER, SMS_TEXT, SMSC_NUMBER)
    print(f"[INFO] PDU ({cmgs_len} bytes):\n      {pdu}")

    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=5)
        print(f"\n[OK] Serial {COM_PORT} opened @ {BAUD_RATE}\n")
    except Exception as e:
        print(f"\n[ERROR] Cannot open port: {e}\n")
        return

    try:
        # Step 1: AT测试
        print("--- Step 1: AT test ---")
        r = send_cmd(ser, "AT")
        if "OK" not in r:
            print("[ERROR] Module not responding!")
            return

        # Step 2: SIM卡检查
        print("--- Step 2: SIM card ---")
        r = send_cmd(ser, "AT+CPIN?")
        if "READY" not in r:
            print("[ERROR] SIM not ready!")
            return

        # Step 3: PDU模式（必须！）
        print("--- Step 3: Set PDU mode (CMGF=0) ---")
        r = send_cmd(ser, "AT+CMGF=0")
        if "OK" not in r:
            print("[ERROR] Cannot set PDU mode!")
            return

        # Step 4: 设置字符集为UCS2（中文必选）
        print("--- Step 4: Set charset to UCS2 ---")
        r = send_cmd(ser, 'AT+CSCS="UCS2"')
        if "OK" not in r:
            print("[ERROR] Cannot set UCS2!")
            return

        # Step 5: 设置短消息参数（官方推荐值）
        print("--- Step 5: Set CSMP parameters ---")
        r = send_cmd(ser, "AT+CSMP=17,167,0,8")
        if "OK" not in r:
            print("[WARN] CSMP set failed, continuing...")

        # Step 6: 验证SMSC配置
        print("--- Step 6: Verify SMSC ---")
        send_cmd(ser, "AT+CSCA?")
        send_cmd(ser, "AT+CSMP?")

        # Step 7: 发送PDU短信
        print("--- Step 7: Send SMS via PDU ---")
        cmd = f"AT+CMGS={cmgs_len}"
        ser.write((cmd + "\r\n").encode("utf-8"))
        time.sleep(1)

        # 等待 > 提示符
        prompt = b""
        got_prompt = False
        for i in range(30):
            if ser.in_waiting > 0:
                chunk = ser.read(ser.in_waiting)
                prompt += chunk
                if b">" in chunk or b"> " in chunk:
                    got_prompt = True
                    break
            time.sleep(0.1)

        prompt_str = prompt.decode("utf-8", errors="replace").strip()
        print(f"<<< Prompt received: [{'YES' if got_prompt else 'NO'}] [{prompt_str}]")

        if not got_prompt:
            print("[WARN] No '>' prompt! Trying to send anyway...")
            # 再等一下试试
            time.sleep(2)
            if ser.in_waiting > 0:
                prompt += ser.read(ser.in_waiting)
                if b">" in prompt:
                    got_prompt = True
                    print("[OK] Got delayed > prompt")

        # 发送 PDU 数据 + Ctrl+Z
        print(f">>> Sending PDU data ({len(pdu)} hex chars)...")
        ser.write(pdu.encode("ascii"))
        time.sleep(0.15)
        ser.write(b"\x1A")  # Ctrl+Z 结束符
        print(">>> Sent Ctrl+Z (0x1A)")

        # 等待结果（给模组足够时间处理和投递）
        print(">>> Waiting for response...")
        time.sleep(8)

        result = b""
        while ser.in_waiting > 0:
            result += ser.read(ser.in_waiting)
            time.sleep(0.1)
        result_str = result.decode("utf-8", errors="replace").strip()
        print(f"<<< Result:\n{result_str}")

        # 判断结果
        if "+CMGS:" in result_str and "OK" in result_str:
            print("\n" + "=" * 60)
            print("[SUCCESS] SMS SENT SUCCESSFULLY!")
            print("=" * 60)
            print(f"   Phone:  {PHONE_NUMBER}")
            print(f"   Text:   {SMS_TEXT}")
            print(f"   SMSC:   {SMSC_NUMBER}")
            print(f"   Ref ID: {result_str.split('+CMGS:')[1].split()[0] if '+CMGS:' in result_str else 'N/A'}")
            print("\nPlease check your phone for the message!")
        elif "+CMS ERROR" in result_str:
            print(f"\n[FAIL] CMS ERROR: {result_str}")
        elif "+CME ERROR" in result_str:
            print(f"\n[FAIL] CME ERROR: {result_str}")
        else:
            print(f"\n[UNKNOWN] Result: {result_str}")

    except Exception as e:
        print(f"\n[ERROR] Exception: {e}")
    finally:
        ser.close()
        print("\nSerial port closed")


if __name__ == "__main__":
    main()
