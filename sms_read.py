#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
读取并解码模组中已存储的短信
"""

import serial
import time
import sys
import io
from binascii import unhexlify

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

COM_PORT = 'COM3'
BAUD_RATE = 115200

def cmd(ser, command, wait=1.0):
    ser.write((command + '\r\n').encode('ascii'))
    time.sleep(wait)
    buf = b''
    deadline = time.time() + wait + 2
    while time.time() < deadline:
        if ser.in_waiting > 0:
            buf += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
    return buf.decode('utf-8', errors='replace').strip()

ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=5)

try:
    cmd(ser, 'AT')
    cmd(ser, 'AT+CMGF=1', 0.5)
    cmd(ser, 'AT+CSCS="IRA"', 0.5)
    
    # 先列出所有短信
    print('=== 短信列表 ===\n')
    r = cmd(ser, 'AT+CMGL="ALL"', 3)
    
    # 逐条读取详细内容（index从0开始）
    for i in range(10):  # 最多10条
        print(f'--- 读取第 {i} 条 (AT+CMGR={i}) ---')
        r = cmd(ser, f'AT+CMGR={i}', 2)
        
        if '+CMS ERROR' in r or '+CME ERROR' in r:
            if 'not found' in r.lower() or 'empty' in r.lower():
                print('  (空，没有更多短信了)\n')
                break
        
        # 解析返回内容
        lines = r.split('\n')
        header_line = ''
        content_line = ''
        for line in lines:
            line = line.strip()
            if line.startswith('+CMGR'):
                header_line = line
            elif line and not line.startswith('+') and line != 'OK' and line != 'AT' and not line.startswith('>>>') and not line.startswith('<<<'):
                content_line = line
        
        if not header_line:
            print('  (该序号无短信)\n')
            continue
            
        print(f'  原始头: {header_line}')
        print(f'  原始内容: {content_line}')
        
        # 尝试多种方式解码
        if content_line:
            # 方式1: 尝试直接当作hex的UCS2BE解码
            try:
                clean_hex = content_line.replace('"', '').replace(' ', '')
                if len(clean_hex) % 2 == 0 and all(c in '0123456789ABCDEFabcdef' for c in clean_hex):
                    decoded = unhexlify(clean_hex).decode('utf-16-be', errors='ignore')
                    if decoded and any(ord(c) > 127 for c in decoded):
                        print(f'  ✅ [UCS2BE解码]: {decoded}')
                    else:
                        raise ValueError('not ucs2be')
                else:
                    raise ValueError('not hex')
            except:
                # 方式2: 直接输出
                print(f'  📝 [原始文本]: {content_line}')
        
        print()
    
    print('=== 读取完成 ===')

finally:
    ser.close()
