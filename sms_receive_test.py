#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
M100M-B2 短信接收功能 - 快速测试（非阻塞版）
"""

import serial
import time
import sys
import io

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
    text = buf.decode('utf-8', errors='replace').strip()
    print(f'>>> {command}')
    if text:
        for line in text.split('\n'):
            print(f'<<< {line}')
    else:
        print('<<< (no response)')
    print()
    return text

print('=' * 55)
print('  M100M-B2 短信接收功能测试')
print('=' * 55 + '\n')

ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=5)

try:
    # Step 1: AT
    print('[1] 基础AT')
    r = cmd(ser, 'AT')
    
    # Step 2: SIM
    print('[2] SIM卡')
    r = cmd(ser, 'AT+CPIN?')
    
    # Step 3: 设置Text模式 + IRA字符集
    print('[3] Text模式')
    r = cmd(ser, 'AT+CMGF=1', 0.5)
    r = cmd(ser, 'AT+CSCS="IRA"', 0.5)
    
    # Step 4: 读取已存储的短信
    print('[4] 📥 读取SIM卡中已存储的短信列表:')
    r = cmd(ser, 'AT+CMGL="ALL"', 3)
    
    # 判断结果
    if '+CMGL:' in r or '+CMT' in r:
        sms_lines = [l for l in r.split('\n') if l.strip()]
        count = sum(1 for l in sms_lines if '+CMGL:' in l or '+CMT' in l)
        print(f'\n  ✅ 发现 {count} 条已存短信！\n')
    else:
        print('\n  ℹ️ SIM卡中没有已存储的短信（正常，之前收到的可能已被删除）\n')
    
    # Step 5: 配置新短信通知
    print('[5] 🔔 配置新短信到达通知模式:')
    r = cmd(ser, 'AT+CNMI=2,1,2,1,0', 1)
    
    if 'OK' in r or '+CNMI' in r:
        print('  ✅ CNMI配置成功！新短信将自动推送到串口。\n')
    else:
        # 尝试其他模式
        r2 = cmd(ser, 'AT+CNMI=2,2,0,0,0', 1)
        if 'OK' in r2:
            print('  ✅ CNMI备选方案配置成功！\n')
        else:
            print('  ⚠️ CNMI配置可能需要调整\n')
    
    # Step 6: 查询确认当前配置
    print('[6] 当前CNMI确认:')
    r = cmd(ser, 'AT+CNMI?', 1)
    
    # Step 7: 短信存储容量查询
    print('[7] 短信存储容量:')
    r = cmd(ser, 'AT+CPMS?', 1)
    
    # Step 8: 接收短信的AT命令说明
    print()
    print('=' * 55)
    print('  📋 接收短信相关AT指令总结:')
    print('=' * 55)
    print('  AT+CMGF=1          → Text模式')
    print('  AT+CSCS="IRA"       → 字符集')
    print('  AT+CNMI=2,1,2,1,0   → 新短信自动推送')
    print('  AT+CMGL="ALL"       → 读取所有已存短信')
    print('  AT+CMGL="REC UNREAD"→ 仅读未读短信')
    print('  AT+CMGR=<index>     → 读取指定序号的短信')
    print('  AT+CPMS?            → 存储容量查询')
    print('  AT+CMGD=<index>     → 删除指定短信')
    print('  AT+CMGD=1,4         → 删除全部已读短信')
    print('=' * 55)
    print()
    print('  💡 使用方法: 运行此脚本后，用手机给此SIM发一条')
    print('     短信，模组会通过 +CMT 通知自动输出到串口。')
    print('     如需持续监听，可运行: python sms_receive.py')
    print()

finally:
    ser.close()
    print('✅ 测试完成，串口已关闭。')
