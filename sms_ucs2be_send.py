#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Text模式 + IRA字符集 + UCS-2(BigEndian)编码 发送中文短信
之前测试#3确认能发送成功(+CMGS:201 OK)，现在发送新内容
"""

import serial
import time
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

COM_PORT = 'COM3'
BAUD_RATE = 115200
PHONE = '17826879931'
SMS_TEXT = '狐狸见满架熟葡萄却够不着，跳得气喘还是摘不到。悻悻走开说：肯定是酸的！人常这样：得不到就贬低它。智者会坦然接受，然后去找自己能得到的。'

def wait_for_prompt(ser, timeout=10):
    """等待 > 提示符"""
    buf = b''
    start = time.time()
    while time.time() - start < timeout:
        if ser.in_waiting > 0:
            chunk = ser.read(ser.in_waiting)
            buf += chunk
            if b'>' in chunk:
                return True, buf
        time.sleep(0.05)
    return False, buf

def read_response(ser, timeout=8):
    """读取响应"""
    buf = b''
    start = time.time()
    while time.time() - start < timeout:
        if ser.in_waiting > 0:
            buf += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
    return buf.decode('utf-8', errors='replace').strip()

def cmd(ser, command, wait=0.5):
    """发送AT命令并打印响应"""
    print(f'>>> {command}')
    ser.write((command + '\r\n').encode('ascii'))
    time.sleep(wait)
    resp = read_response(ser, 2)
    if resp:
        print(f'<<< {resp}')
    else:
        print('<<< (no response)')
    return resp

print('=' * 50)
print(f'  Text+IRA+UCS2BE SMS Sender')
print(f'  Target: {PHONE}')
print(f'  Text:   {SMS_TEXT}')
print('=' * 50)

ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=5)

try:
    # Step 1: AT
    print('\n--- AT Test ---')
    r = cmd(ser, 'AT')
    if 'OK' not in r:
        raise Exception('No response')

    # Step 2: SIM check
    print('\n--- SIM Check ---')
    r = cmd(ser, 'AT+CPIN?')
    if 'READY' not in r:
        raise Exception('SIM not ready')

    # Step 3: Text mode
    print('\n--- Set CMGF=1 (Text Mode) ---')
    r = cmd(ser, 'AT+CMGF=1')

    # Step 4: IRA character set
    print('\n--- Set CSCS="IRA" ---')
    r = cmd(ser, 'AT+CSCS="IRA"')

    # Step 5: Send SMS with UCS-2 BE encoded content
    print(f'\n--- Sending: "{SMS_TEXT}" as UCS-2 BE ---')
    
    enc_data = SMS_TEXT.encode('utf-16-be')  # UCS-2 Big Endian
    print(f'  Encoded ({len(enc_data)} bytes): {enc_data.hex().upper()}')
    
    ser.write(f'AT+CMGS="{PHONE}"\r\n'.encode('ascii'))
    time.sleep(1)
    
    got, prompt_buf = wait_for_prompt(ser, 5)
    prompt_str = prompt_buf.decode('utf-8', errors='replace').strip()
    print(f'  Prompt received: [{prompt_str}]')
    
    if not got:
        print('  [WARN] No > prompt!')
    
    # Write the UCS-2 BE encoded bytes directly
    print(f'  Writing encoded data...')
    ser.write(enc_data)
    time.sleep(0.15)
    ser.write(b'\x1A')  # Ctrl+Z to send
    
    time.sleep(6)
    result = read_response(ser, 5)
    print(f'\n<<< Result: {result}')
    
    if '+CMGS:' in result or ('OK' in result):
        print(f'\n[SUCCESS] SMS sent! Content: "{SMS_TEXT}" -> {PHONE}')
    else:
        print(f'\n[WARN] Unexpected result: {result}')

finally:
    ser.close()
    print('\nSerial port closed.')
